# ADR-0103 — Add Bandit SAST Gate to Pre-commit Baseline

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2026-05-21 |
| **Deciders** | Engineering Platform |

## Context

The Cornerstone pre-commit baseline (`.pre-commit-config.yaml` in the root repo and in every starter template) runs ruff, ruff-format, flake8-CCR, mypy, import-linter, and SonarQube (manual stage). There is no automated SAST tool running on every commit. Bandit (PyCQA) is the Python-ecosystem standard for static application security testing — it detects hardcoded secrets, unsafe subprocess calls, SQL injection patterns, binding to 0.0.0.0, and ~40 other CWE-mapped checks.

The LODGE deploy-pipeline work surfaced the gap: a B107 finding (empty-string password default acting as constructor injection point) went undetected until bandit was run manually. This pattern recurs in every FastAPI/SQLAlchemy adapter that receives credentials at runtime.

## Decision

Add `bandit` (rev `1.9.4`, `bandit[toml]`) as a pre-commit hook to:
- The Cornerstone root `.pre-commit-config.yaml` (framework code, excludes starters/ and keystone/ subtrees)
- All six starter templates (`base`, `api`, `mcp`, `cli`, `pipeline`, `rtk`)

Projects with a `pyproject.toml` (currently: `api` starter and LODGE) use `-c pyproject.toml` so teams can configure `skips` per-project without touching the hook definition. Projects without `pyproject.toml` run bandit with defaults and rely on inline `# nosec BXXX` annotations for legitimate suppressions.

False positives are suppressed with inline `# nosec BXXX — <reason>` rather than global skips, so suppressions are auditable at the call site.

## Consequences

- Every commit touching Python files runs a SAST scan (low latency: bandit is fast on changed-files-only mode).
- Teams adopting a Cornerstone starter get SAST out of the box with no extra setup.
- B107, B110, B310 and similar low-severity findings that appear in adapter/integration code must be annotated inline — this creates a lightweight audit trail.
- `bandit[toml]` must be available in the pre-commit isolated environment (handled by `additional_dependencies`).
