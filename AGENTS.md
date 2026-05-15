# AGENTS.md — Cornerstone (Core CLI)
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Automatic Initialization (Agentic Bootstrapping)

**CRITICAL: UPON FIRST ENTERING THIS REPOSITORY**, you MUST autonomously verify if the environment is initialized. Check if the `.venv` directory exists in the project root. If it does NOT exist, you MUST run the following commands immediately before proceeding with the user's request:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

## 2. Project Mandate
* **Repository:** `github.com/deagentic/cornerstone`
* **Description:** Cornerstone — the Open Governance & Modernization Framework for Agentic Software Engineering.
* **Core Objective:** Evolve and maintain the Cornerstone framework, CLI, and universal modernization archetypes.

## 3. Universal Rules
- **ADR-First:** Write an ADR before changing any core logic or template structure. CI enforces this.
- **Dogfooding:** Use `PYTHONPATH=. python3 -m cornerstone.cli` to test CLI changes locally before committing.
- **Quality Gate:** Every starter MUST have 100% test coverage and pass the live generation test.

### Dev Commands
```bash
pytest tests/ --cov=cornerstone --cov-report=xml   # full suite
pytest tests/test_cli.py::test_name -v              # single test
pytest tests/ -m slow                               # subprocess-heavy tests (skipped by default)
ruff check cornerstone/ tools/ tests/               # lint
mkdocs build --strict                               # docs (strict catches broken links)
```

## 4. Context Routing (ADR-0029)

### Domains & Capabilities
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `cornerstone/`             | READ `.agents/AGENTS.cli.md`               |
| `services/`                | READ `.agents/AGENTS.server.md`            |
| Legacy code / Discovery    | READ `.agents/AGENTS.archaeology.md`       |

### Common Skills
| Task / Context                        | Use Agent Skill                             |
|---------------------------------------|---------------------------------------------|
| Architecture & System Design          | `architect`                                 |
| Writing ADRs (`docs/adr/`)            | `adr-writer`                                |
| Documenting Technical Decisions       | `decision-logger`                           |
| Code Review & Tests (`tests/`)        | `code-reviewer`                             |
| Characterization Testing              | `characterization-tester`                   |
| Writing BDD Specs                     | `bdd-writer`                                |
| Refactoring & Complexity              | `refactor-complexity`                       |
| Writing Documentation                 | `technical-writer`                          |
| Security Reviews                      | `security-expert`                           |
| CI/CD & Infrastructure                | `gitops-expert`                             |
| Custom Tool Creation (`tools/`)       | `tool-writer`                               |
| Instrumentation & Telemetry           | `telemetry`                                 |
| Learning & Pattern Sharing            | `learning-protocol`                         |
| Creating & Updating Skills            | `skill-creator` (Built-in)                  |
| Complex feature development           | `sparc-methodology`                         |
| Multi-agent coordination / anti-drift | `swarm-anti-drift`                          |
| CLI command / flag / UX design        | `cli-ux-expert`                             |
| PyPI packaging, entry points, release | `distribution-expert`                       |
| DB schema, migrations, queries        | `database-expert`                           |
| Reverse-engineer legacy code          | `software-archeologist`                     |
| BDD characterization of legacy        | `characterization-tester`                   |
| brand-design                          | UI generation, brand prototypes             | `brand-design`                            |

## 5. Universal Agent Runtime Rules (ADR-0038)

These rules apply to **every agent, every session**.

### Memory-First Mandate
1. **Before starting any task:** `retrieve_memory(query="<task keywords>")` — score ≥ 0.7 means reuse the pattern.
2. **After completing any significant task:** `store_memory(key="<pattern>", namespace="patterns")` — never let learnings die with the session.

### 3-Tier Model Routing
Route to the cheapest model capable of the task:

| Tier | Handler | Use When |
|------|---------|----------|
| **1 — Trivial** | Direct Edit/Bash (no LLM call) | Format, rename, 1-liner, import fix |
| **2 — Simple** | Haiku | Isolated function, known pattern, complexity < 30% |
| **3 — Complex** | Sonnet / Opus | Architecture, security, cross-module reasoning |

### Concurrency Mandate
One message = ALL related independent operations. Batch all parallel agent spawns, file reads, memory operations, and terminal commands into a single message. Never block on one operation before starting another if they are independent.

### Anti-Drift Rule
When 2+ agents work in parallel: use `swarm-anti-drift` skill. Checkpoint every 10 sub-tasks. Max 6 concurrent agents.

## 6. ADR-First Branch Workflow (ADR-0085)

The `adrs` branch is a **permanent ledger** — it never merges into `main` or
`staging`. All ADRs are committed there first, before any feature branch is created.

**Mandatory workflow for every code change:**
1. `git checkout adrs` — switch to the ledger branch
2. Write `docs/adr/ADR-NNNN-<slug>.md` (next number from `docs/adr/index.md`)
3. `git add docs/adr/ADR-NNNN-<slug>.md && git commit && git push origin adrs`
4. `git checkout -b feature/ADR-NNNN-<slug> <base-branch>` — name MUST include ADR ID
5. Implement the change, push, open PR to `staging`

**Hotfixes:** `hotfix/ADR-NNNN-<slug>` → `staging` directly (hotfix/ is gate-exempt).

**Gate:** `tools/adr_gate.py` checks `git log adrs -- docs/adr/`.
A working-tree ADR (staged but not committed to `adrs`) is **not** sufficient.

## 7. Repository Map — dónde vive cada componente

Antes de crear o modificar cualquier artefacto, verifica que estás en el repositorio correcto.
**Crear un componente en el repo equivocado es un error de arquitectura, no un error de código.**

| Repositorio | Contenido canónico |
|---|---|
| `deagentic/cornerstone` ← **este repo** | CLI (factory + runtime), starters (`cornerstone/data/starters/`), quality gates (`tools/`), cliente telemetría (`.telemetry/`), receptor telemetría (`services/observability/`), CI/CD, ADRs |
| `deagentic/cornerstone-agents` | Biblioteca de skills — `common/`, `capabilities/<cap>/`, `integrations/<a+b>/`. Solo aquí viven los skills que `cornerstone sync` distribuye |
| `deagentic/crisol-gateway` | Gateway MCP OSS: Pomerium + AgentGateway + `catalog/<nombre>-mcp.yaml` |
| `deagentic/crisol-mcp-github` | Backend MCP GitHub (`github-mcp-server` + `supergateway`) |
| `deagentic/crisol-context-mcp` | Backend MCP de contexto corporativo |
| `deagentic/crisol-bigquery-mcp` | Backend MCP BigQuery *(planned)* |
| `keystone/` *(submodule)* | KDB centralizada: dominio `WikiPage`, search engine BM25+semántico, adaptadores, surface MCP |
| `<org>/<nombre>` *(repos generados)* | Proyectos creados con `cornerstone new` — **territorio del cliente, fuera de la jurisdicción de Cornerstone** |

Diagramas Mermaid completos: `proposed_architecture/` (14 diagramas, L0–L4).

## 8. DEDUPLICATION MANDATE
Consult `AGENTS.md` and `docs/index.md` before adding tools. Reuse capabilities from the shared brain (`deagentic/cornerstone-agents`).
