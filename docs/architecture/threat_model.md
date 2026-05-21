<!-- [skip-adr] threat model document — architectural decision in ADR-0104 -->
# Cornerstone Threat Model — STRIDE Analysis

> **Methodology:** STRIDE (ADR-0104)
> **Last updated:** 2026-05-21
> **Status:** Living document — re-run STRIDE on any new cross-boundary flow.

Each threat entry follows the format:

| Field | |
|---|---|
| **ID** | Unique identifier `Fx-Sy/Tx/Rx/Ix/Dx/Ex-N` |
| **STRIDE** | Category |
| **Flow** | Source diagram |
| **Threat** | What an adversary can do |
| **ATT&CK** | MITRE technique(s) if applicable |
| **Disposition** | Mitigated / Accepted / Transferred |
| **Control / Note** | What reduces or bounds the risk |

---

## Flow 1 — Crisol Gateway Auth

**Diagram:** [`docs/architecture/crisol_gateway.mermaid`](crisol_gateway.mermaid)
**Trust boundaries:** Public internet → Pomerium (OAuth) → AgentGateway (CEL RBAC) → MCP backends

| ID | STRIDE | Threat | ATT&CK | Disposition | Control / Note |
|----|--------|--------|--------|-------------|----------------|
| F1-S1 | Spoofing | JWT replay — attacker captures a valid JWT and replays before expiry (5–15 min window) | T1539 | Mitigated | Short JWT TTL (5–15 min); ES256 signature bound to issuer; `aud` claim validates intended recipient. Session theft during the TTL window remains an accepted residual. |
| F1-S2 | Spoofing | Dynamic Client Registration (DCR) abuse — adversary registers an MCP client from an unauthorized domain | T1078 | Mitigated | `mcp_allowed_client_id_domains` allowlist enforced at Pomerium before OAuth flow begins. |
| F1-T1 | Tampering | JWT payload forgery — attacker modifies `groups` or `email` claim after issuance | T1600 | Mitigated | ES256 asymmetric signature; AgentGateway validates against JWKS endpoint (`/.well-known/pomerium/jwks.json`). Forged payload fails HMAC verification. |
| F1-T2 | Tampering | Directory API group staleness — stale 10-min cache allows a revoked user to continue using tools | — | Accepted | `workspace_groups.rs` cache TTL is a design tradeoff (latency vs. freshness). Max exposure: 10 min after group removal. Tracked as FM-02 (#335). |
| F1-R1 | Repudiation | No per-tool-call audit log — attacker or insider calls MCP tools without leaving a traceable record | T1562.008 | Accepted | AgentGateway does not currently emit per-call audit events. Accepted until observability (Tier 4 #344) is implemented. |
| F1-I1 | Info Disclosure | `Authorization: Bearer` token leak to backend — raw token forwarded from Pomerium to AgentGateway | — | Mitigated | Pomerium strips the `Authorization` header by design; JWT is re-injected as `X-Pomerium-Jwt-Assertion`. Documented in ADR crisol-018. |
| F1-I2 | Info Disclosure | JWT claims in `X-Pomerium-Jwt-Assertion` readable by any backend — includes email and group membership | — | Accepted | Header is transmitted on private internal network only. Backends are trusted to handle claim data appropriately. |
| F1-D1 | Denial of Service | JWKS endpoint unavailability — if `auth.<org-domain>/.well-known/pomerium/jwks.json` is unreachable, AgentGateway cannot validate any JWT | T1498 | Accepted | AgentGateway has no key-caching fallback (by design — stale keys are a security risk). JWKS availability is transferred to the IdP SLA. |
| F1-E1 | Elevation of Privilege | CEL policy bypass via workspace group manipulation — attacker modifies IdP group membership to gain access to restricted tools | T1484 | Accepted | IT/IAM controls group membership. CEL evaluates `workspace.groups` at request time (with 10-min cache lag). Fine-grained RBAC (FM-02 / #335) is a GA blocker. |
| F1-E2 | Elevation of Privilege | Forked AgentGateway unpatched CVE — crisol-gateway forks AgentGateway; upstream security patches may not be applied | T1190 | Accepted | Tracked as FM-04 (#337). Engineering Platform must monitor upstream releases. Accepted until a dependency management process is established. |

---

## Flow 2 — CS Server Bootstrap

**Diagram:** [`docs/architecture/bootstrap.mermaid`](bootstrap.mermaid)
**Trust boundaries:** Local CLI → CS Server (authenticated) → GitHub Org API → local filesystem

| ID | STRIDE | Threat | ATT&CK | Disposition | Control / Note |
|----|--------|--------|--------|-------------|----------------|
| F2-S1 | Spoofing | CS Server impersonation — rogue server at the same URL intercepts `cornerstone new` requests | T1557 | Accepted | No client-side certificate pinning specified. Trust is derived from HTTPS cert validity. Acceptable for internal deployment; would require pinning for high-assurance environments. |
| F2-T1 | Tampering | Org template poisoning — attacker with GitHub write access to `template-*` repos injects malicious code before `cornerstone new` clones the repo | T1195.001 | Mitigated | PR gate + human review on template repos. Governance: merge = publish. Revert = depublish. |
| F2-T2 | Tampering | Community starter supply chain — the public `deagentic/cornerstone-agents` repo is compromised, injecting malicious SKILL.md or hooks | T1195.002 | Accepted | Tracked as FM-04 (#337). No signature verification on community content. Eval gate (Flow 4) provides some behavioral guardrails but does not verify provenance. |
| F2-R1 | Repudiation | No bootstrap audit log — CS Server does not record which user triggered `POST /api/v1/projects/init` | T1562 | Accepted | GitHub API calls appear in the org audit log (GitHub Enterprise). CLI-level audit is out of scope for v1.x. |
| F2-I1 | Info Disclosure | GitHub PAT exposure — PAT is held in process environment during bootstrap; visible in `/proc/<pid>/environ` to local root | T1552.001 | Accepted | PAT scoped to minimum permissions. Rotation runbook required. `NEVER in repo` policy enforced by bandit B105 + pre-commit. |
| F2-D1 | Denial of Service | CS Server unavailability — L0 onboarding is blocked when CS Server is down | T1498 | Accepted | Tracked as FM-01 (#334). No deployable artifact for CS Server yet. GA blocker. |
| F2-E1 | Elevation of Privilege | Cookiecutter post-gen hook execution — `post_gen_project.py` runs as the invoking user with no sandbox; a compromised template can execute arbitrary code | T1204.002 | Accepted | Hooks run in user context (not elevated). Template changes require PR review. Accepted as an inherent property of the cookiecutter model. |

---

## Flow 3 — Learning Protocol / KDB Ingestion

**Diagram:** [`docs/architecture/learning_protocol_kdb.mermaid`](learning_protocol_kdb.mermaid)
**Trust boundaries:** Any agent → Learning Protocol → KDB (Keystone) → RBAC-gated query surface

| ID | STRIDE | Threat | ATT&CK | Disposition | Control / Note |
|----|--------|--------|--------|-------------|----------------|
| F3-S1 | Spoofing | Agent identity forgery — any process can call the Learning Protocol without authenticating as a specific agent | T1078 | Accepted | No agent identity attestation exists in v1.x. All agents are trusted equally within the same session. Scope: internal tooling only. |
| F3-T1 | Tampering | Adversarial content injection via legacy codebase — a legacy codebase analyzed by `software-archeologist` may contain prompt injection payloads that alter the ingested WikiPage | T1565.001 | Accepted | Pydantic `extra=forbid` on WikiPage schema validates structure but not semantic content. Circuit breaker (>3 agent iterations → HALT) limits blast radius. Tracked as open risk. |
| F3-T2 | Tampering | WikiPage schema bypass — attacker with direct filesystem access overwrites `wiki/kb-XXXX.md` bypassing Pydantic validation | T1565.001 | Accepted | Filesystem access requires repository write access. Protected by standard git branch policies. |
| F3-R1 | Repudiation | No KDB write audit trail — KDB ingestion does not record which agent wrote which WikiPage, when, or from which session | T1562 | Accepted | `git log` provides file-level history for disk-backed WikiPages. In-memory state has no audit trail. |
| F3-I1 | Info Disclosure | Org-scoped knowledge cross-project exposure — RBAC scope-check may be misconfigured, exposing org-level pages to project-scoped queries | T1530 | Mitigated | RBAC `scope` field on WikiPage checked before returning query results. Validation: `scope ∈ {org, project, team}` enforced at schema level. |
| F3-D1 | Denial of Service | Gemini text-embedding-004 SPOF — all KDB embeddings use a single model; API deprecation or outage makes the entire KDB unsearchable via semantic queries | T1499 | Accepted | Tracked as FM-06 (#339). BM25 keyword search remains functional during embedding outage. Semantic search path is unavailable. Accepted until multi-model fallback is implemented. |
| F3-E1 | Elevation of Privilege | RBAC scope-check bypass — bug in `domain/search.py` scope filter leaks restricted pages | T1212 | Accepted | No formal security review of search.py scope filter logic. Accepted pending code review (tracked under #342 follow-on work). |

---

## Flow 4 — Skills Sync Eval Gate

**Diagram:** [`docs/architecture/skills_sync_eval_gate.mermaid`](skills_sync_eval_gate.mermaid)
**Trust boundaries:** `.cornerstone` config → `agents_repo` (GitHub) → local `.agents/skills/` → LLM eval provider

| ID | STRIDE | Threat | ATT&CK | Disposition | Control / Note |
|----|--------|--------|--------|-------------|----------------|
| F4-S1 | Spoofing | Compromised agents_repo — attacker with write access to `deagentic/cornerstone-agents` publishes a malicious SKILL.md | T1195.002 | Accepted | No signature verification on skills. Eval gate checks behavioral consistency (soul.md invariants) but cannot detect a consistently malicious skill. Tracked as FM-04 (#337) supply chain risk. |
| F4-T1 | Tampering | soul.md tampering — local `soul.md` is modified to remove invariants, allowing a degraded or malicious skill to pass the soul check | T1565.001 | Accepted | `soul.md` is a local file writable by any committer. Protect via branch policies (require PR review on `.agents/` path). |
| F4-T2 | Tampering | evals.json manipulation — test cases weakened or removed so a degraded skill scores above `min_pass_rate` | T1565.001 | Accepted | Tracked as FM-05 (#338). Eval gate measures self-consistency against its own test cases, not real-world effectiveness. Acknowledged design limitation. |
| F4-R1 | Repudiation | SPECIATE PRs not attributed to user — the PR opened against `agents_repo` is authored by the CI service account, not the triggering user | T1562 | Accepted | PR description should include session context. No automated mechanism to attribute to human user in v1.x. |
| F4-I1 | Info Disclosure | Org-specific prompts in skills pushed to public agents_repo — SPECIATE opens a PR to the public community repo; the speciated skill may contain org-specific context | T1213 | Accepted | Engineering Platform must review SPECIATE PRs before merge. The PR gate (human review) is the control. |
| F4-D1 | Denial of Service | LLM provider failure blocks sync — if both primary and fallback providers fail, `cornerstone sync` cannot complete the eval gate | T1499 | Mitigated | `fallback_enabled = true` in PROVIDER subgraph; system tries alternate provider on error. If both fail, sync exits with error and retains existing local skills (no regression). |
| F4-E1 | Elevation of Privilege | SPECIATE opens arbitrary PR to agents_repo — a crafted SKILL.md update could trigger SPECIATE to open a PR with adversarial content on the shared community repo | T1204 | Accepted | PR gate requires human review by Engineering Platform before merge into `deagentic/cornerstone-agents`. The PR itself is not auto-merged. |

---

## Accepted Risk Register

The following accepted risks have not yet been assigned tracking issues. They must be filed before the next quarterly review.

| Threat ID | Summary | Priority |
|-----------|---------|----------|
| F1-R1 | No per-tool-call audit log | T4 |
| F3-S1 | No agent identity attestation | T5 |
| F3-T1 | Adversarial content via legacy analysis | T3 |
| F3-R1 | No KDB write audit trail | T4 |
| F3-E1 | RBAC scope filter not formally reviewed | T3 |
| F4-T1 | soul.md writable without review | T4 |
| F4-R1 | SPECIATE PR not attributed to user | T5 |
| F4-I1 | Org prompts may leak via SPECIATE PR | T3 |

---

## Out of Scope (v1.x)

- LODGE webhook receiver — see `services/lodge/THREATS.md` (issue #387)
- Telemetry pipeline (`services/observability/`) — no sensitive data in telemetry events; low priority
- SonarQube integration — no credentials in analysis path; threats are in secret management at VPS level
- Client-side (Claude Desktop, VSCode MCP) — external components; trust boundary is the public HTTPS endpoint
