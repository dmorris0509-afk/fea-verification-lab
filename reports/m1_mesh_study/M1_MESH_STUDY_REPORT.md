# M1 — 3D Mesh Refinement Study

**Status:** SCREENING_TOLERANCE_MET

Mesh levels: 7; successive-change screening tolerance: 5.0%.

| h (m) | Nodes | C3D4 elements | Mean tip | Tip error vs beam | Midspan stress monitor | Global max nodal stress |
|---:|---:|---:|---:|---:|---:|---:|
| 0.05000 | 176 | 422 | 9.113080e-05 | 64.60% | 9.332325e+05 Pa | 3.513736e+06 Pa |
| 0.03500 | 370 | 919 | 1.219344e-04 | 23.02% | 1.412516e+06 Pa | 4.024871e+06 Pa |
| 0.02500 | 678 | 1986 | 1.311691e-04 | 14.36% | 1.430932e+06 Pa | 4.339619e+06 Pa |
| 0.02000 | 1099 | 3415 | 1.362053e-04 | 10.13% | 1.597928e+06 Pa | 4.608919e+06 Pa |
| 0.01500 | 2257 | 8149 | 1.418008e-04 | 5.78% | 1.722714e+06 Pa | 5.423214e+06 Pa |
| 0.01250 | 3536 | 13429 | 1.438384e-04 | 4.28% | 1.787212e+06 Pa | 5.259123e+06 Pa |
| 0.01000 | 6011 | 25050 | 1.460610e-04 | 2.70% | 1.875958e+06 Pa | 5.396660e+06 Pa |

## Finest-level changes

- Mean tip displacement: 1.522%
- Midspan outer-fibre nodal stress monitor: 4.731%
- Global maximum nodal stress change: 2.549%
- Midspan monitor peak-node error versus the beam reference at the same x: 2.100%

## Interpretation boundaries

- A small change between the final two meshes is a screening indicator, not proof of asymptotic convergence.
- Stress is extrapolated nodal FRD stress, not integration-point stress.
- The fixed-support global stress maximum may be mesh-sensitive and is reported separately.
- The Euler-Bernoulli reference omits 3D effects and shear deformation; comparisons are diagnostic, not acceptance criteria.
- No design safety or certification conclusion is made.
