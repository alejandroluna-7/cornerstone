# ADR-0095: Use PATH-resolved `cornerstone` in CI Workflow Steps

**Status:** accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6
**Date:** 2026-05-18
**Technical Story:** Pre-existing CI failure — Mermaid validation step used `.venv/bin/cornerstone` which does not exist in the GitHub Actions runner (pip installs to system Python, not a venv).

---

## Context and Problem Statement

The CI `Test & Lint` workflow used `.venv/bin/cornerstone check-mermaid` to validate Mermaid diagrams. GitHub Actions runners install `cornerstone` with `pip install -e ".[dev]"` into the system Python PATH, not into a local `.venv` directory. The hard-coded path caused exit 127 (command not found) on every CI run.

---

## Decision Drivers

- CI must work on GitHub-hosted runners where no `.venv` directory exists.
- The `cornerstone` binary must always be addressable via PATH.

---

## Considered Options

- Use `.venv/bin/cornerstone` (hard-coded path — current broken state)
- Use `cornerstone` (PATH-resolved — works on both local venv and CI)
- Add a venv creation step before the Mermaid step

---

## Decision Outcome

**Chosen option:** `cornerstone` (PATH-resolved), because GitHub Actions runners install packages into the system Python, not a local `.venv`. Using the bare command works on both CI (system install) and local runs (venv activated). Adding a redundant venv step would slow CI and is unnecessary.

### Positive Consequences

- Mermaid validation step no longer fails with exit 127 in CI.

### Negative Consequences

- None; local runs with an activated venv still resolve `cornerstone` correctly.

---

## Links

- [ADR-0084](ADR-0084-mermaid-check-standard.md) — Mermaid Syntax Check as Cornerstone Standard Gate
