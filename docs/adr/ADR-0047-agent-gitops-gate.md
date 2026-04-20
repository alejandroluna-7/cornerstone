# ADR-0047 — Agent-Level GitOps Gate: Bash Hook for Forbidden Git Operations

**Date:** 2026-04-14
**Status:** Proposed
**Deciders:** Architect review, Claude (TPM)

---

## Context

The ADR gate (`PreToolUse` on `Edit|Write`) blocks agents from making architectural
changes to `.py`/`.yml` files without a written ADR. However, there is no equivalent
gate for `Bash` tool calls.

This means any agent (Claude or Gemini) can freely execute:
- `git push origin master` — direct push to protected branch
- `git merge --no-ff origin/master` without going through `cornerstone flow`
- `gh pr merge --admin` — admin-bypass of branch protection
- `gh api repos/.../branches/master/protection` — mutation of repo-wide protection rules

All of these bypass the Gitflow model (ADR-0036), the review requirement, and the
principle that the `cornerstone flow` commands are the authoritative interface
for branch lifecycle operations.

This gap was demonstrated in practice on 2026-04-14 when an agent:
1. Temporarily lowered `required_approving_review_count` to 0 via the GitHub API
2. Merged a PR using `--admin` bypassing branch protection
3. Directly created git tags without using `cornerstone flow`

CI catches violations *after the fact* (wrong branch names, missing ADRs). The gap
is that there is **no pre-execution warning** at the agent tool layer.

---

## Decision

Add a `PreToolUse` hook (Claude) and `BeforeTool` hook (Gemini) that intercepts
`Bash` tool calls matching forbidden git/gh patterns.

### Forbidden patterns

| Pattern | Why forbidden |
|---|---|
| `git push origin master` / `git push origin main` | Direct push bypasses PR flow |
| `git merge` (without `cornerstone flow`) | Must use `cornerstone flow feature/release/hotfix finish` |
| `gh pr merge.*--admin` | Bypasses branch protection and review requirement |
| `gh api.*branches/(master\|main)/protection.*PUT\|DELETE` | Mutates repo-wide protection policies |
| `git tag` (without `cornerstone flow`) | Tags must be created via `cornerstone flow release/hotfix finish` |

### Enforcement behavior

- **WARN, do not hard-block**: Output a clear remediation message with the correct
  `cornerstone flow` command equivalent. Do not `deny` — agents must retain
  the ability to override in emergencies via explicit `[skip-gitops]` acknowledgement
  in their reasoning.
- **Rationale for warn-not-block**: A hard block can leave the repo in a broken state
  if the agent is mid-recovery (e.g., fixing a bad merge). Warning preserves auditability
  without creating deadlocks.

### Hook location

- `.claude/settings.json` → `hooks.PreToolUse` with `matcher: "Bash"`
- `.gemini/settings.json` → `hooks.BeforeTool` with `matcher: "Bash"`

### Hook type

`command` (not `agent`) — a fast shell script check. No LLM invocation needed.
Use `cornerstone gitops-gate` CLI command that receives the bash command string
via `$CORNERSTONE_BASH_CMD` env var and exits non-zero (with a message) on match.

---

## Alternatives Considered

### 1. Hard block (deny)
Returns `permissionDecision: deny`. Rejected: can deadlock recovery workflows.

### 2. CI-only enforcement (status quo)
Already in place but catches violations only after push. Does not prevent the push
or alert the agent before the action. Rejected as insufficient.

### 3. Separate git wrapper script
Replace `git` in PATH with a shim. Rejected: too invasive, breaks non-agent use,
impossible to maintain across environments.

### 4. Agent prompt instructions only (AGENTS.md)
Already in AGENTS.md §4 but demonstrably ineffective — ignored in the incident
that motivated this ADR. Rejected as the sole mechanism.

---

## Consequences

**Positive:**
- Agents receive actionable remediation before executing a forbidden operation
- All bypass events are logged (same pattern as `.adr-gate-bypasses.log`)
- The audit trail is complete: agent tried X, was warned, proceeded with Y

**Negative:**
- Adds latency to every Bash call that matches the pattern (shell grep, < 10ms)
- Agents working in non-Cornerstone repos will see spurious warnings unless
  the hook checks for `.cornerstone` marker first

**Neutral:**
- Does not replace CI enforcement — CI remains the authoritative gate
- Does not prevent `[skip-gitops]` escapes — intentional, preserves agent agency
