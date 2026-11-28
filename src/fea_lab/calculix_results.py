"""Conservative reader and independent equilibrium checks for CalculiX .dat output.

The parser intentionally supports the tabular nodal blocks requested by this
project (*NODE PRINT RF and *NODE PRINT U). Unknown or absent blocks are errors,
not silently interpreted as zero-valued results.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from .external import GmshMesh
from .model import BeamModel

_FLOAT = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?"
_ROW = re.compile(rf"^\s*(\d+)\s+({_FLOAT})\s+({_FLOAT})\s+({_FLOAT})\s*$")


def _number(value: str) -> float:
    return float(value.replace("D", "E").replace("d", "e"))


def read_calculix_nodal_block(dat_path: str | Path, variable: str, set_name: str) -> dict[int, tuple[float, float, float]]:
    """Extract the last matching RF/U nodal block from CalculiX ASCII .dat output."""
    heading_re = re.compile(
        rf"^\s*{re.escape(variable)}\s*\([^)]*\)\s*for set\s+{re.escape(set_name)}\b",
        re.IGNORECASE,
    )
    lines = Path(dat_path).read_text(encoding="utf-8", errors="replace").splitlines()
    blocks: list[dict[int, tuple[float, float, float]]] = []
    i = 0
    while i < len(lines):
        if heading_re.search(lines[i]):
            block: dict[int, tuple[float, float, float]] = {}
            j = i + 1
            while j < len(lines):
                match = _ROW.match(lines[j])
                if match:
                    node_id = int(match.group(1))
                    if node_id in block:
                        raise ValueError(f"Duplicate node {node_id} in {variable} block for {set_name}")
                    block[node_id] = tuple(_number(match.group(k)) for k in (2, 3, 4))
                    j += 1
                    continue
                if not lines[j].strip():
                    j += 1
                    continue
                break
            if block:
                blocks.append(block)
            i = j
        else:
            i += 1
    if not blocks:
        raise ValueError(f"No CalculiX {variable} nodal block found for set {set_name} in {dat_path}")
    return blocks[-1]


def verify_calculix_equilibrium(model: BeamModel, mesh: GmshMesh, dat_path: str | Path,
                                force_tolerance: float = 0.02,
                                moment_tolerance: float = 0.05) -> dict:
    """Check fixed-face reaction force and bending moment against applied pressure.

    This is an equilibrium check only. It does not validate local stress accuracy,
    mesh convergence, constitutive behavior, or design adequacy.
    """
    if not (0 < force_tolerance < 1 and 0 < moment_tolerance < 1):
        raise ValueError("Tolerances must be between zero and one")
    reactions = read_calculix_nodal_block(dat_path, "forces", "FIXED")
    unknown = set(reactions) - set(mesh.nodes)
    if unknown:
        raise ValueError(f"Reaction output references nodes absent from mesh: {sorted(unknown)[:8]}")
    if not reactions:
        raise ValueError("No support reaction values were extracted")

    rx = sum(v[0] for v in reactions.values())
    ry = sum(v[1] for v in reactions.values())
    rz = sum(v[2] for v in reactions.values())
    mx = my = mz = 0.0
    for node_id, force in reactions.items():
        x, y, z = mesh.nodes[node_id]
        fx, fy, fz = force
        mx += y * fz - z * fy
        my += z * fx - x * fz
        mz += x * fy - y * fx

    applied_force = abs(model.distributed_load_n_per_m * model.length_m)
    expected_reaction = (0.0, 0.0, applied_force)
    expected_my = -abs(model.distributed_load_n_per_m) * model.length_m**2 / 2.0
    force_error = math.sqrt(rx**2 + ry**2 + (rz - expected_reaction[2])**2) / applied_force
    moment_error = abs(my - expected_my) / abs(expected_my)
    passed = force_error <= force_tolerance and moment_error <= moment_tolerance

    displacement = None
    try:
        u = read_calculix_nodal_block(dat_path, "displacements", "TIP")
        displacement = max(math.sqrt(sum(c*c for c in value)) for value in u.values()) if u else None
    except ValueError:
        pass

    return {
        "status": "EQUILIBRIUM_PASS" if passed else "EQUILIBRIUM_REVIEW",
        "checks": {
            "support_force_balance": force_error <= force_tolerance,
            "support_bending_moment_balance": moment_error <= moment_tolerance,
        },
        "reaction_node_count": len(reactions),
        "support_reaction_n": {"x": rx, "y": ry, "z": rz},
        "expected_support_reaction_n": {"x": 0.0, "y": 0.0, "z": applied_force},
        "support_reaction_moment_nm": {"x": mx, "y": my, "z": mz},
        "expected_support_moment_y_nm": expected_my,
        "force_relative_error": force_error,
        "moment_y_relative_error": moment_error,
        "force_tolerance": force_tolerance,
        "moment_tolerance": moment_tolerance,
        "maximum_reported_tip_displacement_m": displacement,
        "scope_warning": "Equilibrium checks do not establish local stress accuracy, mesh convergence, or design safety.",
    }
