# ADR-0069: Pytest Unit-Test Gate at Pre-Push

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6 (agentic session)
**Date:** 2026-05-13
**Technical Story:** Pre-commit pipeline enforces style and architecture gates but runs no tests; broken commits reach the remote undetected until CI fails.

---

## Context and Problem Statement

The pre-commit pipeline (as extended by ADR-0068) enforces linting, complexity, hexagonal structure, public safety, and the ADR mandate. It does not run any tests. A developer can commit and push code that breaks existing tests, and the failure is only surfaced in CI — after the code is already shared.

There are 35 unit/BDD test files under `tests/` and a separate slow swarm suite under `tests/e2e_swarm/`. Running the full suite on every `git commit` would create excessive friction and push developers toward `--no-verify`.

---

## Decision Drivers

- Tests must gate pushes to any shared branch before code reaches the remote.
- The gate must not be so slow that it creates strong incentive to bypass it.
- E2E/swarm tests (expensive, integration-heavy) should stay in CI only.
- No new test infrastructure needed — pytest is already a dev dependency.

---

## Considered Options

1. **`pytest` at `pre-push` stage, ignoring `tests/e2e_swarm/`** (chosen)
2. `pytest` at `pre-commit` stage — runs on every commit, creates friction
3. No local test gate — rely solely on CI
4. `pytest -x --tb=line` (fail-fast, minimal output) at pre-push

---

## Decision Outcome

**Chosen option:** Option 1 — `pytest tests/ -q --tb=short --ignore=tests/e2e_swarm` added as a `pre-push` stage hook in `.pre-commit-config.yaml`.

### Positive Consequences

- Broken unit/BDD tests are caught locally before `git push`, reducing CI noise.
- Pre-commit speed is unaffected (hook only runs at push time).
- `--tb=short` gives enough traceback context to diagnose without flooding the terminal.
- E2E swarm tests remain CI-only, preserving local speed.

### Negative Consequences

- `git push --no-verify` bypasses the gate; this is the accepted escape hatch for emergencies.
- A slow test suite growth will eventually require either parallelisation or a subset marker (`-m "not slow"`).
- Developers on low-power machines may experience noticeable push latency as the suite grows.

---

## Implementation Notes

- **Hook entry:** `python -m pytest tests/ -q --tb=short --ignore=tests/e2e_swarm`
- **Stage:** `pre-push` (not `pre-commit`)
- **`pass_filenames: false`** — pytest discovers tests itself
- **`always_run: true`** — hook fires regardless of which files were staged
- **`language: python`** — uses the environment's Python interpreter (`.venv` active in CI)
