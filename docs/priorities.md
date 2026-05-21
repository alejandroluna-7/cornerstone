<!-- [skip-adr] operational documentation — not an architectural decision -->
# Issue Priorities — Cornerstone

> **Last updated:** 2026-05-20
> **Total open issues:** 49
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
- **Status:** Code fixed in commit `63421ad`, but the Hostinger token remains in git history.
- **Why T1:** Every collaborator with `git clone` access can retrieve live infrastructure credentials (DNS, VPS, billing).
- **Required actions:**
  1. Confirm token has been rotated at Hostinger dashboard → API Tokens
  2. Scrub history with `git filter-repo --path .mcp.json --invert-paths` (or BFG)
  3. Force-push all branches after scrub (coordinate with all collaborators)
  4. Close issue

### #340 — `[pre-mortem FM-07] crisol-register CI silently swallows failures`

- **Labels:** `bug`, `severity:critical`, `pre-mortem`
- **Status:** Live bug — CI job reports success even when MCP registration fails.
- **Why T1:** Every MCP CI run since this was introduced has reported a false success. The governance claim "every MCP is registered" cannot be trusted.
- **Required actions:** Fix error propagation in the `crisol-register` CI job so failures exit non-zero.

### #98 — `ADR gate CI references non-existent tools/check_adr_gate.py`

- **Labels:** `bug`, `urgent`
- **Status:** Likely already resolved — `cornerstone adr-gate` CLI now exists and passes `--help`. Verify `services/graph-service/.github/workflows/ci.yml` is calling the CLI (not the script), then close.
- **Why T1:** If still broken, the ADR-First mandate is unenforced in that service — every "ADR-First" claim in AGENTS.md is theater for that CI path.

---

## Tier 2 — v1.x GA Blockers

*Source: FM-08 (#341) analysis of `proposed_architecture/README.md §7`.*
*Close #341 last, after all items below are resolved.*

### Architectural blockers

| # | Issue | Why it blocks GA |
|---|-------|-----------------|
| **#334** | `[pre-mortem FM-01] CornerStone Server has no deployment artifact` | L0 onboarding is unexecutable without a deployable artifact |
| **#335** | `[pre-mortem FM-02] Crisol RBAC fine-grained control unimplemented` | Ships a broken security promise — **re-scoped by ADR-0110:** RBAC is now Lodge's mandate; this issue tracks Lodge's per-workspace isolation implementation <!-- [skip-adr] scope update --> |
| **#336** | `[pre-mortem FM-03] Knowledge Bridge has no write serialization` | Concurrent agents corrupt the KDB; rare now, catastrophic as adoption grows |
| **#341** | `[pre-mortem FM-08] v1.x declared closed with load-bearing items open` | Meta-tracking issue — close after all v1.x items below are resolved |

### v1.x milestone cluster

| # | Issue | Note |
|---|-------|------|
| **#332** | `[v1.x] Sanitize Starters and Docs of Internal Branding` | Starters cannot ship with DeAcero-specific content in a multi-org framework |
| **#333** | `[v1.x] Modernize Build System: Migrate to Hatchling` | Required for v1.x build system standard |
| **#330** | `[v1.x] Set Gemini-2.0-Flash as Default Provider` | Current default is incorrect for v1.x |
| **#331** | `[v1.x] Generalize Branding: Rename 'deacero-design' to 'brand-design'` | Required for public v1.x generalization |
| **#100** | `chore: sanitize repo for public release` | Blocks any public sharing or partner demos |

---

## Tier 3 — Critical Risk Mitigation

*Pre-mortem failures that haven't fired yet. High consequence if they do. Address in v1.1 or in parallel with v1.x work.*

| # | Issue | Severity | Risk summary |
|---|-------|----------|-------------|
| **#337** | `FM-04: AgentGateway fork risks upstream drift and unpatched CVEs` | `critical` | **Re-scoped by ADR-0110:** crisol-gateway deprecated; Lodge absorbs MCP routing. If Lodge wraps AgentGateway, drift monitor goes in `deagentic/lodge`. If Lodge implements routing natively, #337 closes. Resolve during Lodge MCP domain implementation. <!-- [skip-adr] triage update --> |
| **#342** | `FM-09: No threat model (STRIDE/MITRE)` | `critical` | System handles OAuth, JWTs, shell execution — none threat-modeled; required for any compliance posture |
| **#338** | `FM-05: Eval gate measures self-consistency, not real-world effectiveness` | `critical` | Quality gate gives false confidence; skills could degrade with passing evals |
| **#339** | `FM-06: Gemini text-embedding-004 is a SPOF for KDB` | `critical` | Single model for all KDB embeddings — model deprecation kills the entire KDB with no fallback |
| **#346** | `FM-13: Device Flow manual branch exposes API Key on shared terminals` | `major` | Security risk on shared developer machines |
| **#343** | `FM-10: pre-commit gates require manual install — local quality gates are opt-in` | `major` | Local quality gates only run for devs who remember `pre-commit install` |
| **#383** | `[SonarQube][MAJOR] suppression comment syntax — check_mermaid.py:11` | `major` | Quick fix; batch with #382 |
| **#382** | `[SonarQube][MAJOR] suppression comment syntax — check_mermaid.py:34` | `major` | Quick fix; batch with #383 |
| **#387** | `security(lodge): threat model + webhook signature verification` | `major` | LODGE-specific instantiation of FM-09 (#342); blocks #386 |

---

## Tier 4 — Sprint Backlog

*Coherent workstreams — schedule as groups, not individual issues.*

### MCP tooling workstream (left-to-right dependency order)

<!-- [skip-adr] triage update — ADR-0110 closes #347, reframes #89/#90 target -->
> **Architecture change (ADR-0110, PR #454):** `cornerstone mcp register` now targets Lodge (`POST /api/v1/mcp/register`), not crisol-gateway. #89 and #90 must be re-spec'd against Lodge's API. #90 (crisol-register CI gate) is renamed — it should register with Lodge, not crisol-gateway. T3 #340 unblock condition unchanged.

| # | Issue |
|---|-------|
| ~~**#88**~~ | ~~`feat(mcp-starter): add mcp-catalog.yaml template + crisol_gateway_url vars`~~ | ✅ Closed — PR #422 (v0.71.0) |
| **#89** | `feat(cli): implement cornerstone mcp register — POST to Lodge /api/v1/mcp/register` ← **re-spec'd by ADR-0110** |
| **#90** | `feat(mcp-starter): add lodge-register CI gate to MCP starter ci.yml` ← **re-spec'd; unblocks T3 #340** |
| **#91** | `feat(telemetry): emit mcp.registered event on successful Lodge registration` |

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
<!-- [skip-adr] operational doc update — closing stale entries, linking ADR-0110 -->
| **#377** | `[Pipeline] POC: Cornerstone ↔ KDB/Keystone integration` | In progress; assigned |
| ~~**#369**~~ | ~~`feat: integrate sonarqube-mgmt skill from cornerstone-agents`~~ | ✅ Closed — ADR-0097, skill, and AGENTS.md row all in place |
| ~~**#344**~~ | ~~`FM-11: Telemetry is fire-and-forget with no buffer`~~ | ✅ Closed — re-filed in deagentic/lodge |
| **#345** | `FM-12: No starter upgrade contract` | `severity:major` — promote to T3 after MCP workstream |
| ~~**#347**~~ | ~~`FM-14: ADR-0063 couples MCP registration to Crisol implementation`~~ | ✅ Closed — resolved by ADR-0110 (PR #454) |
| **#323** | `feat(tests): improve coverage on feature/community-v1-beta branch` | Unassigned; low urgency |
| **#385** | `feat(lodge): bootstrap minimal LODGE service at services/lodge/` | Blocks #386; depends on #334 |
| **#386** | `feat(lodge): GitHub webhook receiver for issue triage` | Migrates GH Actions PoC (ADR-0101); depends on #385, #387 |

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
| **#384** | `[SonarQube][MINOR] subprocess call — check_mermaid.py:34` | Fix when already touching that file |
| **#348** | `FM-15: SPECIATE can generate PR spam on bulk skill upgrade` | `severity:minor` |
| **#349** | `FM-16: Learning protocol circuit breaker too aggressive` | `severity:minor` |
| **#350** | `FM-17: TLS chain completeness has no automated validation` | `severity:minor` |

---

## Issue count by tier

<!-- [skip-adr] count update — #347 closed by ADR-0110; #369/#344 stale cleanup -->
| Tier | Issues | Count |
|------|--------|-------|
| T1 — Act Today | *(clear)* | 0 |
| T2 — v1.x GA Blockers | #334, #335 (re-scoped→Lodge), #336, #341, #332, #333, #330, #331, #100 | 9 |
| T3 — Critical Risk Mitigation | #337 (re-scoped→Lodge), #342, #338, #339, #346, #343, #383, #382, #387 | 9 |
| T4 — Sprint Backlog | #89–91, #81–86, #377, #345, #323, #385, #386 | 15 |
| T5 — Exploratory / Minor | #66, #65, #79, #78, #93, #87, #384, #348, #349, #350 | 10 |
| **Total** | | **43** |
