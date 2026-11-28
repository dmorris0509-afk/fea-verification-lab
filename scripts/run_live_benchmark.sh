#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 scripts/doctor.py
python3 run_external_v4.py \
  --model examples/benchmark.json \
  --outdir reports/v9_live_benchmark \
  --mesh-size "${MESH_SIZE:-0.025}"
python3 - <<'PY'
import json, pathlib, sys
p = pathlib.Path('reports/v9_live_benchmark/run_manifest.json')
if not p.exists():
    print('ERROR: run manifest missing'); sys.exit(3)
m = json.loads(p.read_text())
print(json.dumps({"status": m.get("status"), "claims": m.get("claims"), "message": m.get("message")}, indent=2))
if not m.get('claims', {}).get('solver_executed'):
    sys.exit(4)
PY
