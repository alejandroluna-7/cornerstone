# Project Context
{{cookiecutter.description}}

# Build & Test Commands
- **Install dependencies**: `pip install -e ".[dev]"`
- **Lint**: `ruff check src/ tests/`
- **Type check**: `mypy src/`
- **Run tests**: `pytest tests/ -v`
- **Run server**: `python -m {{cookiecutter.package_name}}.server`

# First Sprint Goal
Make `pytest tests/ -v` go from red to green by implementing the stubs in `src/`.
Each stub corresponds to a verified `.feature` file — the test failure IS the spec.

# Code Style & Guidelines
- **ADR-First Mandate**: Write an ADR in `docs/adr/` before changing any source code in `src/`.
- **BDD contract**: Do not change `.feature` files without team review — they are the verified behavior contract.
- **Traceability**: Every tool/function must trace back to a feature file or an explicit ADR.

# Core Directives
Read @AGENTS.md for routing directives and skill activations.
