# FEA Verification Lab Ω — v4.0 Release Notes

## Release intent

Version 4.0 corrects the 3D cantilever loading boundary condition and adds a bounded independent equilibrium check for actual CalculiX `.dat` output. The project does not claim a live CalculiX result in this environment.

## Important engineering correction

The prior v2/v3 deck generator applied the total transverse force to nodes on the x=L end face. That is an end-loaded cantilever, not a cantilever under uniformly distributed load. Version 4 applies uniform pressure to exposed tetrahedral faces on the top surface (`z=+height/2`). The pressure magnitude is `p=q/b`, where `q` is the model's line load and `b` is its width. For the bundled benchmark this gives `p=20,000 Pa`, total force `1,000 N`, resultant centroid `x=0.5 m`, and expected root bending-moment magnitude `500 N·m`.

The deck uses CalculiX C3D4 tetrahedral face numbering: face 1 = 1-2-3, face 2 = 1-4-2, face 3 = 2-4-3, face 4 = 3-4-1. Exposed faces are found by counting shared tetrahedral faces and retaining only faces whose three nodes lie on the top plane.

## New capabilities

- Top-surface face extraction and area closure check.
- Uniform pressure loading through `*DLOAD` rather than end-face nodal point loads.
- Explicit `FIXED` and `TIP` node sets.
- CalculiX `.dat` nodal block parser for `RF` and `U` output.
- Independent support reaction force and bending-moment balance checks.
- `EQUILIBRIUM_PASS` / `EQUILIBRIUM_REVIEW` result states.
- Pipeline manifest distinguishes solver completion, global equilibrium checks, and still-pending local stress/convergence validation.

## Verification scope

The checker sums the reaction force vectors at fixed-face nodes. It computes the reaction moment by summing `r × RF` at those nodes and compares the z-force resultant and y-axis bending moment against the analytical global-equilibrium requirements for a uniformly distributed load. Defaults: 2% relative force tolerance and 5% relative root bending-moment tolerance.

A global-equilibrium pass is not proof of local stress accuracy, mesh convergence, constitutive-model adequacy, fatigue/buckling performance, code compliance, or design safety. The `.dat` parser is intentionally conservative: missing requested result blocks are errors, not zero results. It reads the final matching nodal block.

## Test evidence

Command: `python -m unittest discover -s tests -v`

Result: **13 tests passed**. Tests cover the original 1D beam solver, Gmsh MSH 2.2 import, geometry generation, top-pressure deck generation, mesh bounds/volume/area checks, CalculiX result-block parsing, missing-output rejection, and independent force/moment equilibrium calculations against a synthetic fixture.

These are automated unit tests and fixture-based checks. They do not establish that Gmsh or CalculiX executed successfully.

## Actual external execution status

The v4 pipeline was invoked in the current build environment. It recorded `BLOCKED_EXTERNAL_TOOLS_MISSING` because neither `gmsh` nor `ccx`/`calculix` was available on PATH. The geometry source and manifest were generated; no actual 3D mesh, solver result, or live equilibrium verification is claimed.

Run on a machine with both tools installed:

```bash
python run_external_v4.py --model examples/benchmark.json --outdir reports/v4_external --mesh-size 0.025
```

## External technical references

- CalculiX `*DLOAD` documentation, including tetrahedral face numbering and pressure loading: https://feacluster.com/CalculiX/ccx_2.18/doc/ccx/node257.html
- CalculiX output variables documentation, distinguishing `.dat` nodal print output from `.frd` output and integration-point vs nodal element output: https://www.feacluster.com/CalculiX/ccx_2.18/doc/ccx/node211.html
- CalculiX `*NODE PRINT` documentation: https://feacluster.com/CalculiX/ccx_2.18/doc/ccx/node307.html

## Remaining work for v5

1. Run a real Gmsh mesh and CalculiX solve in an environment with both executables installed.
2. Validate the actual `.dat` block grammar and output extraction against live solver artifacts.
3. Parse integration-point stresses and independently check stress recovery on a suitable 3D benchmark.
4. Add mesh-refinement convergence studies for displacement and stress quantities.
5. Add checks for mesh shape quality, not only positive tetra volume and geometric closure.
6. Add load-direction and pressure-sign checks against solver output.

Version 4.0 is a research/portfolio prototype, not a certified engineering analysis tool.
