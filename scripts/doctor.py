#!/usr/bin/env python3
"""Report external FEA toolchain availability without implying a solver run."""
import json, platform, shutil, subprocess, sys

def probe(names):
    for name in names:
        path = shutil.which(name)
        if path:
            try:
                p = subprocess.run([path, "-version"] if name == "gmsh" else [path],
                                   capture_output=True, text=True, timeout=10)
                version = (p.stdout or p.stderr).strip().splitlines()[:2]
            except Exception as exc:
                version = [f"probe_error: {exc}"]
            return {"available": True, "path": path, "version_probe": version}
    return {"available": False, "searched": names}

report = {
    "python": sys.version.split()[0],
    "platform": platform.platform(),
    "gmsh": probe(["gmsh"]),
    "calculix": probe(["ccx", "ccx_2.23", "ccx_2.22", "calculix"]),
}
report["ready_for_external_run"] = report["gmsh"]["available"] and report["calculix"]["available"]
print(json.dumps(report, indent=2))
sys.exit(0 if report["ready_for_external_run"] else 2)
