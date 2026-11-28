# M1 — Independent Numerical Validation Plan

**Status:** SEVEN-LEVEL LIVE STUDY COMPLETED — SCREENING TOLERANCE MET; ENGINEERING CONVERGENCE AND DESIGN VALIDATION NOT CERTIFIED.

**Successful GitHub Actions run:** [46191077947](https://github.com/dmorris0509-afk/fea-verification-lab/actions/runs/46191077947)
**Source commit:** `cd95a920bee0e9e08a380d718c859b0262b1941a`

## Recorded M1 result

- Seven Gmsh/CalculiX meshes from `h=0.05 m` through `h=0.01 m` completed; the finest mesh contains 6,011 nodes and 25,050 first-order tetrahedra.
- All seven runs passed the mesh pre-checks, global support force/moment equilibrium checks, and FRD post-processing.
- At the finest level, mean free-end vertical displacement was `1.46061e-4 m`, 2.70% below the Euler-Bernoulli reference `1.50e-4 m`.
- The final two meshes changed mean tip displacement by 1.52% and the midspan outer-fibre nodal stress monitor by 4.73%, within the 5% screening threshold.
- The monitor peak was 2.10% from the beam reference evaluated at that same node's longitudinal coordinate.
- The global maximum extrapolated nodal von Mises stress changed by 2.55% between the final two meshes; it is reported separately because the fixed-support region may be mesh-sensitive.

The result is labelled `SCREENING_TOLERANCE_MET`, not a formal proof of asymptotic convergence. See `reports/m1_mesh_study/` for the committed summary CSV, JSON, and report. The full per-mesh evidence (mesh, deck, FRD/DAT, logs, and manifests) is preserved in the GitHub Actions artifact `fea-m1-mesh-study-evidence` for run 46191077947.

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

## M2 — Integration-point stress recovery (in progress)

The CalculiX input deck now requests `COORD, S` through `*EL PRINT, ELSET=EALL`, in addition to the existing FRD nodal stress output. CalculiX documents `*EL PRINT` stress as integration-point output in the ASCII `.dat` file, while `*EL FILE` writes element stresses extrapolated to and averaged at nodes in the `.frd` file. M2 will parse the actual `.dat` records, preserve element and integration-point identity, compare integration-point tensors against the FRD nodal results without conflating the two, and add a fixed-support stress concentration review.

**M2 status:** the `COORD,S` request has been exercised against a fresh live CalculiX run. The strict parser recovered 1,986 element/IP stress tensors for 1,986 C3D4 elements, joined them to 1,986 integration-point coordinates, verified all element IDs and tensor arithmetic, and checked the DAT coordinates against independent tetrahedron centroids (maximum discrepancy approximately `5.01e-8 m`). The seven-level M2 stress-recovery study is now the active validation task; its convergence and support-region conclusions remain pending.


## M2 — Seven-level integration-point stress results (review required)

The live seven-level CalculiX study completed successfully in workflow run [46191675124](https://github.com/dmorris0509-afk/fea-verification-lab/actions/runs/46191675124). All 7 meshes passed integration-point record coverage, C3D4 centroid-coordinate checks, stress tensor arithmetic, and support equilibrium. The finest mesh contained 25,050 C3D4 elements and 25,050 integration-point stress records.

The finest-level changes were 2.03% for global maximum integration-point von Mises stress, 2.03% for the root 10% region maximum, and 1.94% for the midspan outer-fibre monitor. However, the root-region maximum increased monotonically from 4.467 MPa on the coarsest mesh to 6.057 MPa on the finest mesh (35.6% total growth). Therefore the small change between the final two meshes is insufficient to claim fixed-support stress convergence. The root peak remains under review as a possible boundary-condition stress concentration or singularity indicator; no singularity is asserted or resolved by this study.

The study distinguishes DAT integration-point stresses from FRD extrapolated/averaged nodal stresses. The beam-reference comparison at midspan is diagnostic only. Material allowables, yield, fatigue, fracture, and design safety remain outside scope.
