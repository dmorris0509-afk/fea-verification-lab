"""Integrated CalculiX FRD post-processing with explicit nodal-stress caveats."""
from __future__ import annotations
import csv
from pathlib import Path
from .calculix_frd import read_frd_nodal_blocks, export_frd_stress_csv
from .stress_audit import audit_stress_csv


def process_calculix_frd(frd_path: str | Path, outdir: str | Path) -> dict:
    """Extract last-increment DISP/STRESS, independently audit tensor arithmetic.

    CalculiX FRD STRESS values are nodal extrapolations. This workflow does not
    claim integration-point stress recovery or structural design adequacy.
    """
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    blocks = read_frd_nodal_blocks(frd_path, {"DISP": 3, "STRESS": 6})
    disp_path = out / "nodal_displacement.csv"
    with disp_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["node_id", "ux", "uy", "uz", "displacement_magnitude"])
        import math
        for nid, v in sorted(blocks["DISP"].items()):
            w.writerow([nid, *v, math.sqrt(sum(x*x for x in v))])
    stress_path = out / "nodal_stress.csv"
    exported = export_frd_stress_csv(frd_path, stress_path)
    stress_audit = audit_stress_csv(stress_path, unit="Pa")
    return {
        "status": "FRD_POSTPROCESS_PASS",
        "source_frd": str(Path(frd_path).resolve()),
        "displacement_records": len(blocks["DISP"]),
        "stress_records": len(blocks["STRESS"]),
        "displacement_csv": str(disp_path),
        "stress_csv": str(stress_path),
        "stress_export": exported,
        "stress_component_audit": stress_audit,
        "stress_interpretation": "Nodal extrapolated stress only; not integration-point stress.",
        "not_established": ["integration-point stress accuracy", "mesh convergence", "singularity resolution", "design safety"],
    }
