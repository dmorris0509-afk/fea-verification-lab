# Portfolio Case Study — FEA Verification Lab Ω v6.0

## Objective
Build a reproducible Python workflow that separates solver execution from independent result checks and evidence reporting.

## v6 contribution
Implemented a native reader for CalculiX ASCII long-I10 FRD result records. The reader extracts the last requested displacement (`DISP`) and stress (`STRESS`) blocks using fixed-column parsing, exports nodal fields to CSV, and independently recomputes von Mises stress from the six symmetric stress components.

## Verification evidence
The local automated suite passes 21/21 tests. New tests exercise fixed-width parsing, adjacent negative scientific-notation fields, extraction of displacement and stress, last-block selection, export into the stress audit, and rejection of missing datasets. Tests use a synthetic FRD fixture, not a live solver result.

## Engineering judgment
The FRD stress data are nodal/extrapolated values. They should not be represented as integration-point stress results. A small arithmetic discrepancy check cannot establish stress convergence, resolve singularities, or establish design adequacy. The current parser intentionally supports only ASCII long-I10 records and rejects unsupported variants rather than silently guessing.

## Honest capability statement
Built a Python-based FEA verification workbench with a beam benchmark, independent mechanics checks, Gmsh/CalculiX deck preparation, stress tensor auditing, mesh-level comparisons, and a native CalculiX ASCII FRD nodal-result extractor. Validated parser and audit behavior with 21 automated tests. Live Gmsh/CalculiX execution and validation against a real solver-generated FRD file remain pending.
