"""Human-readable report and CSV writers."""
import csv
import json
from pathlib import Path

from .model import BeamModel
from .reference import deflection_at_x
from .solver import FEMResult


def write_outputs(model: BeamModel, result: FEMResult, verification: dict, outdir: str | Path) -> None:
    target = Path(outdir)
    target.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": model.__dict__,
        "section_properties": {
            "area_m2": model.area_m2,
            "second_moment_area_m4": model.second_moment_area_m4,
        },
        "verification": verification,
        "nodal_results": [
            {
                "node": i + 1,
                "x_m": float(x),
                "vertical_displacement_m": float(w),
                "rotation_rad": float(theta),
                "closed_form_displacement_m": deflection_at_x(model, float(x)),
            }
            for i, (x, w, theta) in enumerate(zip(result.x_nodes_m, result.displacement_m, result.rotation_rad))
        ],
    }
    (target / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    with (target / "nodal_results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["node", "x_m", "vertical_displacement_m", "rotation_rad", "closed_form_displacement_m"])
        for row in payload["nodal_results"]:
            writer.writerow([row["node"], row["x_m"], row["vertical_displacement_m"], row["rotation_rad"], row["closed_form_displacement_m"]])

    metrics = verification["metrics"]
    lines = [
        "# FEA Verification Report — Cantilever Beam Benchmark",
        "",
        f"**Overall status: {verification['status']}**",
        "",
        "## Model definition",
        "",
        f"- Length: {model.length_m:g} m",
        f"- Rectangular section: {model.width_m:g} m × {model.height_m:g} m",
        f"- Young's modulus: {model.youngs_modulus_pa:g} Pa",
        f"- Uniform downward load: {model.distributed_load_n_per_m:g} N/m",
        f"- Mesh: {result.elements} two-node Euler-Bernoulli beam elements",
        f"- Second moment of area: {model.second_moment_area_m4:.8g} m⁴",
        "",
        "## Verification metrics",
        "",
        "| Metric | FE result | Independent reference | Relative error |",
        "|---|---:|---:|---:|",
        f"| Tip deflection | {metrics['tip_deflection_fe_m']:.8g} m | {metrics['tip_deflection_reference_m']:.8g} m | {metrics['tip_deflection_relative_error']:.3e} |",
        f"| Tip rotation | {metrics['tip_rotation_fe_rad']:.8g} rad | {metrics['tip_rotation_reference_rad']:.8g} rad | {metrics['tip_rotation_relative_error']:.3e} |",
        f"| Vertical reaction | {metrics['reaction_vertical_fe_n']:.8g} N | {metrics['reaction_vertical_reference_n']:.8g} N | {metrics['reaction_vertical_relative_error']:.3e} |",
        f"| Root reaction moment | {metrics['reaction_moment_fe_nm']:.8g} N·m | {metrics['reaction_moment_reference_nm']:.8g} N·m | {metrics['reaction_moment_relative_error']:.3e} |",
        f"| Displacement field (relative L2) | {metrics['displacement_field_relative_l2_error']:.3e} | tolerance {verification['tolerances']['displacement_field_relative_l2']:.3e} | — |",
        f"| Curvature field (relative L2) | {metrics['curvature_field_relative_l2_error']:.3e} | tolerance {verification['tolerances']['curvature_field_relative_l2']:.3e} | — |",
        f"| Maximum bending stress | {metrics['maximum_bending_stress_fe_pa']:.8g} Pa | {metrics['maximum_bending_stress_reference_pa']:.8g} Pa | {metrics['maximum_bending_stress_relative_error']:.3e} |",
        "",
        "## Individual checks",
        "",
    ]
    lines.extend([f"- [{'x' if passed else ' '}] {name.replace('_', ' ')}" for name, passed in verification["checks"].items()])
    lines += ["", "## Assumptions and limitations", ""]
    lines.extend([f"- {item}" for item in verification["limitations"]])
    lines += [
        "",
        "## Reproducibility",
        "",
        "The model inputs, node-level results, reference values, checks, and tolerances are stored in `results.json`; node-level values are also available in `nodal_results.csv`.",
        "",
        "This is a self-contained educational beam-FEA benchmark. It does **not** claim to be a CalculiX or Gmsh run. A solver-specific adapter can be added later and checked against the same independent reference solution.",
        "",
    ]
    (target / "verification_report.md").write_text("\n".join(lines), encoding="utf-8")
