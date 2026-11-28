# FEA Verification Lab Ω — v9.0 Release Notes

## Purpose

Version 9 focuses on reproducible provisioning and execution of the external Gmsh → CalculiX workflow. It does not claim that the external solvers ran in the authoring environment.

## Added

- Ubuntu 24.04 Docker image definition with Gmsh and CalculiX packages.
- External-toolchain doctor that reports executable discovery and readiness.
- One-command live benchmark runner that refuses to treat missing solver execution as success.
- GitHub Actions workflow on Ubuntu 24.04 to install tools, run the unit suite, execute the live 3D benchmark, and upload solver evidence.
- Evidence artifact path: `reports/v9_live_benchmark/`.

## Validation performed in this build environment

- Existing v8 unit suite: 27 tests passed.
- Python syntax compilation for the new doctor script: passed.
- Shell syntax validation for the live runner: passed.
- YAML parsed/inspected as a workflow source file.
- Local environment probe: Gmsh and CalculiX executables are absent; live solver execution was therefore not performed here.

## External execution boundary

A live result is established only when the workflow artifact contains a run manifest with `claims.solver_executed=true`, solver logs, generated mesh/deck, and CalculiX result files. A green unit-test suite or successful Dockerfile authoring is not evidence of solver execution. The current v9 build is **LIVE-RUN-READY / NOT LIVE-RUN-VERIFIED**.

## Known limitations

- The live workflow is configured for Ubuntu 24.04 package availability; package changes may require maintenance.
- The existing postprocessor checks FRD nodal output and global equilibrium. Integration-point stress recovery and mesh-convergence verification remain future work.
- No result from this educational benchmark certifies a real design or replaces review by a qualified professional engineer.
