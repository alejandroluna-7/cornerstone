# ADR-0109 — GitOps Gate Hardening: GITOPS-001 Hard Block + CI Token Fix

**Status:** Accepted
**Date:** 2026-05-21
**Supersedes:** ADR-0047 §GITOPS-001 (advisory warn → hard deny)
**Related:** ADR-0047 (GitOps Gate), ADR-0104 (Branch Protection)

---

## Context

ADR-0047 established `tools/gitops_gate.py` as a `PreToolUse[Bash]` hook that intercepts
forbidden git operations. GITOPS-001 (direct push to `main`/`master`) was implemented as
an advisory warning (`_warn()` → `"permissionDecision": "allow"`) to avoid disrupting
workflows while the gate was new.

As of this ADR, two problems require resolution:

1. **GITOPS-001 is advisory-only.** A warning that never blocks is not a control — it is
   a log entry. Agents that read the warning can ignore it. The intent of ADR-0047 was
   to enforce Gitflow; an advisory-only rule cannot enforce anything.

2. **GitHub branch protection is unavailable.** ADR-0104 documented that the GitHub API
   returns HTTP 403 for branch protection mutations on the current plan. The local gate
   is the only enforcement layer available; it must be hard.

Additionally, three pre-existing CI test failures (`test_cli_runtime_version_from_project`,
`test_scaffold_project_tool_generates_project`, `test_scaffold_project_generates_base_starter`)
were caused by `cornerstone/domain/scaffold.py` calling `gh auth status` before any
scaffold operation. In GitHub Actions, `GITHUB_TOKEN` is available in the environment but
`gh auth status` returns non-zero unless `GH_TOKEN` is explicitly passed to the step.

## Decision

### GITOPS-001: hard deny

`GITOPS-001` is changed from advisory (`_warn()`) to a hard deny (`_deny()`).

A new `_deny()` helper returns:

```python
{
    "decision": "deny",           # Gemini CLI
    "reason": ...,                # Gemini CLI display
    "hookSpecificOutput": {       # Claude Code
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": ...,
    },
}
```

The `_GITOPS_RULES` dict gains a `"blocking": True` field on GITOPS-001.
`_handle_match()` branches on `rule.get("blocking")` to call `_deny()` instead of `_warn()`.

The `[skip-gitops]` bypass token continues to work for GITOPS-001 (returns `_allow()`).
Bypasses are logged as `BYPASS` events.

Denied commands are logged as `DENY` events (not `WARN`).

All other rules (GITOPS-002 through GITOPS-005) remain advisory to avoid blocking
legitimate multi-step flows that call `git merge` or `git tag` internally.

### CI: pass GH_TOKEN to test steps

The `Run tests with coverage` steps in `.github/workflows/build.yml` and
`.github/workflows/ci.yml` receive `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`.
This lets `gh` CLI authenticate implicitly against the repo without requiring
`gh auth login`.

## Consequences

- Direct agent pushes to `main`/`master` are now blocked at the tool call level.
- `[skip-gitops]` remains the escape hatch for legitimate automation (e.g.,
  `cornerstone flow release finish` calls `git push` through a controlled path).
- CI tests that call `scaffold_project` pass in GitHub Actions without manual auth.
- Log entries for GITOPS-001 violations change from `WARN` to `DENY`.
- Existing tests asserting `_decision == "allow"` for GITOPS-001 are updated to
  assert `"deny"`.
