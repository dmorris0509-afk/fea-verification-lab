# Portfolio Case Study: Finite-Element Simulation with Independent Verification

## Project
**FEA Verification Lab — Cantilever Beam Benchmark**

## Problem
A cantilever beam is fixed at one end and subjected to a constant transverse load over its span. The goal is to calculate its structural response and, separately, establish whether the numerical result is consistent with mechanics and global equilibrium.

## Implementation
I built a Python finite-element workflow using two-node cubic Hermite Euler-Bernoulli beam elements. The program assembles the global stiffness matrix, applies the consistent distributed-load vector, enforces the cantilever boundary conditions, solves for nodal deflections and rotations, and recovers the support reactions.

I then implemented a separate verification layer based on closed-form Euler-Bernoulli equations. It checks tip displacement and rotation, vertical-force equilibrium, root-moment equilibrium, displacement-field error, curvature-field error, and maximum outer-fiber bending stress. The outputs are preserved as JSON, CSV, and a Markdown report.

## Demonstration model and result
The demonstration uses a 1.0 m long rectangular beam (0.05 m × 0.10 m), Young's modulus of 200 GPa, and a uniform load of 1,000 N/m. The mesh contains 8 beam elements.

| Quantity | FEA result | Independent reference |
|---|---:|---:|
| Tip deflection | 0.000150 m | 0.000150 m |
| Tip rotation | 0.000200 rad | 0.000200 rad |
| Vertical support reaction | −1,000 N | −1,000 N |
| Root support moment | −500 N·m | −500 N·m |
| Maximum bending stress | 5.984 MPa | 6.000 MPa |

The normalized displacement-field error is approximately 0.00064%, and the normalized curvature-field error is approximately 0.2604%. All configured verification checks pass for this benchmark run.

## Engineering judgment demonstrated
A solver finishing successfully is not, by itself, evidence that a simulation is correct. This project makes the verification layer explicit: it checks quantities with independent analytical references, tests force and moment balance, measures field-level differences, and records the assumptions and tolerances used to reach its result.

## Scope and limitations
This is a bounded 1D, linear-elastic Euler-Bernoulli beam benchmark. It assumes small deflection and rotation, constant section/material properties, and static uniform loading. It is not a 3D solid simulation and does not yet call CalculiX or Gmsh. It is a foundational work sample, not evidence of prior professional experience with those tools. No result from this educational model should be used to approve a real component.

## Reproduction

```bash
python -m pip install -r requirements.txt
python run_lab.py run --elements 8 --model examples/benchmark.json --outdir reports/reproduced
python -m unittest discover -s tests -v
```

## Next technical extension
Add a Gmsh geometry/mesh generation stage and a CalculiX adapter. The adapter should import solver outputs into a normalized result schema, preserve solver input/output files, and run the same independent checks wherever the formulations are comparable. The external solver's element type, mesh, units, boundary conditions, result extraction, and sign conventions must be verified before grading its outputs.
