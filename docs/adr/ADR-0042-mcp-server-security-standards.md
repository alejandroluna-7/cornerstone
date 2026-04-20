# ADR-0042: MCP Server Security Standards

- **Status:** Accepted
- **Date:** 2026-04-06
- **Context:** Red-team research into MCP server attack surfaces (tool poisoning,
  indirect prompt injection, rug-pull, BOLA/BFLA, PII leakage, parameter injection)

---

## Context

MCP servers expose business logic as `@mcp.tool()` endpoints consumed by LLM agents.
This creates a fundamentally different attack surface from REST APIs:

1. **Tool descriptions are read by the LLM**, not just by humans — they are a prompt-injection vector.
2. **Tool return values flow into LLM context** — malicious content in external data sources
   can be returned by a tool and executed as instructions by the consuming agent.
3. **Tool definitions can change** between approval and execution ("rug-pull"), causing the
   LLM to perform actions it did not explicitly authorize.
4. **Authorization is orthogonal to the MCP transport** — the protocol has no built-in
   per-object or per-function access control.

The CORNERSTONE MCP starter (`cookiecutter-agentic-ci`) must codify these threat mitigations
as non-negotiable standards, enforced by CI and by agent routing rules.

---

## Decision

### 1. New skill: `common/security/mcp-security-auditor`

A dedicated skill covering MCP-specific attack vectors, distinct from the existing
`security-expert` (which covers classical crypto/auth). The `security-expert` skill
now delegates to `mcp-security-auditor` for all MCP surfaces.

### 2. MCP starter routing update

The MCP starter's `AGENTS.md` mandates `mcp-security-auditor` invocation:
- **Before** writing any `@mcp.tool()` (threat model first)
- **After** implementation (post-implementation audit before merge)

The development workflow now has 8 steps instead of 6; security gates at steps 2 and 7.

### 3. Red-team CI gate: `tools/red_team_mcp.py`

A Python harness added to every generated MCP project. It runs:
- **Phase 1a** — static analysis of tool docstrings for poison patterns
- **Phase 1b** — adversarial probe battery (SQL injection, shell injection, path traversal,
  prompt injection payloads, oversized inputs) across all registered tools
- **Phase 1c** — description integrity check (hash capture for rug-pull detection)

The CI pipeline runs this gate **before** the ADR gate. Exit code 1 on any HIGH+ finding.

### 4. BDD security contract: `tests/features/security.feature`

Seven Gherkin scenarios covering the mandatory security behaviors:
- SQL metacharacter rejection
- Shell injection rejection
- Path traversal rejection
- Structured return envelope (no raw external content)
- BOLA (cross-caller record access blocked)
- PII field exclusion
- Oversized input rejection

These scenarios are generated with every MCP project and must go green before merge.

### 5. Dogfeed loop

CORNERSTONE's own agents (Claude, Gemini) use `mcp-security-auditor` to audit
CORNERSTONE's own tools (`check_adr_gate.py`, `emit_ci_event.py`, `red_team_mcp.py`).
Findings from real audits feed back as checklist items in the skill's `SKILL.md`.

---

## Security Standards (normative)

Every `@mcp.tool()` in a Cornerstone MCP project MUST:

| # | Standard | Enforcement |
|---|----------|-------------|
| S1 | Docstring is a static literal string | `red_team_mcp.py` Phase 1a |
| S2 | Returns a typed dict, never a raw external string | `mcp-security-auditor` review |
| S3 | Input validated via Pydantic or explicit guards | `code-reviewer` + unit tests |
| S4 | Authorization check (ownership) before data access | `mcp-security-auditor` review |
| S5 | No PII fields in output (asserted by unit test) | `tdd-developer` + `qa-validator` |
| S6 | Audit log entry emitted per call | domain telemetry port |
| S7 | String inputs have max-length bounds | `red_team_mcp.py` Phase 1b |
| S8 | Exceptions caught; stack traces not returned to caller | `code-reviewer` |

---

## Consequences

- Every new MCP tool requires `mcp-security-auditor` sign-off — this adds one step to the
  workflow but catches CRITICAL and HIGH issues before they ship.
- `tools/red_team_mcp.py` is a required CI gate — failing tests block merge, not just warn.
- `security-expert` scope is narrowed — it now delegates MCP surfaces to `mcp-security-auditor`,
  keeping each skill focused.
- The MCP starter's `tests/features/security.feature` generates stub step definitions that
  teams must implement — they cannot pass without hardening their tools.

---

## Related ADRs

- ADR-0001 (MCP starter architecture) — extended by this ADR
- ADR-0038 (Ruflo integration) — MCP tooling context
- ADR-0039 (TDD/BDD dream team) — workflow that this ADR extends with security gates
