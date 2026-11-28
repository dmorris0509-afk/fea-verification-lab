"""Independent audit of normalized element-stress CSV exports.

Input is a deliberately solver-neutral CSV export. This module does not parse
CalculiX FRD files; conversion from FRD to this schema remains an explicit
adapter task. Units must be consistent and declared by the caller.
"""
from __future__ import annotations
import csv, math
from pathlib import Path

REQUIRED = ("sx", "sy", "sz", "txy", "tyz", "tzx")

def von_mises(sx: float, sy: float, sz: float, txy: float, tyz: float, tzx: float) -> float:
    values = (sx, sy, sz, txy, tyz, tzx)
    if not all(math.isfinite(v) for v in values):
        raise ValueError("Stress components must be finite")
    q = ((sx-sy)**2 + (sy-sz)**2 + (sz-sx)**2 + 6*(txy*txy+tyz*tyz+tzx*tzx)) / 2
    return math.sqrt(max(0.0, q))

def audit_stress_csv(path: str | Path, unit: str = "Pa", relative_tolerance: float = 1e-6) -> dict:
    if relative_tolerance <= 0:
        raise ValueError("relative_tolerance must be positive")
    rows=[]
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader=csv.DictReader(f)
        missing=set(REQUIRED)-set(reader.fieldnames or [])
        if missing: raise ValueError(f"Missing required stress columns: {sorted(missing)}")
        id_column = "node_id" if "node_id" in (reader.fieldnames or []) else "element_id"
        if id_column not in (reader.fieldnames or []): raise ValueError("Stress CSV requires node_id or element_id")
        for row in reader:
            eid=int(row[id_column])
            vm=von_mises(*(float(row[k]) for k in REQUIRED))
            supplied=float(row["von_mises"]) if row.get("von_mises", "").strip() else None
            rel=None if supplied is None else abs(vm-supplied)/max(abs(vm), 1e-30)
            if rel is not None and rel > relative_tolerance:
                raise ValueError(f"Element {eid}: supplied von Mises differs from independent calculation by {rel:.3g}")
            rows.append((eid, vm, rel))
    if not rows: raise ValueError("Stress CSV contains no element rows")
    vals=[r[1] for r in rows]
    return {"status":"STRESS_COMPONENT_AUDIT_PASS", "element_count":len(rows), "stress_unit":unit,
            "maximum_von_mises":max(vals), "minimum_von_mises":min(vals),
            "maximum_element_id":max(rows, key=lambda r:r[1])[0],
            "supplied_von_mises_rows_checked":sum(r[2] is not None for r in rows),
            "relative_tolerance":relative_tolerance,
            "scope_warning":"Checks stress tensor arithmetic and optional supplied invariants; does not establish stress convergence, singularity resolution, or design safety."}

def compare_mesh_levels(path: str | Path, value_column: str = "maximum_von_mises", tolerance: float = 0.05) -> dict:
    """Compare ordered mesh-level summary CSV: mesh_size, value_column."""
    if not 0 < tolerance < 1: raise ValueError("tolerance must be between zero and one")
    with Path(path).open(newline="", encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if len(rows)<2: raise ValueError("At least two mesh levels are required")
    vals=[(float(r["mesh_size"]),float(r[value_column])) for r in rows]
    if any(not math.isfinite(a) or not math.isfinite(b) or a<=0 for a,b in vals):
        raise ValueError("Mesh sizes and values must be finite; mesh sizes must be positive")
    vals.sort(key=lambda x:x[0], reverse=True)
    changes=[abs(vals[i][1]-vals[i-1][1])/max(abs(vals[i][1]),1e-30) for i in range(1,len(vals))]
    return {"status":"MESH_CONVERGENCE_REVIEW" if changes[-1]>tolerance else "MESH_CONVERGENCE_TOLERANCE_MET",
            "mesh_levels":len(vals), "successive_relative_changes":changes,
            "finest_level_change":changes[-1], "tolerance":tolerance,
            "scope_warning":"A small change between the last two meshes is not proof of convergence; use multiple systematically refined meshes and inspect local fields and quantities of interest."}
