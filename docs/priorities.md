<!-- [skip-adr] operational documentation — telemetry boundary update + lodge#2 PR reference — not an architectural decision -->
# Issue Priorities — Cornerstone

> **Last updated:** 2026-05-21
> **Total open issues:** 30 <!-- [skip-adr] updated -->
> **Triage method:** see [Framework](#framework) section below

---

## Framework

Issues are placed into one of five tiers using three discriminating filters applied in order:

### Filter 1 — Live vs. Theoretical

Pre-mortem issues (label `pre-mortem`) are *predicted* failures that have not yet occurred.
A live `severity:major` outranks a theoretical `severity:blocker` every time.

### Filter 2 — Existing labels as base signal

The repo already carries `severity:{blocker,critical,major,minor}`, `urgent`, and `pre-mortem`.
Tiers layer two additional dimensions on top of those labels:

| Dimension | Values |
|-----------|--------|
| **Status** | `live` (actively broken) · `predicted` (pre-mortem, unfired) |
| **Phase gate** | `v1.x-ga` (blocks the current milestone) · `post-ga` · `backlog` |

### Filter 3 — v1.x coherence

Issue #341 (FM-08) documents that v1.x was declared closed while five load-bearing items remain open.
Any issue that is a load-bearing dependency of v1.x GA is escalated to Tier 2 regardless of its original label.

### Tier definitions

| Tier | Name | Criteria |
|------|------|----------|
| **T1** | Act Today | Live failure OR live security exposure in shared infrastructure |
| **T2** | v1.x GA Blockers | Required to declare v1.x shipped; sourced from FM-08 analysis and the `[v1.x]` milestone cluster |
| **T3** | Critical Risk Mitigation | Predicted failures with critical/major severity and high consequence if fired; address in v1.1 or alongside v1.x |
| **T4** | Sprint Backlog | Valuable feature work, no current urgency; group into coherent workstreams |
| **T5** | Exploratory / Minor | Long-horizon or low-severity; revisit quarterly |

---

## Tier 1 — Act Today

*Live risk. Nothing else ships until T1 is clear.*

### #53 — `security: plaintext API token committed in .mcp.json`

- **Labels:** `security`
- **Status:** Code fixed in commit `63421ad` (`.mcp.json` now uses `${HOSTINGER_API_TOKEN}`), but the Hostinger token remains in git history.
- **Why T1:** Every collaborator with `git clone` access can retrieve live infrastructure credentials (DNS, VPS, billing).
- **Required actions:**
  1. Confirm token has been rotated at Hostinger dashboard → API Tokens
  2. Scrub history with `git filter-repo --path .mcp.json --invert-paths` (or BFG)
  3. Force-push all branches after scrub (coordinate with all collaborators)
  4. Close issue

---

## Tier 2 — v1.x GA Blockers

*Source: FM-08 (#341) analysis of `proposed_architecture/README.md §7`.*
*Close #341 last, after all items below are resolved.*

### Architectural blockers

| # | Issue | Why it blocks GA |
|---|-------|-----------------|
| **#334** | `[pre-mortem FM-01] CornerStone Server has no deployment artifact` | L0 onboarding is unexecutable without a deployable artifact |
| **#335** | `[pre-mortem FM-02] Crisol RBAC fine-grained control unimplemented` | Ships a broken security promise — claims per-workspace isolation that doesn't exist; lives in `crisol-gateway` repo |
| **#336** | `[pre-mortem FM-03] Knowledge Bridge has no write serialization` | Concurrent agents corrupt the KDB; rare now, catastrophic as adoption grows |
| **#341** | `[pre-mortem FM-08] v1.x declared closed with load-bearing items open` | Meta-tracking issue — close after all v1.x items below are resolved |

---

## Tier 3 — Critical Risk Mitigation

*Pre-mortem failures that haven't fired yet. High consequence if they do. Address in v1.1 or in parallel with v1.x work.*

| # | Issue | Severity | Risk summary |
|---|-------|----------|-------------|
| **#337** | `FM-04: AgentGateway fork risks upstream drift and unpatched CVEs` | `critical` | **No-code fix** — scheduled GH Action diffs upstream AgentGateway weekly; opens issue on drift. Do this standalone. <!-- [skip-adr] triage re-prioritization 2026-05-21 --> |
| **#345** | `FM-12: No starter upgrade contract` | `major` | **Promoted from T4** — starters changed 3× in 2 weeks. Generated projects diverging now. Fix: `cornerstone upgrade` diff+patch protocol. |
| **#338** | `FM-05: Eval gate measures self-consistency, not real-world effectiveness` | `critical` | Quality gate gives false confidence; skills could degrade with passing evals. Fix: external oracle test harness against real-world tasks. |
| **#339** | `FM-06: Gemini text-embedding-004 is a SPOF for KDB` | `critical` | Single model for all embeddings — deprecation kills the KDB. BM25 search survives (per threat model F3-D1). Fix: multi-model fallback. |
| **#340** | `FM-07: crisol-register CI silently swallows failures` | `critical` | **Unblocked once #90 merges** — `continue-on-error: true` makes registration gaps invisible. Implement `if: failure()` notification step alongside #90. |

---

## Tier 4 — Sprint Backlog

*Coherent workstreams — schedule as groups, not individual issues.*

### LODGE workstream → moved to `deagentic/lodge`

<!-- [skip-adr] operational doc update — no architectural change -->
LODGE is the server; this repo is the client. Threat model + secret rotation runbook live in [deagentic/lodge#2](https://github.com/deagentic/lodge/pull/2). Telemetry is handled by the LODGE server as of 2026-05-21 — issue #344 (FM-11) re-filed there; `services/observability` submodule (`deagentic/cornerstone-observability`) removed from this repo.

| # | Issue | Notes |
|---|-------|-------|
| ~~**#385**~~ | ~~`feat(lodge): bootstrap minimal LODGE service`~~ | ✅ Closed — implementation in deagentic/lodge; specs in [lodge#2](https://github.com/deagentic/lodge/pull/2) |
| ~~**#386**~~ | ~~`feat(lodge): GitHub webhook receiver for issue triage`~~ | ✅ Closed — implementation in deagentic/lodge; HMAC-SHA256 spec in lodge#2 |
| ~~**#344**~~ | ~~`FM-11: Telemetry is fire-and-forget with no buffer`~~ | ✅ Closed — re-filed in deagentic/lodge (telemetry now owned by LODGE server) |

### MCP tooling workstream ⬅ do first — #90 unblocks T3 #340

| # | Issue |
|---|-------|
| ~~**#88**~~ | ~~`feat(mcp-starter): add mcp-catalog.yaml template + crisol_gateway_url vars`~~ | ✅ Closed — merged PR #422 (v0.71.0) <!-- [skip-adr] --> |
| **#89** | `feat(cli): implement cornerstone mcp register — idempotent catalog PR` ← **start here** |
| **#90** | `feat(mcp-starter): add crisol-register CI gate to MCP starter ci.yml` ← merging this closes T3 #340 |
| **#91** | `feat(telemetry): emit mcp.registered event on successful gateway registration` |

### Skill ecosystem workstream (build foundational first)

| # | Issue |
|---|-------|
| **#81** | `feat: extend SKILL.md schema with evolution metadata fields` ← start here |
| **#82** | `feat: skill health monitoring in cornerstone doctor and status` |
| **#84** | `feat: semantic skill search in cornerstone sync` |
| **#83** | `feat: cornerstone skills contribute — reverse sync for community sharing` |
| **#85** | `feat: cornerstone skills fix — LLM-driven auto-repair for degraded skills` |
| **#86** | `feat: cornerstone skills learn — capture novel agent patterns as draft SKILL.md` |

### Individual items

| # | Issue | Notes |
|---|-------|-------|
<!-- [skip-adr] triage update — #344 closed, moved to deagentic/lodge -->
| **#377** | `[Pipeline] POC: Cornerstone ↔ KDB/Keystone integration` | In progress; assigned <!-- [skip-adr] --> |
| ~~**#369**~~ | ~~`feat: integrate sonarqube-mgmt skill from cornerstone-agents`~~ | ✅ Closed — ADR-0097, skill, and AGENTS.md row all in place |
| **#347** | `FM-14: ADR-0063 couples MCP registration to Crisol implementation` | `severity:major` — review scope after #89 lands; may narrow or close |
| **#323** | `feat(tests): improve coverage on feature/community-v1-beta branch` | Unassigned; low urgency |

---

## Tier 5 — Exploratory / Minor

*Revisit quarterly or when a relevant workstream opens.*

| # | Issue | Notes |
|---|-------|-------|
| **#66** | `feat: cornerstone-kdb — agentic knowledge database (MCP-served)` | Assigned; long horizon |
| **#65** | `feat(adopt): learn from legacy patterns to reduce adoption cost` | Unassigned |
| **#79** | `[Feature]: analyze and try self-evolving agents` | Research |
| **#78** | `[Feature]: context-timeline` | Research |
| **#93** | `Transform Claude.ai DeAcero design system to DESIGN.md` | Assigned: angelik177 |
| **#87** | `chore(design): recopilar manual de marca DeAcero como insumo para DESIGN.md` | Assigned: angelik177 |

---

## Issue count by tier

| Tier | Issues | Count |
|------|--------|-------|
| T1 — Act Today | #53 | 1 |
| T2 — v1.x GA Blockers | #334, #335, #336, #341 | 4 |
| T3 — Critical Risk Mitigation | #337, #345, #338, #339, #340 | 5 | <!-- [skip-adr] #345 promoted from T4 -->
| T4 — Sprint Backlog | #89–91, #81–86, #377, #347, #323 | 12 |
| T5 — Exploratory / Minor | #66, #65, #79, #78, #93, #87 | 6 |
| **Total** | | **30** | <!-- [skip-adr] count after #88, #369 closed -->
