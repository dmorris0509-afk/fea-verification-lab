"""Command line interface for the FEA Verification Lab."""
import argparse
import csv
import json
from pathlib import Path

from .model import BeamModel
from .report import write_outputs
from .solver import solve
from .verify import verify
from .judgment import assess_model, write_dashboard, write_json


def _model(path: str | None) -> BeamModel:
    if path:
        return BeamModel.from_json(path)
    return BeamModel(
        length_m=1.0,
        width_m=0.05,
        height_m=0.10,
        youngs_modulus_pa=200e9,
        distributed_load_n_per_m=1000.0,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run and independently verify a cantilever-beam FEA benchmark.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="run one mesh and write a verification report")
    run_parser.add_argument("--elements", type=int, default=8)
    run_parser.add_argument("--model", help="path to benchmark JSON file")
    run_parser.add_argument("--outdir", default="output")
    run_parser.add_argument("--displacement-tolerance", type=float, default=0.02)
    run_parser.add_argument("--curvature-tolerance", type=float, default=0.05)

    conv_parser = subparsers.add_parser("convergence", help="run a mesh-refinement study")
    conv_parser.add_argument("--elements", type=int, nargs="+", default=[1, 2, 4, 8, 16])
    conv_parser.add_argument("--model", help="path to benchmark JSON file")
    conv_parser.add_argument("--out", default="convergence.csv")

    assess_parser = subparsers.add_parser("assess", help="create a rule-based engineering evidence screening report")
    assess_parser.add_argument("--model", help="path to benchmark JSON file")
    assess_parser.add_argument("--allowable-stress-pa", type=float)
    assess_parser.add_argument("--observed-max-von-mises-pa", type=float)
    assess_parser.add_argument("--convergence-change", type=float, help="relative change between the final two mesh levels")
    assess_parser.add_argument("--mesh-min-quality", type=float, help="normalized quality metric in [0,1], with metric definition documented by caller")
    assess_parser.add_argument("--outdir", default="assessment")

    args = parser.parse_args()
    model = _model(args.model)

    if args.command == "assess":
        result = assess_model(model, allowable_stress_pa=args.allowable_stress_pa,
                              observed_max_von_mises_pa=args.observed_max_von_mises_pa,
                              convergence_change=args.convergence_change,
                              mesh_min_quality=args.mesh_min_quality)
        outdir = Path(args.outdir)
        write_json(result, outdir / "assessment.json")
        write_dashboard(result, outdir / "index.html")
        print(json.dumps({"status": result["status"], "json": str(outdir / "assessment.json"),
                          "dashboard": str(outdir / "index.html")}, indent=2))
        return 0 if result["status"] == "SCREENING_PASS" else 2

    if args.command == "run":
        result = solve(model, args.elements)
        assessment = verify(
            model, result,
            displacement_l2_tolerance=args.displacement_tolerance,
            curvature_l2_tolerance=args.curvature_tolerance,
        )
        write_outputs(model, result, assessment, args.outdir)
        print(json.dumps({"status": assessment["status"], "metrics": assessment["metrics"], "output_directory": str(Path(args.outdir))}, indent=2))
        return 0 if assessment["status"] == "PASS" else 2

    if any(n < 1 for n in args.elements):
        parser.error("all element counts must be positive integers")
    rows = []
    for count in args.elements:
        result = solve(model, count)
        assessment = verify(model, result, displacement_l2_tolerance=1.0, curvature_l2_tolerance=1.0)
        m = assessment["metrics"]
        rows.append({
            "elements": count,
            "tip_deflection_relative_error": m["tip_deflection_relative_error"],
            "displacement_field_relative_l2_error": m["displacement_field_relative_l2_error"],
            "curvature_field_relative_l2_error": m["curvature_field_relative_l2_error"],
            "reaction_force_relative_error": m["reaction_vertical_relative_error"],
            "reaction_moment_relative_error": m["reaction_moment_relative_error"],
        })
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} mesh-refinement rows to {out}")
    for row in rows:
        print(
            f"n={row['elements']:>3}  displacement L2={row['displacement_field_relative_l2_error']:.4e}  "
            f"curvature L2={row['curvature_field_relative_l2_error']:.4e}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
