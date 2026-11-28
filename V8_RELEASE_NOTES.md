# FEA Verification Lab Ω — v8.0 Release Notes

## Engineering Evidence Assessment

Version 8 introduces a conservative, rule-based screening layer. It records the model inputs and supplied evidence, then returns `SCREENING_PASS`, `REVIEW`, or `FAIL` with traceable findings.

### Added
- Beam-model slenderness screening to flag when Euler-Bernoulli assumptions need additional scrutiny.
- Explicit handling of missing material/design allowable and missing stress results.
- Comparison of a supplied maximum von Mises stress against a user-supplied allowable.
- Screening of a supplied final-step mesh convergence change (default threshold 5%).
- Recording of a user-supplied normalized mesh quality value, without assuming it proves mesh adequacy.
- JSON assessment output and a standalone HTML dashboard.
- CLI command: `python run_lab.py assess ...`.

### Validation
- 27 automated tests pass, including five new judgment/evidence tests.
- CLI smoke test writes JSON and HTML assessment outputs.

### Important scope boundary
This is a screening aid, not a certified engineering review or design approval. It does not independently establish that the allowable is appropriate, that the stress result is a converged design quantity, or that the model represents all relevant load cases. It does not certify fatigue, buckling, contact, code compliance, or structural safety. Missing evidence produces `REVIEW`, not an assumed pass.

### External execution status
Gmsh and CalculiX live execution remains a separate environment-dependent milestone. Native FRD parser tests use fixtures; no claim of a live external solver run is made in this release.
