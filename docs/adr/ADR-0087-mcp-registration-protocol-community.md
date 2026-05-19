# ADR-0087: MCP Catalog and Registration Protocol (Community Edition)

## Status
Accepted — Supersedes: ADR-0063

## Context

ADR-0063 ("MCP Registration Protocol with crisol-gateway") was written when
Crisol was the only known implementation of the MCP gateway pattern. It names
`crisol-gateway` directly in the protocol definition. ADRs are immutable by
Cornerstone policy. If a deployer uses a different gateway product, ADR-0063
is incorrect as written but cannot be updated.

The pre-mortem (FM-14) and `proposed_architecture/README.md §7 item #2`
independently identified this coupling as a known future failure mode.

## Decision

This ADR re-states the MCP registration protocol in deployer-agnostic terms.
References to `crisol-gateway` in this ADR identify it only as the **named
OSS implementation** that Cornerstone ships — not as a required component.

### Protocol definition

A Cornerstone-generated MCP server registers itself with its gateway by:

1. **Manifest** — a `catalog/<name>-mcp.yaml` file in the gateway repository
   with a stable schema:
   ```yaml
   name: <string>           # kebab-case identifier
   owner: <team>
   repo: <url>
   description: <string>
   route: /<path>           # path under the gateway's public domain
   tools_allowlist: [...]   # explicit list; gateway blocks all others
   rbac:                    # at minimum: reader/contributor/approver roles
     reader: { ... }
   ```

2. **Registration CI job** — a job in the MCP server's CI pipeline that:
   - Opens or updates a PR to the gateway repository with the manifest.
   - Fails loudly (non-zero exit, no `continue-on-error`) if the gateway is
     unreachable or the PR cannot be opened.
   - Emits a `mcp.registered` telemetry event on success.

3. **Gateway audit gate** — the gateway repository's CI must validate every
   incoming manifest PR against the schema before merge. The gate is
   responsible for RBAC correctness and allowlist non-emptiness.

4. **Security audit gate** — any manifest that grants write tools to roles
   broader than an explicit email list MUST include a security review sign-off
   (e.g., a CODEOWNERS approval from the security team).

### Named OSS implementation

`deagentic/crisol-gateway` implements this protocol via:
- AgentGateway catalog (`catalog/<name>-mcp.yaml`)
- `crisol-register` CI action
- CEL RBAC rules per AgentGateway's policy model

ADR-0063 remains the historical record of the decision to adopt this pattern
via Crisol specifically. This ADR supersedes it for the community-edition
protocol definition.

### FM-07 fix (silent CI failures)

Registration CI jobs MUST NOT use `continue-on-error: true`. A failed
registration is a deployment failure. Jobs that fail silently leave the catalog
stale, making tools unavailable without a visible error. This is now a
protocol requirement, not a recommendation.

## Consequences

**Positive:**
- Deployers can use any gateway that satisfies the protocol without invalidating
  Cornerstone ADRs.
- FM-07 (silent registration failures) becomes a protocol violation that
  reviewers can reject in code review.
- Diagram nodes that referenced `ADR-0063` can now reference `ADR-0087` for
  the community-edition semantic.

**Negative:**
- Two ADRs now cover the same topic (ADR-0063 for historical record,
  ADR-0087 for active protocol). New contributors must read both to understand
  the full history.
- The manifest schema above is not formally versioned in this ADR. A follow-up
  ADR should introduce a `schema_version` field when the first breaking change
  is needed.

## Related

- ADR-0063 — original decision (Crisol-specific, immutable, historical)
- FM-07 (pre-mortem #340) — silent crisol-register failures
- FM-14 (pre-mortem #347) — ADR coupling to implementation
- `proposed_architecture/README.md §7 item #2`
- `proposed_architecture/crisol_gateway.mermaid` — named OSS implementation
- `proposed_architecture/mcp_gateway_pattern.mermaid` — abstract pattern
