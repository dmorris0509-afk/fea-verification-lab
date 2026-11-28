# FEA Verification Lab Ω — Version 3.0

## What changed

Version 3.0 adds an executable external-solver orchestration path:

1. Generate a Gmsh OpenCASCADE geometry file for the rectangular cantilever.
2. If Gmsh is installed, invoke it to create an ASCII MSH 2.2 tetrahedral mesh.
3. Import the linear tetrahedra and run pre-solver mesh gates: model bounding-box match, valid tetra connectivity, non-degenerate tetra volumes, solid-volume closure, and fixed/loaded end-face identification.
4. Generate a CalculiX C3D4 input deck with material, boundary conditions, nodal loading, and requested displacement/stress output.
5. If CalculiX is installed, invoke it and preserve stdout/stderr logs and a run manifest.
6. Distinguish `SOLVER_COMPLETED_VERIFICATION_PENDING` from a verified engineering result. A successful process exit is not a verification PASS.

## Run

```bash
python -m pip install -r requirements.txt
python run_external_v3.py --model examples/benchmark.json --outdir reports/v3_external --mesh-size 0.025
```

## Current execution status in the build environment

The Gmsh and CalculiX executables were not found. The runner therefore correctly wrote a `BLOCKED_EXTERNAL_TOOLS_MISSING` manifest and did not claim that a 3D mesh was generated, a solver was executed, or 3D results were independently verified.

## Tests

```bash
python -m unittest discover -s tests -v
```

11 tests pass, including mesh-volume closure and rejection of mismatched model bounds.

## Important limitations

- The current 3D load is represented as equal nodal forces on the free-end face. The resultant is checked, but this is not yet a production-quality consistent traction distribution. Verify load resultant and moment for each intended model.
- First-order tetrahedra may be too stiff for bending; mesh convergence and element-quality studies remain mandatory.
- The current workflow does not parse CalculiX FRD/DAT results or perform independent 3D stress/displacement validation. That is the next engineering milestone.
- This is an educational portfolio project, not design approval, code compliance, or safety certification.
