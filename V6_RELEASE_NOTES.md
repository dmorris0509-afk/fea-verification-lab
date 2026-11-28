# FEA Verification Lab Ω — v6.0 release notes

## Delivered
- Native reader for CalculiX ASCII long-I10 `.frd` nodal result blocks.
- Fixed-column parsing of `-4`, `-5`, `-1`, and `-3` records.
- Last-occurrence extraction for requested result blocks (`DISP`, `STRESS`).
- Nodal displacement CSV export.
- Nodal stress CSV export using `node_id` (not mislabelled as element IDs).
- Integration with the independent six-component von Mises arithmetic audit.
- JSON extraction report that preserves scope warnings.
- Reproducible FRD fixture and command-line extraction script.

## Verification
- Automated tests: 21/21 passed.
- Added tests cover last-block extraction, fixed-width records with adjacent negative fields, stress export/audit integration, and missing-block rejection.
- The fixture is synthetic and exercises parser behavior; it is not output from a live CalculiX run.

## Important limits
- ASCII long-I10 FRD only; binary and short-I5 formats are not supported.
- FRD stress values are extrapolated nodal values, not integration-point values. CalculiX documentation explicitly distinguishes nodal extrapolated results from integration-point results and notes the latter are more accurate for element variables. See the CalculiX output-variable documentation: https://www.feacluster.com/CalculiX/ccx_2.18/doc/ccx/node211.html
- The current extraction audit validates tensor arithmetic and preserves node identifiers. It does not prove stress-field accuracy, convergence, singularity resolution, or design safety.
- No live CalculiX or Gmsh execution is claimed; those executables are not installed in this build environment.
