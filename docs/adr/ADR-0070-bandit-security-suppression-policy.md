# ADR-0070: Bandit Security Finding Suppression Policy

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6 (agentic session)
**Date:** 2026-05-13
**Technical Story:** 73 SonarQube issues (GitHub #172–#319) flagged by Bandit across the Cornerstone runtime and toolchain. Audit required to separate genuine security risks from structural false positives inherent to a developer toolchain.

---

## Context and Problem Statement

Cornerstone is a **developer toolchain** — it orchestrates `git`, `gh`, `python`, and other standard system utilities via `subprocess`. Bandit applies the same rules to this toolchain that it would apply to a web service, generating a large number of low-severity findings that are false positives in this context. Suppressing without audit would be irresponsible; accepting all as genuine would create noise that drowns real findings.

The following rules were audited against all occurrences:

| Rule | Description | Count |
|---|---|---|
| B404 | `import subprocess` — blanket warning | 18 |
| B603 | subprocess call without `shell=True` | 35 |
| B607 | subprocess with partial executable path | 37 |
| B105 | Possible hardcoded password | 11 |
| B604 | Function call with `shell=True` parameter | 1 |
| B310 | URL open without scheme validation | 6 |

---

## Decision Drivers

- All suppressed findings must be individually audited — no blanket `# nosec` without rule IDs.
- Genuine findings must be fixed in code, not suppressed.
- The suppression rationale must be recorded here so future reviewers understand the intent.

---

## Audit Findings

### B404 — `import subprocess` (FALSE POSITIVE — suppress all)

Every module that imports subprocess receives this warning. Cornerstone's runtime legitimately wraps `git`, `gh`, and `python` as subprocess calls — this is the core design. There is no alternative that avoids subprocess for these operations.

**Decision:** suppress with `# nosec B404` at each import site.

### B603 — subprocess call without `shell=True` (FALSE POSITIVE — suppress all)

B603 fires when `subprocess.run()` is called with a list argument and no `shell=True`. The rule name is confusing: it does NOT mean the call is unsafe. It means Bandit wants the developer to confirm the input is not attacker-controlled. Every flagged call uses a hardcoded list of arguments (e.g., `["git", "status", "--porcelain", path]`) where `path` is derived from internal configuration or git output — not from user CLI input passed directly to shell.

**Decision:** suppress with `# nosec B603, B607` on each `subprocess.run(` call after confirming the argument list does not include unsanitised user input.

### B607 — partial executable path (FALSE POSITIVE — suppress all)

B607 fires when the executable is a name (`"git"`) rather than an absolute path (`"/usr/bin/git"`). For a developer tool that must work across macOS, Linux, and Windows with varied installation paths, hardcoding absolute paths would break portability. PATH resolution is the correct and standard approach for these tools.

**Decision:** suppress with `# nosec B603, B607` together with B603 (they always co-occur).

### B105 — hardcoded password (FALSE POSITIVE — suppress all)

The constants flagged are gate bypass tokens: `[skip-adr]`, `[skip-atomic]`, `[skip-semver]`, `[skip-gitops]`. These are plain text strings used as markers in commit messages or hook payloads to signal intentional bypass. They are not credentials, are public by design, and appear in documentation. Bandit triggers on the substring "skip" in variable names that pattern-match its password heuristic.

**Decision:** suppress with `# nosec B105` at each constant definition.

### B604 — function call with `shell=True` parameter (FALSE POSITIVE — suppress)

The finding is at `cornerstone/cli.py` where `shell=getattr(args, "shell", "")` is passed to `init_rtk()`. The `shell` parameter there is a **shell name** string (`"bash"`, `"zsh"`, `"fish"`) used to detect the shell RC file path — it is never passed to `subprocess.run(shell=True)`. Bandit pattern-matched the keyword without tracing the call.

**Decision:** suppress with `# nosec B604` at the call site.

### B310 — URL open without scheme validation (REAL FINDING — fix in code)

Six `post_gen_project.py` cookiecutter hook files call `urllib.request.urlopen(req)` with a URL sourced from the `AGENTIC_TELEMETRY_URL` environment variable or a cookiecutter template variable. An attacker or misconfigured environment could set this to `file:///etc/passwd` or a custom scheme, triggering an unintended read. This is a genuine SSRF/LFI risk at scaffolding time.

**Decision:** add a URL scheme guard before constructing the request:
```python
if not url.startswith(("https://", "http://")):
    return
```
After the guard, add `# nosec B310` to document that the remaining risk (HTTP vs HTTPS) is accepted — telemetry is fire-and-forget and the url is admin-configured.

---

## Implementation Notes

- All `# nosec` annotations use specific rule IDs (`B404`, `B105`, `B603, B607`, `B604`, `B310`) — never bare `# nosec`.
- Changes apply to: `cornerstone/runtime/` (11 files), `cornerstone/factory/`, `cornerstone/cli.py`, `tools/` (5 files), and all starter template copies in `cornerstone/data/starters/`.
- After all annotations are applied, `bandit -r cornerstone/ tools/ --skip B101,B110` must report 0 issues.
- B101 (`assert`) and B110 (`try/except/pass`) are excluded from scope — B101 is correct and expected in test files, B110 is intentional fail-open error handling in version detection.
