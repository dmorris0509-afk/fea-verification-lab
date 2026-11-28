"""Strict parser for CalculiX *EL PRINT integration-point coordinates and stress.

Supports the ASCII .dat sections emitted by the project's C3D4 benchmark when
`*EL PRINT, ELSET=EALL` requests `COORD, S`. Rows retain element and integration-
point identity. No nodal extrapolation or inter-element averaging is performed.
"""
from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from .stress_audit import von_mises


@dataclass(frozen=True)
class IntegrationPointResult:
    element_id: int
    integration_point: int
    x: float
    y: float
    z: float
    sxx: float
    syy: float
    szz: float
    sxy: float
    sxz: float
    syz: float

    @property
    def von_mises_pa(self) -> float:
        # CalculiX DAT order: SXX,SYY,SZZ,SXY,SXZ,SYZ.
        # The shared invariant helper expects SXY,SYZ,SZX.
        return von_mises(self.sxx, self.syy, self.szz, self.sxy, self.syz, self.sxz)


_STEP_RE = re.compile(r"^\s*S\s*T\s*E\s*P\s+(\d+)", re.IGNORECASE)
_INCREMENT_RE = re.compile(r"^\s*INCREMENT\s+(\d+)", re.IGNORECASE)
_COORD_HEADER_RE = re.compile(r"^\s*global coordinates\s*\(elem,\s*integ\.pnt\.,x,y,z\)", re.IGNORECASE)
_STRESS_HEADER_RE = re.compile(r"^\s*stresses\s*\(elem,\s*integ\.pnt\.,sxx,syy,szz,sxy,sxz,syz\)", re.IGNORECASE)


def _number(token: str, line_no: int) -> float:
    try:
        value = float(token.replace("D", "E").replace("d", "e"))
    except ValueError as exc:
        raise ValueError(f"Invalid numeric token {token!r} at DAT line {line_no}") from exc
    if not math.isfinite(value):
        raise ValueError(f"Non-finite numeric value at DAT line {line_no}")
    return value


def _row_key(tokens: list[str], line_no: int) -> tuple[int, int]:
    try:
        element_id, ip = int(tokens[0]), int(tokens[1])
    except (ValueError, IndexError) as exc:
        raise ValueError(f"Malformed element/integration-point key at DAT line {line_no}") from exc
    if element_id <= 0 or ip <= 0:
        raise ValueError(f"Element and integration-point IDs must be positive at DAT line {line_no}")
    return element_id, ip


def read_integration_point_results(path: str | Path) -> list[IntegrationPointResult]:
    """Read and join the last common step/increment of COORD and S sections.

    The parser deliberately accepts only the documented column counts used by
    this benchmark: 5 tokens for coordinates and 8 for stress. Unsupported
    DAT layouts fail closed rather than silently mis-associating results.
    """
    lines = Path(path).read_text(encoding="ascii", errors="strict").splitlines()
    step = 0
    increment = 0
    active: str | None = None
    coords: dict[tuple[int, int, int, int], dict[tuple[int, int], tuple[float, float, float]]] = {}
    stresses: dict[tuple[int, int, int, int], dict[tuple[int, int], tuple[float, ...]]] = {}
    for line_no, line in enumerate(lines, start=1):
        match = _STEP_RE.match(line)
        if match:
            step, increment, active = int(match.group(1)), 0, None
            continue
        match = _INCREMENT_RE.match(line)
        if match:
            increment, active = int(match.group(1)), None
            continue
        if _COORD_HEADER_RE.match(line):
            active = "COORD"
            coords.setdefault((step, increment, 1, 0), {})
            continue
        if _STRESS_HEADER_RE.match(line):
            active = "STRESS"
            stresses.setdefault((step, increment, 1, 0), {})
            continue
        if active is None:
            continue
        tokens = line.split()
        if not tokens:
            # CalculiX separates section headings and records with blank lines.
            continue
        expected = 5 if active == "COORD" else 8
        if len(tokens) != expected:
            # A numeric-looking record in an active block with an unexpected
            # shape is a format change, not a section terminator.
            if tokens[0].lstrip("+-").isdigit():
                raise ValueError(
                    f"Unsupported {active} record with {len(tokens)} columns at DAT line {line_no}; expected {expected}"
                )
            active = None
            continue
        key = _row_key(tokens, line_no)
        values = tuple(_number(token, line_no) for token in tokens[2:])
        target = coords if active == "COORD" else stresses
        block_key = (step, increment, 1, 0)
        if key in target[block_key]:
            raise ValueError(f"Duplicate {active} record {key} at DAT line {line_no}")
        target[block_key][key] = values

    common = set(coords) & set(stresses)
    if not common:
        raise ValueError("DAT file is missing matching global-coordinate and integration-point stress sections")
    latest = max(common)
    coord_rows, stress_rows = coords[latest], stresses[latest]
    if not coord_rows or not stress_rows:
        raise ValueError("DAT integration-point coordinate or stress section is empty")
    missing_stress = set(coord_rows) - set(stress_rows)
    missing_coord = set(stress_rows) - set(coord_rows)
    if missing_stress or missing_coord:
        raise ValueError(
            f"DAT COORD/S keys differ: missing stress={len(missing_stress)}, missing coordinates={len(missing_coord)}"
        )
    results = []
    for (element_id, ip), xyz in sorted(coord_rows.items()):
        s = stress_rows[(element_id, ip)]
        results.append(IntegrationPointResult(element_id, ip, *xyz, *s))
    return results


def export_integration_point_csv(results: list[IntegrationPointResult], path: str | Path) -> dict:
    """Write a solver-neutral CSV retaining one row per element/IP pair."""
    if not results:
        raise ValueError("Cannot export an empty integration-point result set")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = ["element_id", "integration_point", "x_m", "y_m", "z_m",
              "sxx_pa", "syy_pa", "szz_pa", "sxy_pa", "sxz_pa", "syz_pa", "von_mises_pa"]
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for row in results:
            writer.writerow([row.element_id, row.integration_point, row.x, row.y, row.z,
                             row.sxx, row.syy, row.szz, row.sxy, row.sxz, row.syz,
                             row.von_mises_pa])
    return {"status": "INTEGRATION_POINT_STRESS_EXPORTED", "records": len(results),
            "identifier_kind": "element_id+integration_point", "stress_unit": "Pa",
            "coordinate_unit": "m", "source_kind": "CalculiX *EL PRINT COORD,S DAT records",
            "output": str(target)}


def audit_integration_point_results(results: list[IntegrationPointResult], expected_element_ids: set[int]) -> dict:
    """Check result coverage and tensor arithmetic without claiming accuracy."""
    if not results:
        raise ValueError("No integration-point results to audit")
    actual_ids = {r.element_id for r in results}
    missing = expected_element_ids - actual_ids
    extra = actual_ids - expected_element_ids
    if missing or extra:
        raise ValueError(f"Integration-point element coverage mismatch: missing={len(missing)}, extra={len(extra)}")
    keys = [(r.element_id, r.integration_point) for r in results]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate element/integration-point result keys")
    counts: dict[int, int] = {}
    for row in results:
        counts[row.element_id] = counts.get(row.element_id, 0) + 1
    vm = [r.von_mises_pa for r in results]
    max_row = max(results, key=lambda r: r.von_mises_pa)
    return {
        "status": "INTEGRATION_POINT_STRESS_AUDIT_PASS",
        "element_count": len(actual_ids),
        "integration_point_record_count": len(results),
        "integration_points_per_element_min": min(counts.values()),
        "integration_points_per_element_max": max(counts.values()),
        "maximum_von_mises_pa": max(vm),
        "minimum_von_mises_pa": min(vm),
        "maximum_element_id": max_row.element_id,
        "maximum_integration_point": max_row.integration_point,
        "maximum_location_m": [max_row.x, max_row.y, max_row.z],
        "scope_warning": "Checks DAT coverage, record identity and independent von Mises arithmetic. Does not establish mesh convergence, singularity resolution, material adequacy or design safety.",
    }
