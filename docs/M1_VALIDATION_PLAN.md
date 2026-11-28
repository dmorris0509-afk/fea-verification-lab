# M1 — Independent Numerical Validation Plan

**Status:** IMPLEMENTED STUDY HARNESS; LIVE MULTI-MESH RESULTS PENDING.

## Scope

Run seven Gmsh/CalculiX C3D4 meshes for the same cantilever model, preserving each mesh, deck, solver output, FRD/DAT files, manifest, and pre-solver quality evidence. Extract nodal displacement and stress and compare selected quantities against independent mechanics references.

## Quantities of interest

1. Mean and maximum absolute vertical displacement on the free-end plane, compared with the Euler-Bernoulli tip-deflection reference.
2. Global maximum extrapolated nodal von Mises stress, reported separately because the fixed-support region may be mesh-sensitive.
3. Midspan outer-fibre nodal von Mises stress monitor, defined as nodes within 7.5% of beam length around midspan and at least 40% of half-depth from the neutral plane. A nearest-node fallback is used only if that band contains no nodes.
4. Global support-force and support-bending-moment equilibrium errors.
5. Mesh counts, geometric volume/load checks, mesh hash, and solver/post-processing status.

## Screening criterion

The finest two mesh levels are compared for mean tip displacement and the midspan stress monitor. A 5% successive-change threshold is used as a screening indicator only. The midspan monitor peak is compared with the Euler-Bernoulli bending-stress reference at the peak node’s actual x-coordinate, rather than the centre of the monitor band. The study does not claim asymptotic convergence from two levels; trend inspection across all five levels remains required.

## Interpretation boundaries

- FRD stress values are extrapolated nodal values, not integration-point stress.
- The global maximum nodal stress is reported separately and may be influenced by the fixed-support boundary region.
- Euler-Bernoulli beam theory is a simplified 1D reference and omits 3D effects and shear deformation.
- Passing global equilibrium does not establish local stress accuracy.
- No design approval, safety certification, or material adequacy conclusion is made.

## Evidence outputs

`mesh_study_summary.csv`, `mesh_study_summary.json`, `M1_MESH_STUDY_REPORT.md`, and one complete evidence directory per mesh level are uploaded as the `fea-m1-mesh-study-evidence` workflow artifact.
