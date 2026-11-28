# FEA Verification Lab Ω — v7.0 Release Notes

## Release scope

v7.0 integrates native CalculiX FRD post-processing into the existing Gmsh → mesh validation → CalculiX deck → solver → equilibrium workflow.

### Added
- Integrated FRD extraction after a successful CalculiX run.
- Exports last-increment nodal displacement to `postprocess/nodal_displacement.csv`.
- Exports last-increment nodal stress tensor components to `postprocess/nodal_stress.csv`.
- Independently recomputes von Mises stress from the six extracted tensor components.
- Writes `postprocess_verification.json` and records post-processing claims in `run_manifest.json`.
- Adds an integrated FRD post-processing regression test.

### Verification
- Automated test suite: **22/22 passed** in the development environment.
- Gmsh and CalculiX executables were not present in this environment. Consequently, no live external mesh generation or solver run is claimed by this release.

### Interpretation limits
- FRD stress records in this implementation are nodal extrapolated stresses, not integration-point stresses.
- The tensor audit verifies the von Mises calculation from the reported components; it does not establish the accuracy of the underlying stress field.
- Mesh convergence, singularity resolution, constitutive-model adequacy, and design safety remain separate checks.
- A solver exit code of zero is not equivalent to engineering verification.

## Run

```bash
python -m pip install -r requirements.txt
python run_external_v4.py --model examples/benchmark.json --outdir reports/live_v7
```

The existing script name is retained for compatibility; the run manifest identifies workflow version 7.0.
