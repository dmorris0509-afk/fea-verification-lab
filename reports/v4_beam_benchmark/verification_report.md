# FEA Verification Report — Cantilever Beam Benchmark

**Overall status: PASS**

## Model definition

- Length: 1 m
- Rectangular section: 0.05 m × 0.1 m
- Young's modulus: 2e+11 Pa
- Uniform downward load: 1000 N/m
- Mesh: 8 two-node Euler-Bernoulli beam elements
- Second moment of area: 4.1666667e-06 m⁴

## Verification metrics

| Metric | FE result | Independent reference | Relative error |
|---|---:|---:|---:|
| Tip deflection | 0.00015 m | 0.00015 m | 1.814e-13 |
| Tip rotation | 0.0002 rad | 0.0002 rad | 2.166e-13 |
| Vertical reaction | -1000 N | -1000 N | 6.912e-14 |
| Root reaction moment | -500 N·m | -500 N·m | 6.378e-14 |
| Displacement field (relative L2) | 6.398e-06 | tolerance 2.000e-02 | — |
| Curvature field (relative L2) | 2.604e-03 | tolerance 5.000e-02 | — |
| Maximum bending stress | 5984375 Pa | 6000000 Pa | 2.604e-03 |

## Individual checks

- [x] tip deflection matches reference
- [x] tip rotation matches reference
- [x] vertical reaction equilibrium
- [x] moment reaction equilibrium
- [x] displacement field within tolerance
- [x] curvature field within tolerance
- [x] maximum bending stress within 2 percent

## Assumptions and limitations

- Linear elastic Euler-Bernoulli beam theory only.
- Small displacement and small rotation assumptions.
- Prismatic rectangular cross-section and constant material properties.
- Static uniform transverse load; no shear deformation, plasticity, contact, buckling, or dynamics.
- This benchmark is not a design certification or substitute for a qualified engineer's review.

## Reproducibility

The model inputs, node-level results, reference values, checks, and tolerances are stored in `results.json`; node-level values are also available in `nodal_results.csv`.

This is a self-contained educational beam-FEA benchmark. It does **not** claim to be a CalculiX or Gmsh run. A solver-specific adapter can be added later and checked against the same independent reference solution.
