# ADR-0085: Cornerstone v1 Community Architecture

## Status
Accepted

## Context

Cornerstone has evolved from a single-repo scaffolding tool into a distributed,
multi-repository framework for agentic software engineering. As of v1.x, the
system spans six OSS repositories under the `deagentic/` GitHub organisation,
plus a `keystone` submodule. This ADR records the architecture decisions that
define the **Community Edition** — the set of capabilities that any organisation
can adopt without deployer-specific configuration.

No prior ADR captured the full ecosystem topology. ADR-0025 (hexagonal
architecture), ADR-0029 (context routing), ADR-0038 (universal agent runtime),
ADR-0039 (TDD+BDD mandate), ADR-0063 (MCP registration), ADR-0083 (RTK),
and ADR-0084 (Mermaid gate) each bound an individual decision; this ADR ties
them into a coherent v1 picture and is the reference every subsequent ecosystem
ADR MUST cite.

## Decision

### 1. Repository topology

| Repository | Role | Canonical starter |
|---|---|---|
| `deagentic/cornerstone` | CLI (factory + runtime), starters, quality gates, telemetry client, observability service, CI/CD, ADRs | — (this repo) |
| `deagentic/cornerstone-agents` | Shared skill library — `common/`, `capabilities/<cap>/`, `integrations/<a+b>/` | `agents` |
| `deagentic/crisol-gateway` | OSS MCP gateway — Pomerium + AgentGateway + declarative catalog | `base` |
| `deagentic/crisol-mcp-github` | MCP backend: GitHub (`github-mcp-server` + `supergateway`) | `mcp` |
| `deagentic/crisol-context-mcp` | MCP backend: corporate knowledge context | `mcp` |
| `deagentic/crisol-bigquery-mcp` | MCP backend: BigQuery *(planned)* | `mcp` |
| `keystone/` *(submodule)* | Centralised KDB: `WikiPage` domain model, BM25+semantic search, MCP surface | `api` |

Each repository is normalised to the Cornerstone standard: strict CI/CD,
pre-commit hooks, ADR-first mandate, RTK, ≥ 90 % test coverage. Normalization
follows the Wave plan:

- **Wave 1** (parallel): `cornerstone-agents` + `crisol-gateway`
- **Wave 2** (parallel): `crisol-mcp-github` + `crisol-context-mcp` + `keystone`
- **Wave 3**: `crisol-bigquery-mcp`

### 2. Five-layer architecture (L0–L4)

The full architecture decomposes into five layers. Definitive diagrams live in
`proposed_architecture/`. Each layer and its canonical diagram files are:

| Layer | Name | Diagram(s) |
|---|---|---|
| L0 | Identity & Onboarding | `device_enrolement.mermaid`, `bootstrap.mermaid` |
| L1 | CLI Surface & Project Generation | `cli_dual_mode.mermaid`, `starter_inheritance.mermaid`, `skills_sync_eval_gate.mermaid` |
| L2 | Pipelines & Agent Workflows | `five_pipelines_overview.mermaid`, `archaeology_pipeline.mermaid`, `tdd_bdd_forward.mermaid` |
| L3 | Knowledge & Learning | `learning_protocol_kdb.mermaid` |
| L4 | Runtime Integration, Deployment & Observability | `mcp_gateway_pattern.mermaid`, `crisol_gateway.mermaid`, `gitops_deployment.mermaid`, `governance_gates.mermaid`, `telemetry_pipeline.mermaid` |

### 3. Eight starters

Every `cornerstone new <starter> <name>` call generates a project from one of
eight archetypes. All inherit the `common/` overlay (AGENTS.md, CLAUDE.md,
GEMINI.md, pre-commit, CI template, ADR index, telemetry client):

| Starter | Purpose |
|---|---|
| `base` | Discovery, modernisation, infrastructure orchestration |
| `cli` | Dual-mode CLI + MCP, hexagonal architecture (ADR-0025) |
| `mcp` | Pure MCP server, ports-and-adapters |
| `api` | FastAPI + PostgreSQL + Alembic migrations |
| `pipeline` | Kedro / dbt data pipeline |
| `archaeology` | Legacy reverse-engineering → BDD characterisation handoff |
| `agents` | Shared skill library (sparse-checkout source) |
| `rtk` | Rust Token Killer integration shim |

### 4. Five core pipelines

Every generated project is structured to run these five pipelines:

| Pipeline | Skills | Purpose |
|---|---|---|
| Archaeology | `software-archeologist`, `retro-engineer` | Understand legacy — execution graph, API inventory, BDD specs |
| Docs | `adr-writer`, `decision-logger`, `learning-protocol` | Document decisions, extract business rules, persist knowledge |
| Architecture | `architect`, `bdd-writer`, `code-reviewer` | Design target architecture, write ADRs, review code |
| Re-implementation | `tool-writer`, `database-expert`, `gitops-expert` | Implement modern solution with full traceability |
| TDD+BDD | `tech-lead`, `tdd-developer`, `qa-validator`, `bdd-writer`, `code-reviewer` | Story intake → BDD → Red→Green→Refactor → QA validation |

### 5. ADR-first branch workflow

The `adr-gate` (pre-commit + CI) has historically been gamed by agents that
write the ADR and the code in the same commit. This ADR mandates a stricter
workflow enforced structurally:

**Permanent `adrs` branch per repository** — a long-lived ledger branch where
ADRs are committed *before* any feature branch is created. The branch never
merges into `main` or `staging`; it accumulates only ADR documents.

**Workflow:**

1. Write ADR in `docs/adr/ADR-NNNN-<slug>.md` and commit it to `adrs`.
2. Push `adrs` to remote.
3. Create `feature/ADR-NNNN-<slug>` from the base branch.
4. Implement the work.
5. PR `feature/…` → `staging`.
6. Hotfixes: `hotfix/ADR-NNNN-<slug>` → `staging` directly.

**Gate change**: `_has_pending_adr()` in `tools/adr_gate.py` is changed from
checking working-tree file presence to checking
`git log adrs -- docs/adr/<slug>.md` for a committed ADR on the `adrs` branch.
`adrs` is added to `_EXEMPT_BRANCH_PREFIXES` so the gate does not block ADR
commits themselves.

The `enforce_gitflow.py` and `cornerstone/runtime/gitflow.py` tools are updated
in lockstep (ADR-0050 parity) to recognise `adrs` as a valid source branch.

### 6. Community edition constraints

All content published in `deagentic/` repositories is Community Edition:

- **Named OSS products** (Cornerstone, Crisol, AgentGateway, Pomerium,
  github-mcp-server, supergateway, Keystone) appear by name.
- **Deployer-specific identifiers** (host names, project IDs, IdP tenant IDs,
  group email prefixes) appear only as `<placeholders>`.
- A residue audit (`grep -in -E "deacero|@deacero\.com|sbn-test"`) MUST
  return zero hits before any push to a public branch.

### 7. Agent provider neutrality

Cornerstone ships provider-agnostic: the `common/` overlay writes both
`.claude/` and `.gemini/` configurations simultaneously. Provider selection
is controlled by the `CORNERSTONE_AGENT_PROVIDER` environment variable, not
by architectural choice. This means the ecosystem is fully compatible with
Claude, Gemini, or any future provider that implements the agent runtime spec.

### 8. Semantic versioning

Cornerstone follows SemVer. Every PR to `staging` that merges code MUST be
accompanied by a version bump commit generated by `bump_version.py`. Starting
at v0.55.0, ecosystem repository normalisation increments the **minor** version;
individual ADR-driven features remain **patch** increments until the v1.0.0
GA milestone.

## Consequences

**Positive:**
- Single canonical reference for all ecosystem topology decisions.
- ADR-first mandate is now structurally enforced (not honour-system).
- Community Edition constraint is an explicit, auditable rule.
- Agent provider neutrality prevents future lock-in.
- Wave plan gives teams a phased, parallel migration path with clear
  dependency ordering.

**Negative:**
- The `adrs` branch adds workflow overhead: agents must check out `adrs`,
  commit the ADR, push, then create the feature branch.
- Existing feature branches in progress do not retroactively satisfy the new
  gate — teams must commit their in-flight ADRs to `adrs` before the gate
  lands in CI.
- Residue audits add a review step for every community-edition PR.

## Related ADRs

- ADR-0025 — Hexagonal architecture for CLI starter
- ADR-0029 — Context routing (AGENTS.md hierarchy)
- ADR-0038 — Universal agent runtime rules
- ADR-0039 — TDD+BDD mandate
- ADR-0050 — Gitflow parity between tools and runtime
- ADR-0063 — MCP registration protocol with crisol-gateway
- ADR-0083 — Mandatory RTK
- ADR-0084 — Mermaid check standard
