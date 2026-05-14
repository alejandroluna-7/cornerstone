# ADR-0048 — Fix Gemini BeforeTool Hook Storm

**Date:** 2026-04-14
**Status:** Proposed
**Deciders:** Architect review, Claude (TPM)

---

## Context

`.gemini/settings.json` defines a `BeforeTool` hook with matcher `"*"` (all tools)
that invokes the full **Bootstrap Agent** — a sub-agent invocation that reads
`AGENTS.md`, checks the venv, runs `git status`, and loads a context file.

```json
"BeforeTool": [
  {
    "matcher": "*",
    "hooks": [
      { "type": "command", "command": "if [ ! -d \".venv\" ]..." },
      { "type": "command", "command": "...upgrade --check..." },
      { "type": "agent",   "prompt": "You are the Bootstrap Agent..." }
    ]
  },
  ...
]
```

This fires on **every tool call** — every file read, every shell command, every
API call — for the entire session.

### Measured impact

A typical agent session uses 50–200 tool calls. With this hook:
- 50–200 sub-agent invocations per session (each reads AGENTS.md, runs git status)
- Each sub-agent invocation costs ~2–5 seconds of LLM latency
- Total overhead: **100–1000 seconds of pure bootstrap latency per session**
- Each invocation also burns token budget on re-reading context already loaded

In contrast, Claude's equivalent hook is in `SessionStart` — it fires **once**,
at the beginning of the session, which is the correct contract for bootstrap logic.

### Root cause

The Gemini hook system uses `BeforeTool` (fires before each tool) rather than
`SessionStart` (fires once at session start). The intent was clearly to bootstrap
the session, but `BeforeTool[*]` was used instead of `SessionStart`.

Additionally, two `command` hooks (venv check, upgrade check) duplicate the
same logic already present in the `SessionStart` hooks defined in the same file.

---

## Decision

1. **Move** the bootstrap agent invocation from `BeforeTool[*]` to `SessionStart`.
2. **Remove** the duplicate `command` hooks from `BeforeTool[*]` (venv + upgrade
   checks already run at `SessionStart`).
3. **Keep** the `BeforeTool[Edit|Write]` ADR gate hook — it is correctly scoped
   and should remain.

### Result

```
SessionStart[*]:  [command: venv]  [command: upgrade]  [agent: Bootstrap]  ← once
BeforeTool[Edit|Write]: [agent: ADR Gate]  ← only on file edits
```

No bootstrap logic fires more than once per session.

---

## Alternatives Considered

### 1. Keep BeforeTool[*] but add a "already bootstrapped" guard
Use a temp file (`.agents/.bootstrapped`) to skip subsequent invocations.
Rejected: adds filesystem coupling, race condition in parallel tool calls,
and the correct fix is simply using the right hook event.

### 2. Cache the bootstrap output in memory
Not possible across independent sub-agent invocations — each invocation
is stateless by design.

### 3. Reduce bootstrap to a lightweight command (no agent)
Would lose the context-routing intelligence (AGENTS.md reading, domain detection).
Rejected for SessionStart; acceptable for BeforeTool if ever needed.

---

## Consequences

**Positive:**
- Bootstrap cost drops from O(n tool calls) to O(1) per session
- Token budget saved: ~5,000–50,000 tokens per session (AGENTS.md + git status × n)
- Session latency drops by 100–1000 seconds for typical workloads
- Gemini and Claude hook behavior become consistent

**Negative:**
- If a session was relying on BeforeTool[*] to re-read context after a context reset
  (long session), that signal is lost. Mitigation: the AGENTS.md mandate already
  instructs agents to re-read context when drifting — this is a prompt-level contract,
  not a hook-level one.

**Neutral:**
- ADR gate behavior is unchanged (still fires on Edit|Write)
- SessionStart bootstrap is unchanged
