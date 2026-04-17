# ADR-0057: Read `__version__` Dynamically from `pyproject.toml`

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz
**Date:** 2026-04-16

## Context

`tools/bump_version.py` (the semver commit-msg hook) updates `pyproject.toml` on every bumped commit but never updates `cornerstone/__init__.py`. As a result `__version__` is frozen at the value it had when the venv was last created (0.32.0), while `pyproject.toml` has the correct current version (0.42.x). `cornerstone upgrade` compares `__version__` against the remote version and incorrectly reports upgrades as available.

## Decision

Remove the hardcoded string in `cornerstone/__init__.py` and read the version at import time from `pyproject.toml` (primary, works for editable installs) with a fallback to `importlib.metadata` (works for installed packages).

## Rationale

- Single source of truth: `pyproject.toml` is already the canonical version file; `__init__.py` should not duplicate it.
- No changes needed to `bump_version.py` — the hook already updates pyproject.toml correctly.
- `tomllib` is stdlib in Python 3.11+, which is already the minimum requirement.
