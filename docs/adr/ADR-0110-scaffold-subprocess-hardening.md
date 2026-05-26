# ADR-0110 — Scaffold Subprocess Hardening

**Status:** Accepted
**Date:** 2026-05-21
**Supersedes:** ADR-0081 (SonarQube Quality Remediation — open items in scaffold.py)
**Related:** ADR-0081, ADR-0026 (Factory pattern)

---

## Context

`cornerstone/domain/scaffold.py` contains several `subprocess.run` calls introduced
during the GitOps/LODGE integration (scaffold project → git init → gh repo create).

SonarQube flagged three categories of violation:

| Rule | Severity | Finding |
|------|----------|---------|
| S5658 | **MAJOR** | `subprocess.run` calls without explicit `check=` argument |
| S4036 | MINOR | Partial executable paths (`"git"`, `"gh"`) — PATH-hijack risk |
| S2076 | MINOR | Subprocess args built from `project_slug` (untrusted input path) |

These are real violations, not noise. The MAJOR one (S5658) is likely the condition that
trips the SonarQube Quality Gate's Reliability rating.

Additionally `sonar.projectVersion=0.8.3` in `sonar-project.properties` has been stale
since the project's early days; the actual version is 0.73.0. A stale version corrupts
SonarQube's new-code period detection, making it unable to correctly identify which issues
are "new" vs "existing".

## Decision

### 1. Explicit `check=` on every `subprocess.run` call

Every call that tests `.returncode` after the fact gets `check=False`. Every call that
should abort on failure already has `check=True` and is left unchanged.

### 2. Resolve executables via `shutil.which()` at call-site

```python
_git = shutil.which("git") or "git"
_gh  = shutil.which("gh")  or "gh"
```

`shutil.which` resolves against `PATH` at the Python level, returning an absolute path.
This eliminates the S4036 partial-path warning without hardcoding OS-specific paths.

### 3. Validate `project_slug` before subprocess use

`project_slug` is derived from the `.cornerstone` JSON written by cookiecutter. While
it is controlled input, SonarQube (and secure coding practice) requires explicit
validation before it enters shell arguments. A strict allowlist regex is applied:

```python
if not re.match(r"^[a-zA-Z0-9_.-]+$", project_slug):
    raise ValueError(f"Invalid project slug {project_slug!r}")
```

### 4. Bump `sonar.projectVersion` to current release

`sonar-project.properties` is updated from `0.8.3` → `0.73.0` so SonarQube can
correctly detect the new-code period going forward. Future version bumps are handled
by `tools/enforce_semver.py` via the CI pipeline.

## Consequences

- MAJOR SonarQube finding (S5658) resolved → Reliability rating recovers.
- MINOR S4036 and S2076 findings resolved → Security/Maintainability rating improves.
- SonarQube's new-code period calculation is corrected, preventing false-positive inflation.
- `subprocess.run` behavior is unchanged — `check=False` makes the existing pattern
  explicit rather than implicit.
