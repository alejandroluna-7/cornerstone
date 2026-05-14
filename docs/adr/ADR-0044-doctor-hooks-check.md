# ADR-0044 — Doctor: Add Claude Hooks Validation Check

**Status:** Accepted
**Date:** 2026-04-09

## Context

`cornerstone doctor` is the self-healing diagnostic tool for Cornerstone-managed projects. It validates Python version, Node.js, GitHub auth, the `.cornerstone` marker, dev dependencies, `.env` keys, and skills sync.

However, Claude Code hooks (`.claude/settings.json`) — specifically the SessionStart bootstrap agent hook that enforces AGENTS.md initialization — were not checked at all. This is a critical gap because hooks are the primary enforcement mechanism Cornerstone provides, and their absence silently breaks all agent protocol guarantees.

Additionally, some starters shipped with `type: "bash"` hook entries, which is an invalid Claude Code hook type (correct value is `"command"`), causing those hooks to silently no-op.

## Decision

Add `_check_hooks(project_root, fix)` to `cornerstone/runtime/doctor.py` that:

1. Verifies `.claude/settings.json` exists.
2. Verifies `SessionStart` contains at least one hook with `type: "agent"` (the bootstrap agent).
3. Detects any hook entries with the invalid `type: "bash"` value.
4. Reports all issues via the existing logger pattern.
5. With `--fix`: creates or patches `.claude/settings.json` — injects the bootstrap agent hook and replaces any `"bash"` types with `"command"` — without destroying existing hooks.

## Consequences

- `cornerstone doctor` now validates the most critical Cornerstone capability.
- `cornerstone doctor --fix` can self-heal missing or broken hook configuration on existing projects.
- Consistent with the existing check/fix pattern used by all other doctor checks.
- New check is added to `run_doctor()` results list, so it contributes to the exit code.
