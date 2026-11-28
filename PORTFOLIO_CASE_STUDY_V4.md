# Portfolio Case Study — FEA Verification Lab Ω v4.0

## Project

A reproducible structural simulation and verification workflow combining a Python finite-element benchmark with a 3D Gmsh-to-CalculiX preparation and result-checking pipeline.

## Engineering problem

A rectangular cantilever beam is fixed at one end and subjected to a uniformly distributed downward transverse load. The 3D solver model must represent that physical load case faithfully, and the resulting support reactions must satisfy independent global equilibrium checks.

## What I implemented

- A Python Euler-Bernoulli finite-element beam solver with a separate closed-form reference solution.
- Displacement and curvature field-error metrics, reaction checks, and mesh-refinement reporting.
- A Gmsh geometry and first-order tetrahedral mesh adapter.
- A C3D4 CalculiX deck generator.
- A top-surface pressure boundary condition, `p=q/b`, replacing the earlier end-face nodal load.
- A conservative CalculiX `.dat` nodal table reader for fixed-face reactions and tip displacements.
- An independent equilibrium checker summing support forces and moments from nodal reactions.
- Run manifests and explicit status boundaries separating solver completion from engineering verification.

## Sample benchmark

| Quantity | Value |
|---|---:|
| Beam length | 1.0 m |
| Width | 0.05 m |
| Height | 0.10 m |
| Young's modulus | 200 GPa |
| Distributed load | 1,000 N/m downward |
| Applied top pressure | 20,000 Pa |
| Total applied force | 1,000 N |
| Load resultant location | x = 0.5 m |
| Root bending-moment magnitude | 500 N·m |

## Verification architecture

The project separates model definition, numerical execution, analytical reference, result extraction, independent grading, and evidence. The 3D checker verifies global force and y-axis bending-moment balance using the support reaction forces reported by CalculiX. It does not infer missing data as zero and does not equate a successful solver process with a verified result.

## Test evidence and limitations

The current automated suite has **13 passing tests**, including synthetic fixture tests for CalculiX `.dat` extraction and equilibrium calculations. The build environment does not contain Gmsh or CalculiX, so a live 3D mesh and solver run have not yet been completed. The current status is therefore `BLOCKED_EXTERNAL_TOOLS_MISSING`, not a live 3D simulation PASS.

The global-equilibrium checker is not a substitute for local stress validation, mesh convergence, element-quality assessment, material-model validation, code compliance, or professional engineering review.

## Portfolio positioning

> Developed a reproducible finite-element verification prototype combining Python beam analysis, Gmsh tetrahedral meshing, CalculiX input generation, distributed pressure loading, conservative solver-output parsing, and independent force/moment equilibrium checks. Designed explicit evidence and status boundaries so solver completion is not misrepresented as engineering validation.

Use this description accurately: the Gmsh/CalculiX pipeline is implemented and fixture-tested, but live external solver execution remains pending until run in an environment with both tools installed.
