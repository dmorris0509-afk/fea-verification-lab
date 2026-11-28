# Portfolio Case Study — FEA Verification Lab Ω v9.0

## Problem

A simulation pipeline is not reproducible if its external dependencies are implicit or if missing solvers can be mistaken for successful execution.

## Engineering response

Added a documented Ubuntu 24.04 solver environment, a toolchain readiness check, a fail-closed live benchmark runner, and a GitHub Actions workflow that installs Gmsh and CalculiX, runs the unit tests, executes the 3D benchmark, and preserves the resulting evidence as a workflow artifact.

## Evidence boundary

The Python test suite validates the in-repository solver, adapters, parsers, and verification logic. It does not validate the external solver. The live run is considered verified only when the generated manifest explicitly records solver execution and the corresponding mesh, input deck, solver logs, FRD/DAT outputs, and equilibrium evidence are retained.

## Current status

**LIVE-RUN-READY / NOT LIVE-RUN-VERIFIED.** The authoring container has neither `gmsh` nor `ccx` available, and package repository access timed out. The workflow must be run on GitHub Actions or another Ubuntu 24.04 host before claiming an actual CalculiX run.

## Portfolio description

Built a reproducible Python-based structural FEA verification project with a Gmsh-to-CalculiX execution path, environment diagnostics, independent mechanics checks, result extraction, and evidence-preserving CI automation. Clearly separates unit-test evidence from live solver execution and from engineering design approval.
