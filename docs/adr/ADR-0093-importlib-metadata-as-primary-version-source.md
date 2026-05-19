# ADR-0093 — `importlib.metadata` as Primary Version Source

**Status:** Accepted
**Date:** 2026-05-18
**Author:** Juan Jose Alban Ortiz
**Issue:** [#355](https://github.com/deagentic/cornerstone/issues/355)

---

## Context

`cornerstone/__init__.py:_read_version()` previously tried `pyproject.toml` via `tomllib` first, then fell back to `importlib.metadata`. This order is incorrect for two reasons:

1. **Distributions**: `pyproject.toml` is not bundled in a wheel, so the first branch always silently fails in installed packages, incurring unnecessary I/O overhead before the correct path is reached.
2. **Editable installs with manual edits**: If a developer edits `pyproject.toml` without reinstalling, the old order returns the edited (not-yet-installed) version rather than what pip actually registered — the opposite of what callers expect.

`importlib.metadata` reads from the dist-info directory that pip writes at install time. It is authoritative for both real wheels and editable installs (`pip install -e .`). The `pyproject.toml` path is only necessary for bare-clone usage (no install at all).

---

## Decision

Swap the lookup order in `_read_version()`:

1. `importlib.metadata.version("cornerstone-agentic-ci")` — primary (installed package)
2. `pyproject.toml` via `tomllib` — fallback (bare clone without installation)
3. `"0.0.0"` sentinel — both lookups failed

No public API changes. `cornerstone.__version__` remains the single access point.

---

## Consequences

**Positive:**
- Correct version reported in all install scenarios (wheel, editable, bare clone).
- No unnecessary filesystem traversal when the package is properly installed.
- Aligns with Python packaging conventions (`importlib.metadata` is the canonical runtime source since Python 3.8).

**Negative / Risks:**
- Bare-clone users who have never run `pip install` will fall through to `pyproject.toml`. This is acceptable and expected — they should install first.

---

## References

- PEP 566 / PEP 658 — `importlib.metadata` as the standard packaging introspection API
- ADR-0026: Cornerstone CLI implementation plan (pip-first distribution model)
