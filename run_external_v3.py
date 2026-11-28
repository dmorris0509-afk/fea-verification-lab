"""Execute the optional Gmsh -> mesh gate -> CalculiX workflow when tools exist."""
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
    parser.add_argument("--outdir", default=str(ROOT / "reports/v3_external"))
    parser.add_argument("--mesh-size", type=float, default=0.025)
    args = parser.parse_args()
    result = run_full_external_pipeline(BeamModel.from_json(args.model), args.outdir, args.mesh_size)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in {"SOLVER_COMPLETED_VERIFICATION_PENDING", "DECK_READY_CALCULIX_MISSING"} else 2

if __name__ == "__main__":
    raise SystemExit(main())
