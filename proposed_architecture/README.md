# Proposed Architecture — Cornerstone v1.x (Community Edition)

> **Status:** Set closed (initial batch). Ready for review and promotion to `docs/general_architecture.md` + MkDocs nav.

## 1. Purpose

This folder collects the **definitive set of diagrams** that, together, describe **every tool, procedure and usage pattern** of the Cornerstone framework as it will ship in version **1.x community edition**.

The contract is:

- **Completeness** — a new contributor should be able to read this folder end-to-end and understand *every* moving part of the system (CLI, starters, skills, MCPs, gateway, telemetry, governance, deployment).
- **Genericity** — diagrams describe community-edition material only. Named OSS products (e.g. **Crisol**, the OSS MCP gateway) appear by name. **Deployer-specific** identifiers (host names, group prefixes, project IDs, IdP tenant IDs) are kept as `<placeholders>` so any org can deploy the stack. Private deployment specifics, if ever needed in writing, live in `docs/internal/` (org-only) and are out of scope here.
- **Tool/procedure-grounded** — every node names a real artifact (file, command, agent, ADR). No abstract "service" boxes without a referent.
- **ADR-anchored** — every non-trivial decision in the diagrams links back to its ADR in `docs/adr/`.

## 2. Diagram catalog

### 2.1 Layers (mental model)

The diagrams compose into five layers, top-down:

```
┌────────────────────────────────────────────────────────────────────────┐
│  L0 — Identity & Onboarding                                            │
│       device_enrolement · bootstrap · lodge                            │
├────────────────────────────────────────────────────────────────────────┤
│  L1 — CLI Surface & Project Generation                                 │
│       cli_dual_mode · starter_inheritance · skills_sync_eval_gate      │
├────────────────────────────────────────────────────────────────────────┤
│  L2 — Pipelines & Agent Workflows                                      │
│       five_pipelines_overview · archaeology_pipeline · tdd_bdd_forward │
├────────────────────────────────────────────────────────────────────────┤
│  L3 — Knowledge & Learning                                             │
│       learning_protocol_kdb                                            │
├────────────────────────────────────────────────────────────────────────┤
│  L4 — Runtime Integration, Deployment & Observability                  │
│       mcp_gateway_pattern · crisol_gateway · gitops_deployment ·       │
│       governance_gates · telemetry_pipeline                            │
└────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Diagrams (initial set — all closed)

| # | File | Layer | Question it answers |
|---|---|---|---|
| 1 | [`device_enrolement.mermaid`](device_enrolement.mermaid) | L0 | How does a user authenticate the local CLI against a Cornerstone server? |
| 2 | [`bootstrap.mermaid`](bootstrap.mermaid) | L0–L1 | What happens end-to-end when a user runs `cornerstone new <starter> <name>`? |
| 3 | [`cli_dual_mode.mermaid`](cli_dual_mode.mermaid) | L1 | What does `cornerstone` do in **Factory** mode (`new`, `starters`, `mcp`) vs **Runtime** mode (`sync`, `doctor`, `status`, `emit-event`, `adopt`, `eval`, `flow`, `adr`, gates, …)? |
| 4 | [`starter_inheritance.mermaid`](starter_inheritance.mermaid) | L1 | How does the `common/` overlay compose with each archetype (`base`/`cli`/`api`/`mcp`/`pipeline`/`archaeology`/`agents`/`rtk`), and what does `post_gen_project.py` write? |
| 5 | [`skills_sync_eval_gate.mermaid`](skills_sync_eval_gate.mermaid) | L1 | How does `cornerstone sync` pull capability skills via sparse-checkout, and when does the eval gate ACCEPT / REJECT / SPECIATE? |
| 6 | [`five_pipelines_overview.mermaid`](five_pipelines_overview.mermaid) | L2 | How do the 5 core pipelines (Archaeology, Docs, Architecture, Re-implementation, TDD+BDD) connect through the **knowledge bridge**? |
| 7 | [`archaeology_pipeline.mermaid`](archaeology_pipeline.mermaid) | L2 | How is a legacy system reverse-engineered into characterised behavior? |
| 8 | [`tdd_bdd_forward.mermaid`](tdd_bdd_forward.mermaid) | L2 | What is the forward-engineering flow `tech-lead → tdd-developer → code-reviewer → qa-validator`, and how does it consume archaeology's `.feature` files? |
| 9 | [`learning_protocol_kdb.mermaid`](learning_protocol_kdb.mermaid) | L3 | How does new knowledge get captured, deduplicated and re-used across sessions and projects? |
| 10 | [`mcp_gateway_pattern.mermaid`](mcp_gateway_pattern.mermaid) | L4 | How do generated MCP servers get securely exposed to AI clients through an OAuth-fronted gateway? *(abstract, vendor-neutral)* |
| 11 | [`crisol_gateway.mermaid`](crisol_gateway.mermaid) | L4 | How does the **Crisol** OSS gateway implement that pattern (Pomerium + AgentGateway + `crisol-mcp-*` backends)? |
| 12 | [`gitops_deployment.mermaid`](gitops_deployment.mermaid) | L4 | How does a new service get **infrastructure provisioned**, **deployed to staging**, **promoted to production**, and how do **hotfixes** flow? |
| 13 | [`governance_gates.mermaid`](governance_gates.mermaid) | L4 | What **quality gates** fire on which Git events (pre-commit, pre-push, CI jobs, SonarQube on `main`)? |
| 14 | [`telemetry_pipeline.mermaid`](telemetry_pipeline.mermaid) | L4 | How does an agent invocation flow `@skill_span` / `@tool_span` → JSONB events → observability backend, and what happens when `AGENTIC_TELEMETRY_URL` is unset? |
| 15 | [`lodge.mermaid`](lodge.mermaid) | L0 | What is Lodge's internal architecture (6 domains, endpoints, data model, outbound integrations)? *(ADR-0089 named-OSS-impl of bootstrap.mermaid)* |

<!-- [skip-adr] governed by ADR-0089 — lodge.mermaid is the named-OSS-impl of the L0 bootstrap server -->

> The set is **closed** for v1.x. Adding a new diagram requires either (a) a new layer, or (b) a justified split of an existing diagram. Don't grow the set casually — each diagram is a maintenance commitment.

### 2.3 Pattern + named-OSS-impl pairs

A recurring documentation idiom in this set: **one diagram describes an abstract pattern, a sibling diagram names the OSS implementation that ships with Cornerstone.** This separates "what the system needs" from "what we ship to satisfy it".

<!-- [skip-adr] governed by ADR-0089 — lodge.mermaid is the L0 named-OSS-impl pair -->
| Layer | Pattern (abstract) | Named OSS impl |
|---|---|---|
| L0 — Bootstrap server | `bootstrap.mermaid` | `lodge.mermaid` |
| L4 — MCP gateway | `mcp_gateway_pattern.mermaid` | `crisol_gateway.mermaid` |

Future pairs that should follow the same idiom once their abstractions stabilize (see §7):

| Layer | Pattern (abstract) | Named OSS impl |
|---|---|---|
| L1 — Agent provider | `agent_provider_pattern.mermaid` | `claude_provider.mermaid` · `gemini_provider.mermaid` |
| L3 — KDB | `kdb_pattern.mermaid` | `keystone_kdb.mermaid` |
| L4 — Telemetry receiver | `telemetry_receiver_pattern.mermaid` | `observability_service.mermaid` |

## 3. Diagram conventions

### 3.1 File naming

- **One topic per file**, lowercase snake-case, `.mermaid` extension.
- Filenames are stable once published. New diagrams get new names; old ones stay.
- The pattern + impl idiom uses parallel names — `<topic>_pattern.mermaid` for the abstract, `<impl_name>.mermaid` for the named OSS implementation.

### 3.2 Style classes (shared palette)

All flowcharts use the same `classDef` palette so visual semantics stay consistent:

| Class | Fill | Meaning |
|---|---|---|
| `agent` / `caller` / `dev` | dark blue (`#0d3b6e`) | Skill / agent / orchestrator / human entry point |
| `artifact` / `mcp_be` | dark green (`#0a3d2b`) | File, document, or backend component |
| `decision` | dark amber (`#4a2a00`) | Branching gate (rhombus) |
| `external` / `prod` / `ok` | bright green (`#0a4d20`) | Success / "verified" terminal / live environment |
| `conflict` / `block` / `reject` | dark red (`#5c1500` / `#3d0d00`) | Failure / "needs human" terminal |
| `neutral` / `future` | grey-blue (`#2a2a3a`) | Skipped / informational / planned |
| `iac` / `hotfix` / `warn` | amber-on-dark | Risky path / requires attention |
| `noop` | grey + dashed border | Opt-in feature that is silent if unconfigured |

Solid arrows = canonical happy path. **Dashed arrows = conditional / cross-cutting / fallback / annotation.**

Sequence diagrams use Mermaid defaults plus `autonumber`.

### 3.3 Generic identifiers

- **Named OSS products** (Cornerstone itself, Crisol, supergateway, AgentGateway, github-mcp-server, Pomerium, …) appear **by name** — they are public, versioned components.
- **Deployer-specific identifiers** (host names, group prefixes, project IDs, IdP tenant IDs) appear as `<placeholders>` only — e.g. `mcp.<org-domain>`, `<org>-<resource>-<role>`, `<org>-mcp-prj-prod`, `hd=<org-domain>`.
- **Vendor-portable choices** (auth proxy, IdP, image registry, IaC tool, alerting) are listed as enumerations — e.g. `(Pomerium · Oathkeeper · oauth2-proxy · Authelia)`. The diagram doesn't decide the deployer's choice; it names the slot.
- No file in this folder names a private deployment of any of these components.

### 3.4 ADR anchoring

When a diagram node maps to a binding decision, annotate it inline:

```
WRAP_GH["crisol-mcp-github · ADR-0063"]
```

Keep the ADR label as short as possible — readers cross-reference `docs/adr/` for the full text.

### 3.5 Product-vs-deployment litmus test

When adding a node, ask: **is this a product, or a deployment choice?** A product gets named. A deployment choice gets a placeholder.

| Example | Verdict |
|---|---|
| Pomerium | product — name it |
| Cloud Run | product — name it |
| `mcp.deacero.com` | deployment — placeholder it (`mcp.<org-domain>`) |
| `crisol-mcp-acceso` group | deployment — placeholder it (`<org>-mcp-acceso`) |
| `dea-crisol-prj-prod` | deployment — placeholder it (`<org>-mcp-prj-prod`) |

## 4. Workflow

1. **Edit / add a diagram** here in `proposed_architecture/`. The folder is the draft staging area.
2. **Cross-link** new nodes to existing diagrams via the catalog above (don't duplicate nodes between diagrams; refer by file name).
3. **Run the residue audit** before committing:
   ```bash
   grep -in -E "deacero|cowork|dea-[a-z]|hd=[a-z]" proposed_architecture/*.mermaid
   ```
   (Must return zero hits. `crisol` and `deagentic` are allowed — they are OSS product / publisher names.)
4. **Promotion**: once reviewed, copy diagrams into `docs/architecture/`, add them to `mkdocs.yml` nav, and re-sync `ARCHITECTURE.md` / `docs/general_architecture.md`.

## 5. What this folder is NOT

- Not a private/internal-deployment doc. Deployer-specific details (hosts, group prefixes, project IDs, IdP tenant IDs) live in `docs/internal/` (org-only) whenever they need to be written down — out of scope for the community edition. The OSS products themselves (Crisol, Cornerstone, …) are documented here by name.
- Not a tutorial. Tutorials live in `docs/getting_started.md` and `docs/cli_reference.md`.
- Not an ADR. Binding decisions still go in `docs/adr/` and the diagrams *reference* them.

## 6. Related sources

- `AGENTS.md` — agent runtime rules (Memory-First, 3-Tier Routing, Concurrency, Anti-Drift).
- `ARCHITECTURE.md` — current synthesis (will be re-synced once diagrams are promoted).
- `docs/general_architecture.md` — MkDocs-published architecture page.
- `docs/adr/` — binding decisions referenced by every diagram.
- `cornerstone/cli.py` + `cornerstone/runtime/` + `cornerstone/factory/` — code-of-truth for L1.
- `cornerstone/data/starters/` — code-of-truth for the starter system.
- `.agents/skills/` — code-of-truth for the agent ecosystem.
- `services/observability/` — code-of-truth for telemetry receiver.

## 7. Improvements proposed (next iterations)

Items here are **not** part of v1.x. They are improvements the diagrams surfaced and that the project should prioritize once v1.x is shipped.

1. **Materialize the missing pattern + impl pairs** (table in §2.3):
   - `agent_provider_pattern` + Claude / Gemini impl diagrams — currently the diagrams mention provider dispatch ad-hoc; centralize it.
   - `kdb_pattern` + `keystone_kdb` — Keystone is OSS, deserves an explicit impl diagram parallel to `crisol_gateway`.
   - `telemetry_receiver_pattern` + `observability_service` — same idiom for the FastAPI receiver.

2. **Open a successor ADR for MCP catalog + registration** — ADR-0063 ("MCP Registration Protocol with crisol-gateway") couples the binding decision to one impl name. ADRs are immutable, so the fix is a **new ADR** with these properties:
   - Title: e.g. `ADR-NNNN: MCP Catalog and Registration Protocol (community)`.
   - Status: `Accepted`, `Supersedes: ADR-0063`.
   - Content: re-states the registration protocol in deployer-agnostic terms (manifest schema, security audit gate, idempotent PR flow, telemetry events), and references `crisol_gateway.mermaid` only as the **named OSS impl**.
   - Cross-references: update `crisol_gateway.mermaid` and any other diagram nodes that read `ADR-0063` to read `ADR-NNNN` (with `ADR-0063` kept as a historical pointer inside the new ADR's text).
   - Ownership: tagged for the platform / Crisol team — same group that owns the gateway repo.

3. **Extract a `governance_matrix.md`** companion to `governance_gates.mermaid` — a single table showing **gate × event × source-of-truth × bypass-mechanism**. Helps users plan how to migrate an existing project into Cornerstone governance incrementally.

4. **First-class `infra/` directory in starters** — `gitops_deployment.mermaid` assumes services own their IaC. Wiring a real `infra/` folder into each starter (with placeholders for Terraform / Pulumi / Argo / Helm) closes the loop between scaffolding and the deployment diagram.

5. **Image promotion contract** — codify the "retag, don't rebuild" rule from `gitops_deployment.mermaid` step ⑥ as an ADR. Without it, future contributors will rebuild on promotion (drift risk).

6. **Hotfix back-merge automation** — `gitops_deployment.mermaid` step ⑦ relies on humans remembering to back-merge `main → staging`. A scheduled CI job that opens this PR automatically removes the failure mode.

7. **Sonar gate parity in PR CI** — `governance_gates.mermaid` shows the SonarQube *quality gate* only in `build.yml` (push to main). Adding the gate to PR CI catches issues earlier (cheaper to fix in the PR than after merge).

8. **Public-safety scan as default-on hook for community starters** — the gate is wired via `.pre-commit-config.yaml`, but a fresh clone needs `pre-commit install` to be useful. Document it as part of the `cornerstone init` step.

9. **OpenTelemetry export by default in org mode** — `.telemetry/otel.py` exists; the deployment-mode subgraph in `telemetry_pipeline.mermaid` should flip from "opt-in" to "default-on with one env var" for org deployments.

10. **`cornerstone doctor` checks every diagram's invariants** — for each diagram, identify the 2-3 facts that must remain true (e.g. `.cornerstone` exists, `.mcp.json` references the runtime MCP, IaC `infra/` matches). Make `doctor` verify them. Diagrams become executable contracts.
