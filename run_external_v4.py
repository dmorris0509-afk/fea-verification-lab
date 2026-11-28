"""Run the FEA Verification Lab v4 Gmsh -> mesh gates -> CalculiX -> equilibrium check."""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from fea_lab.model import BeamModel
from fea_lab.external import run_full_external_pipeline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=str(ROOT / "examples/benchmark.json"))
    parser.add_argument("--outdir", default=str(ROOT / "reports/v4_external"))
    parser.add_argument("--mesh-size", type=float, default=0.025)
    args = parser.parse_args()
    result = run_full_external_pipeline(BeamModel.from_json(args.model), args.outdir, args.mesh_size)
    print(json.dumps(result, indent=2))
    # The v9 live runner owns the stricter acceptance gate: it checks that the
    # solver actually executed and that the run manifest records its evidence.
    # Here, return success only when the external pipeline completed the solver
    # and produced the expected FRD/DAT post-processing path; equilibrium may
    # still be REVIEW and must remain visible in the manifest.
    claims = result.get("claims", {})
    completed = claims.get("solver_executed", False) and result.get("status") in {
        "GLOBAL_EQUILIBRIUM_AND_FRD_POSTPROCESS_PASS_STRESS_CONVERGENCE_PENDING",
        "GLOBAL_EQUILIBRIUM_FRD_AND_INTEGRATION_POINT_OUTPUT_PASS_CONVERGENCE_PENDING",
        "GLOBAL_EQUILIBRIUM_AND_FRD_POSTPROCESS_PASS_INTEGRATION_POINT_OUTPUT_PENDING",
        "EQUILIBRIUM_REVIEW_FRD_POSTPROCESS_COMPLETE",
    }
    return 0 if completed else 2

if __name__ == "__main__":
    raise SystemExit(main())
