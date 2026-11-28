#!/usr/bin/env python3
"""Run a controlled Gmsh/CalculiX mesh-refinement study and preserve evidence.

The study compares tip displacement with an independent Euler-Bernoulli
reference and tracks a midspan outer-fibre nodal-stress monitor away from the
fixed support. FRD stresses remain extrapolated nodal values, not integration-
point stresses. The convergence labels are screening indicators only.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from fea_lab.calculix_frd import read_frd_nodal_blocks
from fea_lab.external import read_gmsh_msh22, run_full_external_pipeline
from fea_lab.model import BeamModel
from fea_lab.reference import maximum_bending_stress, tip_deflection
from fea_lab.stress_audit import von_mises


def _relative_change(current: float, previous: float) -> float:
    return abs(current - previous) / max(abs(current), 1e-30)


def collect_mesh_metrics(model: BeamModel, mesh_path: Path, frd_path: Path,
                         manifest: dict, mesh_size: float) -> dict:
    mesh = read_gmsh_msh22(mesh_path)
    blocks = read_frd_nodal_blocks(frd_path)
    disp, stress = blocks["DISP"], blocks["STRESS"]
    if set(disp) != set(mesh.nodes) or set(stress) != set(mesh.nodes):
        raise ValueError("FRD nodal IDs do not exactly match the generated mesh node IDs")

    x_tol = max(model.length_m * 1e-8, 1e-10)
    tip_nodes = [nid for nid, xyz in mesh.nodes.items()
                 if abs(xyz[0] - model.length_m) <= x_tol]
    if not tip_nodes:
        raise ValueError("No nodes found on the free-end plane")
    tip_uz = [abs(disp[nid][2]) for nid in tip_nodes]
    tip_mean = sum(tip_uz) / len(tip_uz)
    tip_max = max(tip_uz)
    reference_tip = tip_deflection(model)

    stress_rows = [(nid, mesh.nodes[nid], von_mises(*values))
                   for nid, values in stress.items()]
    global_max = max(row[2] for row in stress_rows)

    # Monitor a defined section band around x=L/2 and the outer 20% of the
    # section depth. This avoids using the fixed-support corner peak as the
    # sole stress-convergence quantity of interest.
    band = [row for row in stress_rows
            if abs(row[1][0] - 0.5 * model.length_m) <= 0.075 * model.length_m
            and abs(row[1][2]) >= 0.40 * model.height_m]
    if not band:
        # Deterministic fallback: nearest nodes to the midspan outer fibres.
        targets = [(0.5 * model.length_m, 0.0, sign * model.height_m / 2)
                   for sign in (-1, 1)]
        chosen = set()
        for target in targets:
            nearest = min(stress_rows, key=lambda row: sum(
                (row[1][i] - target[i]) ** 2 for i in range(3)))
            chosen.add(nearest[0])
        band = [row for row in stress_rows if row[0] in chosen]
    peak_monitor_row = max(band, key=lambda row: row[2])
    monitor_max = peak_monitor_row[2]
    monitor_peak_x = peak_monitor_row[1][0]
    monitor_ids = [row[0] for row in band]
    # Compare the peak monitor node with the 1D beam reference at that same
    # longitudinal coordinate; do not compare an x-band maximum with the
    # reference at the band centre.
    section_moment = abs(model.distributed_load_n_per_m) * (model.length_m - monitor_peak_x) ** 2 / 2
    reference_midspan_stress = section_moment * (model.height_m / 2) / model.second_moment_area_m4

    eq = manifest.get("equilibrium_verification", {})
    quality = manifest.get("mesh_quality", {})
    post = manifest.get("postprocessing", {})
    return {
        "mesh_size_m": mesh_size,
        "node_count": len(mesh.nodes),
        "tetrahedron_count": len(mesh.tetrahedra),
        "tip_node_count": len(tip_nodes),
        "tip_mean_abs_uz_m": tip_mean,
        "tip_max_abs_uz_m": tip_max,
        "tip_deflection_reference_m": reference_tip,
        "tip_mean_relative_error": _relative_change(tip_mean, reference_tip),
        "tip_max_relative_error": _relative_change(tip_max, reference_tip),
        "global_max_nodal_von_mises_pa": global_max,
        "midspan_outer_fibre_monitor_max_nodal_von_mises_pa": monitor_max,
        "midspan_monitor_node_count": len(monitor_ids),
        "midspan_monitor_peak_node_x_m": monitor_peak_x,
        "midspan_reference_bending_stress_at_peak_x_pa": reference_midspan_stress,
        "midspan_monitor_relative_error_vs_beam_reference": _relative_change(monitor_max, reference_midspan_stress),
        "force_relative_error": eq.get("force_relative_error"),
        "moment_relative_error": eq.get("moment_y_relative_error"),
        "equilibrium_status": eq.get("status", "MISSING"),
        "frd_postprocess_status": post.get("status", "MISSING"),
        "mesh_quality_status": quality.get("status", "MISSING"),
        "minimum_tetrahedron_volume_m3": quality.get("minimum_tetrahedron_volume_m3"),
        "mesh_sha256": manifest.get("mesh_sha256"),
        "stress_interpretation": "extrapolated nodal stress; not integration-point stress",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="examples/benchmark.json")
    parser.add_argument("--outdir", default="reports/m1_mesh_study")
    parser.add_argument("--mesh-sizes", type=float, nargs="+",
                        default=[0.05, 0.035, 0.025, 0.02, 0.015, 0.0125, 0.01])
    parser.add_argument("--change-tolerance", type=float, default=0.05)
    args = parser.parse_args()
    if len(args.mesh_sizes) < 3 or any(x <= 0 for x in args.mesh_sizes):
        parser.error("provide at least three positive mesh sizes")
    if not 0 < args.change_tolerance < 1:
        parser.error("change tolerance must be between zero and one")
    if len(set(args.mesh_sizes)) != len(args.mesh_sizes):
        parser.error("mesh sizes must be unique")

    model = BeamModel.from_json(args.model)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for index, mesh_size in enumerate(sorted(args.mesh_sizes, reverse=True), start=1):
        level = out / f"level_{index:02d}_h_{mesh_size:.5f}"
        print(f"[M1] level {index}/{len(args.mesh_sizes)}: h={mesh_size:g} m", flush=True)
        manifest = run_full_external_pipeline(model, level, mesh_size)
        (level / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        if not manifest.get("claims", {}).get("solver_executed"):
            raise RuntimeError(f"Solver did not execute successfully at h={mesh_size}: {manifest.get('status')}")
        if not (level / "cantilever.frd").is_file():
            raise RuntimeError(f"Missing FRD result at h={mesh_size}")
        row = collect_mesh_metrics(model, level / "cantilever.msh", level / "cantilever.frd",
                                   manifest, mesh_size)
        row["level"] = index
        rows.append(row)
        print(json.dumps(row, indent=2), flush=True)

    for i, row in enumerate(rows):
        if i == 0:
            row["tip_successive_relative_change"] = None
            row["midspan_stress_successive_relative_change"] = None
            row["global_stress_successive_relative_change"] = None
        else:
            prev = rows[i - 1]
            row["tip_successive_relative_change"] = _relative_change(
                row["tip_mean_abs_uz_m"], prev["tip_mean_abs_uz_m"])
            row["midspan_stress_successive_relative_change"] = _relative_change(
                row["midspan_outer_fibre_monitor_max_nodal_von_mises_pa"],
                prev["midspan_outer_fibre_monitor_max_nodal_von_mises_pa"])
            row["global_stress_successive_relative_change"] = _relative_change(
                row["global_max_nodal_von_mises_pa"], prev["global_max_nodal_von_mises_pa"])

    final = rows[-1]
    tip_change = final["tip_successive_relative_change"]
    stress_change = final["midspan_stress_successive_relative_change"]
    summary = {
        "study": "FEA Verification Lab M1 — 3D mesh refinement",
        "status": "SCREENING_TOLERANCE_MET" if tip_change <= args.change_tolerance and stress_change <= args.change_tolerance else "CONVERGENCE_REVIEW_REQUIRED",
        "mesh_levels": len(rows),
        "mesh_sizes_m_coarse_to_fine": [r["mesh_size_m"] for r in rows],
        "successive_change_tolerance": args.change_tolerance,
        "finest_tip_mean_displacement_change": tip_change,
        "finest_midspan_outer_fibre_nodal_stress_change": stress_change,
        "criteria": {
            "tip_displacement_change_within_tolerance": tip_change <= args.change_tolerance,
            "midspan_stress_monitor_change_within_tolerance": stress_change <= args.change_tolerance,
            "all_equilibrium_checks_pass": all(r["equilibrium_status"] == "EQUILIBRIUM_PASS" for r in rows),
            "all_frd_postprocessing_pass": all(r["frd_postprocess_status"] == "FRD_POSTPROCESS_PASS" for r in rows),
        },
        "limitations": [
            "A small change between the final two meshes is a screening indicator, not proof of asymptotic convergence.",
            "Stress is extrapolated nodal FRD stress, not integration-point stress.",
            "The fixed-support global stress maximum may be mesh-sensitive and is reported separately.",
            "The Euler-Bernoulli reference omits 3D effects and shear deformation; comparisons are diagnostic, not acceptance criteria.",
            "No design safety or certification conclusion is made.",
        ],
        "levels": rows,
    }
    (out / "mesh_study_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    fields = list(rows[0])
    with (out / "mesh_study_summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    report = [
        "# M1 — 3D Mesh Refinement Study", "",
        f"**Status:** {summary['status']}", "",
        f"Mesh levels: {len(rows)}; successive-change screening tolerance: {args.change_tolerance:.1%}.", "",
        "| h (m) | Nodes | C3D4 elements | Mean tip | Tip error vs beam | Midspan stress monitor | Global max nodal stress |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        report.append(
            f"| {r['mesh_size_m']:.5f} | {r['node_count']} | {r['tetrahedron_count']} | "
            f"{r['tip_mean_abs_uz_m']:.6e} | {r['tip_mean_relative_error']:.2%} | "
            f"{r['midspan_outer_fibre_monitor_max_nodal_von_mises_pa']:.6e} Pa | "
            f"{r['global_max_nodal_von_mises_pa']:.6e} Pa |"
        )
    report += ["", "## Finest-level changes", "",
               f"- Mean tip displacement: {tip_change:.3%}",
               f"- Midspan outer-fibre nodal stress monitor: {stress_change:.3%}",
               f"- Global maximum nodal stress change: {final['global_stress_successive_relative_change']:.3%}",
               f"- Midspan monitor peak-node error versus the beam reference at the same x: {final['midspan_monitor_relative_error_vs_beam_reference']:.3%}",
               "", "## Interpretation boundaries", ""]
    report.extend(f"- {item}" for item in summary["limitations"])
    (out / "M1_MESH_STUDY_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"[M1] {summary['status']}; report: {out / 'M1_MESH_STUDY_REPORT.md'}", flush=True)
    return 0 if summary["criteria"]["all_equilibrium_checks_pass"] and summary["criteria"]["all_frd_postprocessing_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
