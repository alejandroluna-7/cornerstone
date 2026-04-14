# ADR-0043: Removal of Deprecated Artifacts (Builder, Root Template, and Legacy Scripts)

## Status
Accepted

## Date
2026-04-09

## Context
Over the past several iterations, Cornerstone has evolved significantly in its architecture:
1. **ADR-0024 (Cornerstone Starters System)** introduced the `cornerstone/data/starters/` directory, moving away from the single `builder/` prototype.
2. **ADR-0025 and ADR-0026** migrated the CLI logic from standalone scripts (`tools/cornerstone.py` and `tools/run_swarm_eval.py`) into a proper Python package (`cornerstone/cli.py` and `cornerstone/runtime/`).
3. **ADR-0035 (Common Template Inheritance)** restructured how starters share common files, moving the shared foundation to `cornerstone/data/starters/common/`.

These architectural changes left behind "ghost" directories and files in the repository root:
- `builder/` (Deprecated in ADR-0024)
- `{{cookiecutter.project_slug}}/` (The original root template, superseded by the `starters/` system)
- `hooks/` and `starters/` (Root-level directories that were moved or made obsolete)
- `tools/cornerstone.py` and `tools/run_swarm_eval.py` (Migrated to the `cornerstone` package)

While these artifacts were clearly marked as deprecated in documentation (e.g., `CORNERSTONE_CLI_MIGRATION_PLAN.md`), their continued presence caused confusion, bloat, and potential risk of modifications to dead code.

## Decision
We decided to definitively remove all deprecated legacy artifacts from the repository.

The following structures have been permanently deleted:
- `builder/`
- `{{cookiecutter.project_slug}}/`
- `hooks/`
- `starters/`
- `tools/cornerstone.py`
- `tools/run_swarm_eval.py`

Documentation referencing these tools (such as `docs/tools/index.md`) has been updated to point to their modern equivalents (e.g., the `cornerstone` CLI commands).

## Consequences
- **Cleaner Repository:** The repository root is now strictly dedicated to the `cornerstone` package source code, its configuration, and its documentation.
- **No Confusion:** Agents and human developers will no longer accidentally modify dead code in the root `{{cookiecutter.project_slug}}` thinking it will affect generated projects.
- **Finalized Migration:** This action officially closes out the migrations proposed in ADR-0024, ADR-0025, and ADR-0026.
