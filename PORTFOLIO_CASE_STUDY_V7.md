# Portfolio Case Study — FEA Verification Lab Ω v7.0

## Project
An engineering simulation workflow that separates solver execution from independent evidence checks.

## Problem
A finite-element solver can complete successfully while the modeled physics, numerical solution, or interpretation remains questionable. A useful engineering workflow must preserve execution provenance and independently inspect results.

## v7.0 contribution
The release integrates native CalculiX ASCII FRD post-processing into the existing external pipeline. After successful solver execution, the workflow extracts the final available nodal displacement and stress blocks, writes normalized CSV artifacts, independently recomputes von Mises stress from six stress components, and records the result in a machine-readable verification report and run manifest.

## Architecture
1. Gmsh geometry and mesh generation (when installed).
2. Mesh geometry and volume quality gates.
3. CalculiX C3D4 input deck generation.
4. External solver execution with captured stdout/stderr.
5. Independent global reaction force and moment equilibrium checks.
6. FRD nodal displacement and stress extraction.
7. Independent stress tensor arithmetic audit.
8. Explicit claims and limitations in the run manifest.

## Test evidence
The local automated suite completed **22 tests successfully**. These tests include fixture-based FRD extraction and an integrated post-processing regression test. Gmsh and CalculiX were not installed in the development environment, so this is not evidence of a live external solver run.

## Known limitations
FRD stress values are nodal extrapolations, not integration-point stresses. The current audit verifies tensor arithmetic, not stress-field accuracy. Integration-point result recovery, systematic multi-mesh convergence, singularity assessment, and design adequacy remain future work.

## Portfolio positioning
Demonstrates Python engineering automation, computational mechanics fundamentals, external solver orchestration, result parsing, reproducibility, and evidence-aware verification. Do not claim professional FEA sign-off or live CalculiX experience until independently executed and reviewed against a real solver installation and appropriate engineering benchmarks.
