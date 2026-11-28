# FEA Verification Lab

> **Repository integration status (2026-11-28):** This repository now contains recovered historical source from an archive named `FEA_Verification_Lab_v9_1.zip`. The archive is not internally version-consistent: `pyproject.toml` declares `8.0.0`, while the README and release notes identify the external workflow as `v9.0`. The integration preserves those source labels rather than silently declaring a new v9.1 release. See [`docs/RECOVERY_REVIEW.md`](docs/RECOVERY_REVIEW.md). The 27-test result was independently reproduced in the recovery environment; MacBook validation is recorded separately below. No live Gmsh/CalculiX execution is claimed by this integration.

**A small structural finite-element solver paired with an independent mechanics-based grader.**

This project combines two useful capabilities:

1. **Finite-element analysis (FEA):** solve a cantilever beam under a uniformly distributed transverse load using cubic Hermite Euler-Bernoulli beam elements.
2. **Engineering-simulation verification:** independently calculate the closed-form beam response, compare the FEA result with it, check support-force and support-moment equilibrium, quantify displacement/curvature field error, and create an auditable report.

It is designed as a practical learning project and a first portfolio artifact for simulation engineering, computational mechanics, and verification work.

## What it does

- Accepts an SI-unit beam definition from JSON.
- Assembles and solves the global finite-element stiffness system.
- Computes nodal deflections, rotations, and fixed-support reactions.
- Computes independent Euler-Bernoulli reference values without reusing the FEA result.
- Measures relative L2 error in the displacement and curvature fields using numerical quadrature.
- Checks tip response and global force/moment equilibrium against explicit tolerances.
- Writes `results.json`, `nodal_results.csv`, and a readable Markdown verification report.
- Runs mesh-refinement studies to show how field accuracy changes with element count.

## Quick start

Requirements: Python 3.10+ and NumPy.

```bash
python -m pip install -r requirements.txt
python run_lab.py run --elements 8 --model examples/benchmark.json --outdir reports/run_8
```

Then inspect:

- `reports/run_8/verification_report.md`
- `reports/run_8/results.json`
- `reports/run_8/nodal_results.csv`

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

Run a mesh refinement study:

```bash
python run_lab.py convergence --elements 1 2 4 8 16 32 --model examples/benchmark.json --out reports/convergence.csv
```

Optional editable installation:

```bash
python -m pip install -e .
fea-lab run --elements 8 --model examples/benchmark.json --outdir reports/run_8
```

## Benchmark definition

The bundled example is a rectangular cantilever beam with:

| Parameter | Example value |
|---|---:|
| Length | 1.0 m |
| Width | 0.05 m |
| Height | 0.10 m |
| Young's modulus | 200 GPa |
| Uniform downward load | 1,000 N/m |

The beam is fixed at the left end. The load acts downward over the full span. The section is prismatic and rectangular, with second moment of area \(I=bh^3/12\).

The independent reference checks include:

\[
\delta_{tip}=\frac{qL^4}{8EI},\qquad
\theta_{tip}=\frac{qL^3}{6EI}
\]

\[
|M_{root}|=\frac{qL^2}{2},\qquad
|R_y|=qL,\qquad
\sigma_{max}=\frac{(qL^2/2)(h/2)}{I}
\]

The full displacement profile and curvature profile are also compared at quadrature points, not just at the tip.

## How to change the model

Edit `examples/benchmark.json`. Keep all values in SI units:

- `length_m`, `width_m`, `height_m`: metres
- `youngs_modulus_pa`: pascals
- `poisson_ratio`: dimensionless isotropic elastic material parameter
- `distributed_load_n_per_m`: newtons per metre

The sample model is illustrative, not a recommended real-world component or load case.

## How to interpret the result

`PASS` means the benchmark passed the explicit checks and tolerances in the generated report. `REVIEW` means one or more checks did not pass. Neither status is a general-purpose safety certification.

The default field tolerances are 2% relative L2 error for displacement and 5% for curvature. The root reaction checks use a relative equilibrium tolerance of \(10^{-8}\). Tip deflection and rotation are compared with the closed-form reference at a relative tolerance of \(10^{-6}\).

A useful portfolio demonstration is to run 1, 2, 4, 8, and 16 elements, compare the error trend, explain why the tip quantities and field norms behave differently, and discuss how you would independently validate a result from a commercial or open-source solver.

## Verification design

The project deliberately separates:

- **Model definition:** geometry, material, and loading.
- **Numerical solution:** finite-element assembly and solution.
- **Independent reference:** closed-form mechanics equations.
- **Grading:** comparison metrics, tolerances, equilibrium checks, and status.
- **Evidence:** JSON, CSV, and Markdown outputs.

This separation is the main engineering idea: a solver completing without an error is not proof that its result is physically correct.

## Known scope limits

This is a deliberately bounded 1D Euler-Bernoulli beam benchmark. It assumes linear-elastic material behavior, small displacement/rotation, constant material and section properties, and static uniform loading. It does not model 3D solids, shear deformation, plasticity, contact, buckling, thermal fields, fatigue, dynamics, or nonlinear behavior.

**It does not currently invoke CalculiX or Gmsh.** It gives you a working finite-element model and an independent verification baseline. A next development step would be a Gmsh mesh/geometry adapter and a CalculiX input/output adapter, then use this same reference-and-grader pattern to check the external solver's results.

This educational project is not design advice, a code-compliance assessment, or a substitute for review by a qualified professional engineer. Do not use the example or its outputs to approve a real component.

## Portfolio case study

See [`PORTFOLIO_CASE_STUDY.md`](PORTFOLIO_CASE_STUDY.md) for a concise, reproducible work-sample summary with the demonstration model, actual computed results, engineering interpretation, limitations, and next extension.

## Suggested portfolio description

> Built a reproducible finite-element cantilever-beam benchmark in Python using Euler-Bernoulli beam elements. Implemented independent closed-form mechanics checks, force and moment equilibrium tests, displacement/curvature field-error metrics, mesh-refinement analysis, and machine-readable verification reports. The project separates numerical execution from independent result validation and makes assumptions, tolerances, and limitations explicit.

Use this description only after you have run the project, reviewed the implementation, and can explain the equations, assumptions, and output.

## Version 2 extension: Gmsh + CalculiX preparation

The project includes an optional 3D solid-model preparation path. The original v2/v3 adapter loaded the x=L end face with equivalent nodal forces; that was not a faithful representation of a uniformly distributed beam load. **Version 4 replaces that boundary condition** with pressure on the top face, with pressure magnitude `q / width`, giving the correct total force `q*L` and resultant location at `L/2` for a uniform load.

Run:

```bash
python prepare_external.py --model examples/benchmark.json --outdir reports/external_3d --mesh-size 0.025
```

If Gmsh is installed, the generated deck can be run from its output directory with `ccx cantilever` (using the generated `cantilever.inp` deck (run `ccx cantilever` from the output directory)). The current environment does not include Gmsh or CalculiX, so external solver execution and 3D result validation have **not** been claimed or tested here. The 3D solid model is not numerically interchangeable with the 1D Euler-Bernoulli beam benchmark; a dedicated result extractor and verification profile are required before assigning a PASS status to CalculiX results.

The Gmsh/CalculiX adapter tests validate geometry generation, MSH 2.2 tetrahedron import, and input-deck generation only.

## Version 4 workflow: distributed loading and reaction-equilibrium checks

Run the current orchestration entry point:

```bash
python run_external_v4.py --model examples/benchmark.json --outdir reports/v4_external --mesh-size 0.025
```

The v4 runner:

1. Writes a Gmsh OpenCASCADE solid geometry and requests an ASCII MSH 2.2 tetrahedral mesh.
2. Checks mesh bounds, connectivity, nonzero tetrahedron volumes, solid-volume closure, and top-face area closure.
3. Identifies exposed top faces of C3D4 tetrahedra using CalculiX face numbering and applies uniform pressure `q/width` with `*DLOAD`.
4. Writes fixed-face reaction (`RF`) and tip displacement (`U`) output requests.
5. If Gmsh and CalculiX are installed, executes both tools, parses the final CalculiX `.dat` reaction block, and independently checks support force and bending-moment equilibrium.
6. Writes `run_manifest.json`, logs, `mesh_quality.json`, and `equilibrium_verification.json` where available.

A global-equilibrium pass is deliberately not called a full engineering verification pass. Local stress accuracy, mesh convergence, material-model adequacy, and design safety remain separate checks. The current build environment lacks Gmsh and CalculiX; the actual external run is therefore recorded as `BLOCKED_EXTERNAL_TOOLS_MISSING`. The parser and equilibrium checker are exercised using synthetic `.dat` fixtures, not a live CalculiX run.

Run tests:

```bash
python -m unittest discover -s tests -v
```

See `V4_RELEASE_NOTES.md` for the correction rationale, exact test evidence, source references, and remaining limitations.

## Version 4.0 portfolio extension

Version 4 adds a more faithful 3D load representation and a narrow independent verification layer. For the sample model (`q=1000 N/m`, `L=1 m`, `b=0.05 m`), the pressure is `20,000 Pa`, the resultant is `1,000 N` downward, and its expected centroid is `x=0.5 m`, giving a root bending-moment magnitude of `500 N·m`. The CalculiX adapter uses C3D4 face labels for exposed top-surface triangles and requests support reactions and tip displacements in the ASCII `.dat` file.

The parser supports the CalculiX nodal table blocks requested by `*NODE PRINT` and rejects missing or malformed result blocks. The independent checker sums fixed-face nodal reactions and computes their moment about the global origin. A pass means only that global force and bending-moment balance fall within the configured tolerances; it does not validate local stresses or convergence.

**Current environment status:** 13 automated tests pass. Gmsh and CalculiX are not installed in this build environment, so no live 3D solver result is claimed.

## Version 5.0 — stress arithmetic and mesh-level review

Version 5 adds a solver-neutral stress CSV audit and a mesh-level comparison utility.
The stress audit independently recomputes 3D von Mises equivalent stress from
`sx, sy, sz, txy, tyz, tzx`, and checks a supplied `von_mises` column when present.
It does **not** currently parse CalculiX `.frd` files directly. Export/translation
from a real solver result into the documented CSV schema is still an integration
step and must preserve element identity, integration-point/averaging policy, and units.

Example:

```python
from fea_lab.stress_audit import audit_stress_csv, compare_mesh_levels
print(audit_stress_csv("examples/stress/sample_stress.csv", unit="Pa"))
print(compare_mesh_levels("examples/stress/sample_mesh_levels.csv", tolerance=0.05))
```

The mesh comparison expects at least two rows with `mesh_size` and a quantity column
(default `maximum_von_mises`). It reports successive relative changes. Meeting the
configured tolerance is a screening result, not proof of convergence or design safety.

Version 5.0 does not claim a live CalculiX run, direct FRD extraction, local stress
accuracy, singularity resolution, or structural design certification. External
Gmsh/CalculiX execution remains conditional on those executables being installed.


## Version 6 workflow: native CalculiX ASCII FRD extraction

Version 6 adds a direct reader for CalculiX ASCII long-I10 `.frd` nodal result blocks. It reads the last occurrence of `DISP` and `STRESS`, exports nodal displacement and stress CSV files, and passes the six stress components into the independent von Mises arithmetic audit.

Run after a real CalculiX job has produced an ASCII FRD file using `*NODE FILE` / `*EL FILE` output requests:

```bash
python extract_calculix_frd.py path/to/job.frd --outdir reports/my_frd_run --stress-unit Pa
```

The output includes `nodal_displacement.csv`, `nodal_stress.csv`, and `frd_extraction_report.json`. The parser uses fixed-width fields; it does not split FRD value records on whitespace because adjacent negative E12.5 fields can touch.

**FRD scope limits:** this version supports ASCII long-I10 FRD records only. Binary and short-I5 variants are not supported. CalculiX FRD stress values are extrapolated to nodes; they are not integration-point values and may be less accurate. The stress audit verifies tensor arithmetic, not the physical accuracy or convergence of the stress field. No live CalculiX run is claimed in this release.


## v7.0 integrated FRD post-processing

After a successful CalculiX run, the external pipeline now extracts final-increment nodal displacement and stress records from the FRD file, exports CSV files, independently recomputes von Mises stress, and writes `postprocess_verification.json`. FRD stress remains nodal extrapolated stress, not integration-point stress. See `V7_RELEASE_NOTES.md` and `PORTFOLIO_CASE_STUDY_V7.md`.

Run the external workflow with `python run_external_v4.py --model examples/benchmark.json --outdir reports/live_v7`. Gmsh and CalculiX must be installed for live execution.


## v8.0 — Engineering Evidence Assessment

Version 8 adds a rule-based screening layer that records model assumptions and distinguishes demonstrated checks from missing evidence. It can flag low slenderness for beam-theory review, missing material/design allowables, missing mesh-convergence evidence, missing mesh-quality evidence, and exceedance of a user-supplied allowable when a stress result is provided. It emits JSON plus a self-contained HTML dashboard.

```bash
python run_lab.py assess --model examples/benchmark.json \
  --allowable-stress-pa 150000000 \
  --observed-max-von-mises-pa 6000000 \
  --convergence-change 0.02 \
  --mesh-min-quality 0.35 \
  --outdir reports/assessment
```

Open `reports/assessment/index.html` in a browser. Omit any unknown evidence input rather than guessing; the assessment will return `REVIEW`. A complete `SCREENING_PASS` is not design approval. The user must supply defensible, project-specific allowables, load cases, units, mesh-quality metric definitions, and convergence evidence. The tool does not certify code compliance, fatigue, buckling, contact, or structural safety.

## Version 9 workflow: reproducible live-solver environment

Version 9 adds an Ubuntu 24.04 Dockerfile, an external-toolchain diagnostic, a fail-closed live benchmark runner, and a GitHub Actions workflow. This makes the Gmsh → CalculiX path reproducible on a host with Docker or GitHub Actions access.

Check local availability:

```bash
python3 scripts/doctor.py
```

Run the external benchmark when both executables are installed:

```bash
scripts/run_live_benchmark.sh
```

Build and inspect the container environment:

```bash
docker build -t fea-verification-lab:v9 .
docker run --rm fea-verification-lab:v9
```

The live workflow can also be triggered from GitHub Actions via **Live Gmsh + CalculiX benchmark**. It uploads `reports/v9_live_benchmark/` as an artifact, including the run manifest, mesh, solver deck, logs, and available result evidence.

**Current v9 status: LIVE-RUN-READY / NOT LIVE-RUN-VERIFIED.** The authoring environment does not contain `gmsh` or `ccx`; local package repository access timed out. The readiness diagnostic correctly exits nonzero when either solver is missing. Do not describe the v9 build as a live CalculiX run until a CI or local execution artifact records `claims.solver_executed=true` and the actual solver outputs are inspected.
