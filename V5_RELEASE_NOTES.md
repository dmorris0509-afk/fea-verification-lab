# FEA Verification Lab Ω — v5.0 release notes

## Added
- Solver-neutral 3D stress tensor audit from normalized CSV.
- Independent von Mises recomputation from six stress components.
- Optional comparison against a solver-supplied von Mises column.
- Mesh-level quantity-of-interest comparison with explicit relative-change reporting.
- Sample input files and Python usage examples.

## Validation
- Automated test suite: 18/18 passed in the local Python environment.
- Tests cover baseline beam solver, mesh/deck adapters, equilibrium result parsing,
  missing reaction rejection, stress invariant arithmetic, mismatch rejection, and
  mesh-level comparison.

## Explicit limitations
- No direct CalculiX FRD parser is included in this release.
- No live Gmsh or CalculiX execution is claimed by the test suite.
- Stress CSV audit verifies tensor arithmetic, not whether the stress field is
  physically accurate, converged, free of singularities, or safe for design.
- Mesh-level comparison is a screening check and requires engineering interpretation.
