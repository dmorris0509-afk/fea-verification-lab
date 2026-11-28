# M2 — Integration-Point Stress Recovery

**Status:** ROOT_STRESS_REFINEMENT_GROWTH_REVIEW_REQUIRED

Mesh levels: 7; finest-level successive-change screening tolerance: 5.0%.

| h (m) | Nodes | C3D4 | Max IP von Mises (MPa) | Root 10% max IP von Mises (MPa) | Midspan outer-fibre IP von Mises (MPa) | Midspan |Sxx| error vs beam |
|---:|---:|---:|---:|---:|---:|---:|
| 0.05000 | 176 | 422 | 4.4675 | 4.4675 | 0.8511 | 27.58% |
| 0.03500 | 370 | 919 | 4.6858 | 4.6858 | 1.7344 | 4.32% |
| 0.02500 | 678 | 1986 | 5.1935 | 5.1935 | 1.9257 | 21.85% |
| 0.02000 | 1099 | 3415 | 5.4635 | 5.4635 | 1.9190 | 4.63% |
| 0.01500 | 2257 | 8149 | 5.6291 | 5.6291 | 1.9669 | 10.27% |
| 0.01250 | 3536 | 13429 | 5.9341 | 5.9341 | 1.8421 | 10.34% |
| 0.01000 | 6011 | 25050 | 6.0568 | 6.0568 | 1.8787 | 12.90% |

## Finest-level successive changes

- global_max_ip_von_mises_pa: 2.026%
- root_10pct_max_ip_von_mises_pa: 2.026%
- midspan_outer_fibre_max_ip_von_mises_pa: 1.944%
- Root 10% region total growth from coarsest to finest: 26.240%
- Root stress increased monotonically across all seven levels: True

## Fixed-support interpretation

The root-region maximum increased monotonically across every refinement level. The final two meshes differ by less than the screening tolerance, but the full refinement history shows continued growth. Do not treat the fixed-support peak as converged; investigate the boundary-condition corner, local mesh topology, and a physically appropriate stress-evaluation region before drawing a design conclusion.

## Interpretation boundaries

- CalculiX DAT S values are element integration-point Cauchy stresses; FRD S values are extrapolated to nodes and averaged across connected elements.
- C3D4 linear tetrahedra use one integration point; the DAT coordinate is checked against each element centroid.
- A stable maximum over a finite root zone is not proof that a mathematical boundary singularity has been resolved.
- The root 10% band is a diagnostic region, not a standards-based stress classification.
- The Euler-Bernoulli beam reference is a simplified 1D comparison and not a 3D stress acceptance criterion.
- No material yield, allowable, fatigue, fracture, safety factor, or design approval is assessed.
