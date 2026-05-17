# ADR-0068: ADR Gate — Hotfix Branch Exemption and Pre-Commit Enforcement Layer

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6 (agentic session)
**Date:** 2026-05-13
**Technical Story:** ADR gate (Claude Code `PreToolUse` hook) blocks emergency commits on `hotfix/*` branches; gate also has no coverage when developers commit directly without the AI agent.

---

## Context and Problem Statement

The ADR mandate implemented in `tools/adr_gate.py` fires as a Claude Code / Gemini `PreToolUse[Edit|Write]` hook. Two gaps have emerged:

1. **Hotfix branches need to move fast.** Emergency fixes on `hotfix/*` should not be gated behind the full ADR authoring workflow. The purpose of hotfix branches (Gitflow) is to deliver time-critical patches to production; requiring an ADR adds overhead that defeats the intent of the pattern.

2. **The gate has no coverage outside the AI agent.** Developers using `git commit` directly, or IDE integrations that bypass Claude Code, can commit code changes without triggering the `PreToolUse` hook. The mandate is currently advisory-only for non-agentic workflows.

---

## Decision Drivers

- Hotfix urgency must not be blocked by process overhead.
- The ADR mandate must be respected on all long-lived branches: `feature/*`, `staging`, `master`/`main` (production).
- Enforcement should be consistent regardless of whether the commit is made via an AI agent or directly from the CLI.
- No new external dependencies; the gate must remain a single Python file.

---

## Considered Options

1. **Hotfix exemption in hook + pre-commit gate enforcing on non-hotfix branches** (chosen)
2. Hotfix exemption only (no pre-commit gate) — closes gap 1, leaves gap 2 open
3. Remove the ADR gate entirely for all branches — defeats the mandate
4. Require ADRs on hotfix branches but with a shorter template — adds process with less overhead

---

## Decision Outcome

**Chosen option:** Option 1 — add `_on_exempt_branch()` to `tools/adr_gate.py` and a `--pre-commit` mode invoked from `.pre-commit-config.yaml`.

### Positive Consequences

- `hotfix/*` commits are never blocked by the ADR gate regardless of tool (agent or direct `git commit`).
- All commits on `feature/*`, `staging`, and `master` that touch `.py`, `.sh`, `.yml`, `.yaml` files must have a staged ADR; pre-commit blocks the commit if not.
- Single source of truth: `_needs_adr()`, `_has_pending_adr()`, and `_on_exempt_branch()` are shared between the hook mode and the pre-commit mode.
- No new dependencies: the pre-commit hook is `language: python`, same interpreter as the rest of the toolchain.

### Negative Consequences

- Pre-commit hooks can be bypassed with `git commit --no-verify`; this is intentional (emergency escape hatch) and should be audited via CI.
- `hotfix/*` commits are entirely unguarded — architectural drift on hotfix branches is possible and must be reconciled during the subsequent merge-back to `master`.

---

## Implementation Notes

- **`tools/adr_gate.py`:** Add `_EXEMPT_BRANCH_PREFIXES = ("hotfix/",)`, `_current_branch()`, `_on_exempt_branch()`, `_precommit_check()`. Update `run()` to call `_on_exempt_branch()` after bypass check. Update `main()` to dispatch `--pre-commit` to `_precommit_check()`.
- **`.pre-commit-config.yaml`:** Add local hook `adr-gate` with `entry: python tools/adr_gate.py --pre-commit`, `pass_filenames: false`, `always_run: true`.
- **Branch detection:** `git symbolic-ref --short HEAD` — fails open (returns `""`) so a detached HEAD does not block work.
- **Staged files:** `git diff --cached --name-only --diff-filter=ACM` — only Added, Copied, Modified files; deletions do not require an ADR.
