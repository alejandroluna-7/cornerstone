# ADR-0110 — Lodge as MCP Registration and Governance Authority

**Status:** Proposed
**Date:** 2026-05-21
**Deciders:** jalban-ext@deacero.com
**Supersedes:** ADR-0087, ADR-0063
**Extends:** ADR-0089

---

## Context

ADR-0063 established the MCP registration pattern against `crisol-gateway` as the named
implementation. ADR-0087 re-stated the protocol in gateway-agnostic terms, retaining
`crisol-gateway` as the reference implementation while acknowledging that any conformant
gateway could be substituted.

Neither ADR anticipated Lodge. Lodge (ADR-0089) was introduced as the org-wide coordination
platform. Its MCP catalog domain (`POST /api/v1/mcp/register`) was defined — but in ADR-0089,
Lodge's role was to act as a **broker** that forwards registration to `crisol-gateway` via PR.
This means crisol-gateway remained the authority; Lodge was merely a passthrough.

This design has two structural problems that become blockers for v1.0:

1. **Governance is split.** The approval workflow lives in crisol-gateway's PR process;
   RBAC policy lives in crisol-gateway's CEL rules; routing configuration lives in
   crisol-gateway's deployment. Lodge, which holds all other org authority, has no
   actual governance control over MCP tools.

2. **RBAC is not enforced on the hot path.** Under ADR-0087 / ADR-0089, Lodge does not
   intercept live MCP tool calls. RBAC enforcement at call time is absent or delegated
   to each individual MCP server — which violates the principle of centralizing access
   control that Lodge exists to provide.

`crisol-gateway` was deployed to staging (ADR-0079) as a prototype. Its catalog entries
are prototype-era artifacts. It has not reached production; no production traffic depends
on it. v1.0 must correct the governance boundary before any MCP server goes to production.

---

## Decision

**Lodge is the sole MCP registration and governance authority for Cornerstone v1.0.**

This decision has two parts: governance of the registration lifecycle (control plane), and
enforcement of RBAC on live tool calls (data plane). Lodge owns both.

`crisol-gateway` is deprecated. Its routing and policy functions are absorbed into Lodge.

---

## Registration Flow (Control Plane)

The v1.0 MCP registration flow is:

```
cornerstone new
  → generates mcp-catalog.yaml in the scaffolded project

cornerstone mcp register
  → reads mcp-catalog.yaml
  → POST /api/v1/mcp/register to Lodge
  → Lodge validates the manifest schema
  → Lodge enqueues the registration as PENDING

Lodge UI (admin surface)
  → platform admin reviews the pending registration
  → admin approves → Lodge transitions status to ACTIVE
  → Lodge applies routing configuration and RBAC policy internally
  → Lodge emits a mcp.registered telemetry event
```

No PR to crisol-gateway is opened. Lodge is the terminal destination of the registration
request. The approval queue is a first-class domain concept inside Lodge, not an external
PR-based workflow.

### `mcp-catalog.yaml` role

`mcp-catalog.yaml` survives as the canonical manifest format. It is the machine-readable
declaration of what an MCP server exposes and what access it requires. The file is generated
by `cornerstone new` and committed into the project repository as source-of-truth.

`cornerstone mcp register` is the developer-facing CLI shortcut to submit the manifest.
Lodge UI is the primary surface for platform admins to manage the registration lifecycle —
reviewing pending registrations, approving or rejecting them, and auditing the active catalog.
The two surfaces are complementary; neither replaces the other.

---

## Runtime Flow (Data Plane)

**Lodge is on the hot path for every MCP tool call.**

When an agent invokes an MCP tool:

```
Agent → MCP tool call
  → Lodge intercepts (proxy or enforcer role)
  → Lodge checks: is the caller authenticated?
  → Lodge checks: does the caller's RBAC grants allow this tool on this resource?
  → DENY  → Lodge returns 403; call is blocked; event logged
  → ALLOW → Lodge forwards to the target MCP server; response returned to agent
```

RBAC evaluation is performed on every call, not cached at session start. The RBAC policy
evaluated is the same policy managed via `POST /api/v1/rbac/grants` (ADR-0089 §③ RBAC).
MCP tool access is a resource type within Lodge's RBAC model, not a separate system.

This makes Lodge a **latency-sensitive, high-availability runtime dependency**. Any Lodge
outage or sustained latency degradation directly blocks all MCP tool calls org-wide.
This HA requirement is captured in the consequences section.

---

## Consequences

### What changes from ADR-0087 and ADR-0089

- **ADR-0087 is superseded.** The registration protocol defined there (manifest → CI job →
  gateway PR → gateway CI gate) no longer applies. Lodge's approval queue replaces the
  PR-based workflow. The `mcp-catalog.yaml` schema from ADR-0087 is retained as the manifest
  format; the delivery mechanism changes.

- **ADR-0063 is superseded.** It is retained as a historical record of the crisol-gateway
  decision. No active protocol references it.

- **ADR-0089 is extended, not superseded.** The Lodge server definition stands.
  This ADR adds two things ADR-0089 did not capture: (a) Lodge owns the MCP approval queue
  as a first-class domain, not a forwarding relay; (b) Lodge is on the hot path for RBAC
  enforcement on live MCP tool calls.

- **`crisol-gateway` is deprecated.** No new MCP servers register via crisol-gateway.
  The prototype catalog entries in `deagentic/crisol-gateway` are legacy artifacts; they
  are not migrated. Lodge starts with an empty catalog. v1.0 does not require data migration
  from crisol-gateway.

### Positive

- RBAC enforcement is centralized and consistent. Every MCP tool call is subject to the
  same policy engine, managed in one place.
- The approval workflow is a first-class product feature with UI, audit trail, and
  telemetry — not an ad-hoc PR process.
- The `mcp-catalog.yaml` format is preserved; developer tooling (`cornerstone mcp register`)
  requires no change at the manifest layer.
- crisol-gateway is removed as a deployment dependency, simplifying the production topology.

### Negative

- **Lodge becomes a hard dependency for all MCP traffic.** There is no fallback path.
  If Lodge is unavailable, all MCP tool calls fail. This elevates Lodge's availability
  requirement from "best-effort for registration" to "production SLA for every tool call."
- **Lodge latency directly affects agent response time.** Every MCP tool call incurs a
  Lodge RBAC check. Lodge must be co-located or reachable with low latency from all agent
  execution environments.
- The Lodge team absorbs routing and policy functionality previously delegated to
  crisol-gateway, increasing the scope of Lodge's implementation surface for v1.0.

---

## Migration

`crisol-gateway` catalog entries are prototype-era artifacts. Lodge starts with an empty
MCP catalog. Any MCP server that was registered via crisol-gateway must re-register through
the Lodge flow after v1.0 is available. No automated migration script is in scope for v1.0.

Teams with prototype MCP servers registered in crisol-gateway are responsible for submitting
a `cornerstone mcp register` request before relying on those tools in production.

---

## Resolved Architecture Decisions

The following questions were open at the time this ADR was drafted. They are now closed.

---

### Policy Propagation (was OQ-1)

Lodge evaluates RBAC directly from its policy store on every call. There is no separate
policy cache and no sidecar propagation step.

- **Approval propagation is eventual.** Once a platform admin approves a registration via
  Lodge UI, the catalog entry transitions to ACTIVE and all subsequent calls enforce it
  immediately. The human approval workflow itself may take minutes to hours to complete;
  that latency is acceptable and by design. There is no technical propagation delay once
  the admin acts.

- **Revocation propagation is instant.** Revoking a registration removes or disables the
  catalog entry in the policy store. Lodge reads the policy store on the next incoming call;
  no cache invalidation step is required. A revocation applied at time T is enforced on the
  first call received at time T+ε.

- **`cornerstone sync` role is metadata-only.** The sync command pulls catalog metadata
  (MCP server names, tool signatures, descriptions) to support IDE autocomplete. It does
  not affect routing or RBAC enforcement. Routing and enforcement are handled exclusively
  by Lodge at call time. Developers who have not run `cornerstone sync` recently are
  unaffected in terms of access control; they may only lack local IDE hints.

---

### Lodge High-Availability Topology (was OQ-2)

**Fail-open.** If Lodge is unreachable, MCP tool calls pass through on the last valid
scoped API tokens held by the agent. Agents continue operating during a Lodge outage.

Trade-off accepted: revocations applied during a Lodge outage window do not take effect
until Lodge recovers and resumes RBAC evaluation. This was a deliberate choice — agent
continuity during infrastructure incidents takes priority over revocation latency guarantees,
given that revocation events are rare and the agent population is small.

**Scale target.** The v1.0 deployment must handle approximately 50 concurrent agents
(local developer machines plus CI runners combined). This is medium load. A single
well-provisioned instance is sufficient for v1.0.

**Deployment topology.**
- Development and staging: Docker Compose (single Lodge container co-located with the
  agent runtime)
- Production: Cloud Run (managed, single-region, auto-scaled within one instance class)
- Lodge does not require a dedicated operations team to maintain at this scale

**Horizontal scaling** is deferred to post-v1.0. When the concurrent agent count grows
beyond what a single Cloud Run instance can serve with acceptable p99 latency, a
horizontal scaling ADR will be opened at that time.

---

## Related

- ADR-0063 — original crisol-gateway decision (historical, immutable)
- ADR-0087 — community-edition MCP registration protocol (superseded by this ADR)
- ADR-0089 — Lodge platform server definition (extended by this ADR)
- ADR-0091 — hexagonal architecture for Cornerstone CLI
- ADR-0013 — hexagonal architecture mandate (governs Lodge's internal structure)
- FM-14 (pre-mortem #347) — ADR coupling to implementation (motivates this decoupling)
