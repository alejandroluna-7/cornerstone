# ADR-0090 — ADR Gate: Repo-Boundary Guard

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-15 |
| **Deciders** | Cornerstone platform team |

## Context

`tools/adr_gate.py` intercepts all `Edit|Write` tool calls made by AI agents and
blocks edits to `.py`, `.sh`, `.yml`, and `.yaml` files unless a new ADR file is
present in `docs/adr/`. The check (`_has_pending_adr`) runs `git status --porcelain`
on the Cornerstone repo's ADR directory.

The gate is installed as a `PreToolUse[Edit|Write]` hook in the Cornerstone project's
`.claude/settings.json`. Because Claude Code loads hooks from the CWD at session start
and applies them globally to **all** tool calls in that session, the gate fires even
when the file being written belongs to a different repository (e.g.,
`/home/elcubonegro/lodge/docker-compose.yml`).

When working in a multi-repo session (Cornerstone CWD + Lodge directory), this causes
false positives: the gate blocks writes to Lodge's infrastructure files because it
cannot find a pending ADR in Cornerstone's `docs/adr/` — even though a correct ADR
exists in Lodge's own `docs/adr/`.

## Decision

Add a **repo-boundary guard** to `_needs_adr()` in `tools/adr_gate.py`:

1. Resolve the current git repository root via `git rev-parse --show-toplevel`.
2. Resolve the absolute path of the file being modified.
3. If the file is **outside** the current repo root, return `False` (allow without ADR).
   The gate has no jurisdiction over files in other repositories — each repo enforces
   its own ADR mandate through its own gate.

## Consequences

- False positives on cross-repo writes are eliminated.
- Each generated project (Lodge, any future service) enforces its own ADR mandate
  independently through the gate installed in its own `.claude/settings.json`.
- The gate remains strict for all files within the Cornerstone repository root.
- Existing behavior is unchanged for single-repo sessions.
- Bypass log entries created during cross-repo false positives are no longer needed.
