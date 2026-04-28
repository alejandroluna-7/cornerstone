# ADR-0060 — Hook Output Caller Detection (Fix Claude Code Validation Error)

**Date:** 2026-04-20
**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz
**Supersedes:** —
**Related:** ADR-0059 (Gemini CLI Full Hooks Compatibility)

---

## Context

ADR-0059 introduced dual-format output from `tools/adr_gate.py` and
`tools/gitops_gate.py` so both Claude Code and Gemini CLI could use the same
gate scripts. The dual output merges both CLIs' required fields into a single
JSON object:

```json
{
  "decision": "allow",
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow"
  }
}
```

**This breaks Claude Code.** Claude Code's `PreToolUse` hook output validator uses
a strict JSON schema. The root object is only allowed to contain `hookSpecificOutput`.
The `decision` and `reason` fields — which are Gemini-specific — are unknown keys
at the root level, causing:

```
Hook JSON output validation failed — (root): Invalid input
```

This error fires on every `Edit` or `Write` tool call, even for the allow path,
making the ADR gate non-functional in Claude Code sessions.

---

## Decision

Gate scripts detect the calling runtime at the output stage using the `$ARGUMENTS`
environment variable:

- **Gemini CLI** sets `$ARGUMENTS` before invoking the hook command.
- **Claude Code** does not set `$ARGUMENTS`; it passes the payload via stdin.

In `main()`, after `run()` returns the full dual-format dict, filter the output
to only the fields each CLI accepts:

```python
def main() -> int:
    arguments_env = os.environ.get("ARGUMENTS", "")
    gemini_mode = bool(arguments_env)
    raw = arguments_env or _read_stdin()
    result = run(raw)
    if gemini_mode:
        output = {k: v for k, v in result.items()
                  if k in ("decision", "reason", "systemMessage")}
    else:
        output = {k: v for k, v in result.items() if k == "hookSpecificOutput"}
    print(json.dumps(output))
    return 0
```

The internal `run()` function and `_allow()` / `_deny()` / `_warn()` builders are
unchanged — they still return the full dual-format dict. Only `main()` changes.

This applies to both `tools/adr_gate.py` and `tools/gitops_gate.py`.

---

## Alternatives Considered

### A. Remove Gemini-specific fields from the dual-format output

Strip `decision`/`reason` entirely so only `hookSpecificOutput` is emitted.
Rejected: Gemini requires top-level `decision` to honour deny decisions.
Without it, Gemini defaults to allow — silently swallowing all blocks.

### B. Two separate gate scripts (adr_gate_claude.py / adr_gate_gemini.py)

Rejected: doubles maintenance surface. The caller-detection approach keeps
a single script with a two-line filter at the output boundary.

### C. Wrap in a shell shim that reformats output

Rejected: unnecessary indirection. Environment variable detection is simpler.

---

## Consequences

**Positive:**
- Claude Code `PreToolUse:Write` hook validation error resolved.
- Gemini deny decisions continue to work correctly (`decision: "deny"` emitted).
- No changes to gate logic — only the output filter in `main()`.

**Negative:**
- None. The change is a two-line addition per script.

**Neutral:**
- The internal dual-format dict in `run()` is retained as a clean contract
  between logic and presentation layers.
