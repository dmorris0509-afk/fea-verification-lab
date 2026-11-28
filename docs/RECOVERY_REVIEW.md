# v9.1 Source Recovery Review

**Source package:** `FEA_Verification_Lab_v9_1.zip`
**Source archive SHA-256:** `75b35df01fe7dce284b387624c4c8f47596854698fef59d31690839189aa5f71`
**Review disposition:** RECOVERED SOURCE — REVIEWED; NOT YET MERGED INTO THE PUBLIC REPOSITORY

## Integrity and local test evidence

- ZIP integrity check: passed.
- Extracted source files: 74 retained files after excluding Python bytecode caches and the empty temporary test file.
- `python3 -m pytest -q`: 27 passed.
- `python3 -m unittest discover -s tests -v`: 27 passed.
- Python compile check: passed.
- `bash -n scripts/run_live_benchmark.sh`: passed.

These results were obtained in the review container. They do not establish external Gmsh or CalculiX execution.

## Important source inconsistencies

1. The archive filename identifies the source as v9.1, but `pyproject.toml` declares package version `8.0.0`.
2. The README's live-solver section identifies the workflow as v9.0; `V9_RELEASE_NOTES.md` is also v9.0.
3. The workflow file's push filters include `run_external_v4.py` and source paths; its manual dispatch is also enabled.
4. The runner's success gate accepts two explicit completed statuses and requires `claims.solver_executed=true`. The workflow's artifact upload is configured with `if: always()` and `if-no-files-found: warn`.

Do not silently rewrite these historical version labels. Reconcile them in a separately reviewed integration commit.

## Engineering and verification boundaries

- The 1D Euler-Bernoulli beam benchmark is independent from the 3D tetrahedral CalculiX model; results are not interchangeable.
- The FRD parser is for long-ASCII nodal blocks. It rejects unsupported formats rather than guessing.
- FRD stress is extrapolated nodal stress, not integration-point stress.
- The current 3D workflow does not establish mesh convergence, integration-point stress verification, constitutive-model adequacy, or design acceptance.
- Actual Gmsh mesh generation and CalculiX execution remain unverified until a live run produces and preserves the mesh, input deck, solver logs, FRD/DAT files, and manifest.

## Recommended integration sequence

1. Preserve this recovered source as a distinct historical baseline.
2. Review the version metadata discrepancy and document the chosen release identity.
3. Integrate the source tree into `dmorris0509-afk/fea-verification-lab` without overwriting the initial bootstrap silently.
4. Run both pytest and unittest discovery on the MacBook repository.
5. Run `scripts/doctor.py` and record tool availability.
6. Execute the live benchmark only when Gmsh and CalculiX are available; inspect all generated evidence before making any external-solver claim.
