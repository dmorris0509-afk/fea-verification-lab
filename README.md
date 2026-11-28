# FEA Verification Lab Ω

A reproducible engineering software project for finite-element analysis
verification, mesh-quality assessment, solver-result inspection, and
engineering evidence reporting.

## Objectives

- Establish independent analytical reference solutions.
- Generate and inspect meshes using Gmsh.
- Prepare and execute CalculiX solver workflows.
- Check equilibrium, displacement, stress, and convergence behavior.
- Preserve reproducible evidence for every benchmark.

## Technology

- Python
- Gmsh
- CalculiX
- pytest
- GitHub Actions

## Project status

**Initial repository bootstrap — v0.1.0**

Earlier development discussions referenced prior FEA Verification Lab versions.
Their implementation files, historical test counts, and external solver
results have not yet been independently verified in this repository.

No actual Gmsh or CalculiX execution is claimed by this initial release.

## Evidence policy

Software unit tests, analytical verification, numerical convergence,
and external solver execution are distinct evidence categories.

A passing software test suite does not establish that an engineering
simulation is physically valid or suitable for design certification.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```
