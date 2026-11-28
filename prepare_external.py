"""Prepare the optional Gmsh + CalculiX 3D solid workflow."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import json
from pathlib import Path
from fea_lab.model import BeamModel
from fea_lab.external import run_external_pipeline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="examples/benchmark.json")
    parser.add_argument("--outdir", default="reports/external_3d")
    parser.add_argument("--mesh-size", type=float, default=0.025)
    args = parser.parse_args()
    model = BeamModel.from_json(args.model)
    result = run_external_pipeline(model, args.outdir, args.mesh_size)
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
