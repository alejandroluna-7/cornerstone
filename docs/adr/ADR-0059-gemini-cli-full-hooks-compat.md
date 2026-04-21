# ADR-0059 — Gemini CLI Full Hooks Compatibility

**Date:** 2026-04-20
**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude (implementation)
**Supersedes:** ADR-0048 (partially — completes the work left in Proposed state)

---

## Context

ADR-0048 identified the Gemini "hook storm" (BeforeTool[*] firing on every tool call)
and proposed a fix, but the implementation left several additional incompatibilities
that made Gemini CLI completely non-functional in this repository:

### Incompatibility 1 — Wrong BeforeTool matchers

Claude Code tool names (`Bash`, `Edit`, `Write`) differ from Gemini CLI tool names
(`run_shell_command`, `write_file`, `replace`). The `.gemini/settings.json` matchers
used Claude's names, so Gemini hooks **never fired**.

### Incompatibility 2 — `type: "agent"` not supported in Gemini

The ADR gate and bootstrap hooks used `"type": "agent"` — a hook type supported only
by Claude Code. Gemini CLI silently ignores these entries. The ADR gate was therefore
never invoked by Gemini, and SessionStart bootstrap silently failed.

### Incompatibility 3 — Claude-only hook output format

Gate scripts (`adr_gate.py`, `gitops_gate.py`) emitted only Claude Code's output format:
```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}
```
Gemini CLI expects a top-level `decision` field:
```json
{"decision": "allow"}
```
Without `decision`, Gemini defaults to **allow**, which meant the ADR gate's deny
responses were silently ignored.

### Incompatibility 4 — WARN text causing model self-blocking

The gitops-gate advisory warnings did not include "(ADVISORY — NOT A BLOCK)" in their
text. Gemini would read the `⚠️ GITOPS GATE` warning and interpret it as a hard block,
halting all tool execution and reporting to the user that all tools were blocked.

### Incompatibility 5 — `toolSandboxing: true` in global settings

The global `~/.gemini/settings.json` enables tool sandboxing, which isolates tool
execution and loses access to the project `.venv`. No project-level override existed.

---

## Decision

### 1. Correct BeforeTool matchers to use Gemini tool names

```json
"BeforeTool": [
  {"matcher": "run_shell_command", "hooks": [{"name": "gitops-gate", ...}]},
  {"matcher": "write_file|replace",  "hooks": [{"name": "adr-gate", ...}]}
]
```

### 2. Replace all `type: "agent"` hooks with `type: "command"` equivalents

Introduce `tools/session_start.py` — a deterministic Python script that reads
`AGENTS.md` and the domain context file, outputting them as `additionalContext`
in a format both Gemini CLI and Claude Code understand.

### 3. Dual-format output from all gate scripts

All `_allow()`, `_deny()`, and `_warn()` functions emit both formats:

```python
def _allow() -> dict:
    return {
        "decision": "allow",                      # Gemini CLI
        "hookSpecificOutput": {                   # Claude Code
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        },
    }
```

### 4. Annotate WARN messages as advisory in their text body

GITOPS GATE warning text includes "(ADVISORY — NOT A BLOCK)" in the header and
`systemMessage` field. A dedicated section in `GEMINI.md` explains the hook
behavior contract so agents can correctly interpret `decision: "allow"`.

### 5. Override `toolSandboxing` at project level

```json
{
  "security": {
    "toolSandboxing": false
  }
}
```

This ensures `.venv/bin/python` is accessible inside all hook commands.

---

## Alternatives Considered

### A. Maintain separate gate scripts per CLI

Rejected: doubles maintenance surface. Dual-format output is cheap (a single dict
with two key groups) and the scripts remain readable.

### B. Wrap gate scripts with CLI-detection shims

A wrapper script that detects `$GEMINI_CLI` / `$CLAUDE_CLI` env vars and reformats
output. Rejected: adds indirection with no benefit — Gemini and Claude both tolerate
extra fields, so dual output is strictly better.

### C. Rely on Gemini's `additionalContext` to replace deny decisions

Gemini CLI does not support true "deny" from `additionalContext` — only from
top-level `decision: "deny"`. The dual-format approach is the only way to honor
both CLIs' contracts.

---

## Files Changed

| File | Change |
|------|--------|
| `.gemini/settings.json` | Rewrite: correct matchers, remove `type: "agent"`, add `toolSandboxing: false`, add `bootstrap-context` hook |
| `tools/session_start.py` | New: deterministic SessionStart hook replacing `type: "agent"` bootstrap |
| `tools/adr_gate.py` | `_allow()` and `_deny()` now emit dual-format output |
| `tools/gitops_gate.py` | `_allow()` and `_warn()` now emit dual-format output; WARN text annotated as advisory |
| `GEMINI.md` | Added "Hook Behavior — READ THIS TO AVOID SELF-BLOCKING" section |

---

## Consequences

**Positive:**
- Gemini CLI is now fully functional with all hooks firing correctly
- Gate scripts work identically under both Claude Code and Gemini CLI
- Model self-blocking on advisory WARN messages is prevented by explicit text annotation
- `type: "agent"` hooks are eliminated — both CLIs use only `type: "command"`

**Negative:**
- Starter templates still contain the old (Claude-only) gate output format.
  These should be updated to prevent the same incompatibility in generated projects.
  Tracked as a follow-up task.

**Neutral:**
- ADR-0048 remains as historical context; this ADR completes its intent.
- No behavior change for Claude Code sessions — dual-format output is additive.
