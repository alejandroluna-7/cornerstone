# ADR-02-001: Cornerstone Unified Architecture & Source of Truth

## 1. Context and Problem Statement

Over its lifecycle, the Cornerstone agentic infrastructure has evolved through 52 independent Architecture Decision Records (ADRs). While these records capture the "why" of individual decisions, the lack of a centralized, unified technical blueprint creates friction for debugging, onboarding, and implementing cross-cutting features.

Cornerstone is the foundational agentic infrastructure scaffolding for the DeAcero group. It accelerates technical modernization through generative AI while standardizing software quality. It is simultaneously a **governance framework** (enforcing CI/CD quality gates) and an **agentic toolkit** (infrastructure enabling multi-agent collaboration).

We need a single, authoritative document that captures the actual implementation, the underlying architectural philosophy, and all operational details required to maintain, debug, and extend Cornerstone.

## 2. Decision Outcome

This document (`ADR-02-001`) is established as the definitive source of truth for the Cornerstone architecture. It synthesizes the system's runtime behavior, repository structure, agentic pipelines, and governance mechanisms.

The overarching philosophy driving this architecture is **Governance Delivery**: opt-in governance is not governance. Every generated project must enforce the organization's quality, security, and architectural standards from commit zero. Agents are not exempt from these rules; the system is designed to govern both human and AI-generated code.

---

## 3. System Ecosystem & Position

Cornerstone bridges DeAcero's Legacy Systems (250+ SQL Server instances, 65 C#/.NET applications) to the Modern Platform on GCP (BigQuery, dbt, AlloyDB, Cloud Composer).

```mermaid
graph TB
    subgraph deacero["Plataforma de Datos y Analítica — DeAcero"]
        direction TB
        subgraph legacy["Sistemas Legacy"]
            SQL["Cientos de instancias SQL Server"]
            APPS["Decenas de sistemas\nMillones de líneas C#/VB.NET"]
            BB["Cientos de repos Bitbucket\nDecenas de proyectos"]
        end

        subgraph modern["Plataforma Moderna (GCP)"]
            BQ["BigQuery\nDWH central"]
            DBT["dbt\nSilver/Gold"]
            ALDB["AlloyDB ODS\nHundreds of tables"]
            COMP["Cloud Composer 2\nOrquestación"]
        end

        subgraph agents["Capa Agentic (F3 target)"]
            CS["⬡ Cornerstone\nScaffold + Skills + Telemetría"]
            SQUIT_SVC["SQUIT MCP\nMillions of SQL objects"]
            OBS["Observability Service\nFastAPI + PostgreSQL"]
        end
    end

    legacy -->|Archaeology Pipeline| CS
    CS -->|modernización guiada| modern
    CS -->|telemetría de agentes| OBS
    CS -->|búsqueda semántica| SQUIT_SVC
```

---

## 4. Component Architecture Deep Dive

### 4.1 Dual-Mode CLI (`cornerstone/cli.py`)
Cornerstone operates as a pip-installable CLI rather than just a standalone recipe template (ADR-0025).
- **Factory Mode**: Used to scaffold new projects via `cornerstone new`. It invokes a template engine (hiding Cookiecutter internally).
- **Runtime Mode**: Exposed inside generated projects to handle health checks (`status`, `doctor`), agent tools (`sync`), and telemetry (`emit-event`).

### 4.2 Starters System (`cornerstone/data/starters/`)
Project generation is driven by a template inheritance model (ADR-0035, ADR-0040).
- **Available Archetypes**: `base`, `cli`, `api`, `mcp`, `pipeline`, `archaeology`, and `agents`.
- **Inheritance**: The `common/` mixin is overlaid onto the specific archetype to prevent configuration drift across shared infrastructure (e.g., telemetry, tools).
- **Hook Injection**: `hooks/post_gen_project.py` writes the `.cornerstone` marker, patches placeholders, and generates the `.mcp.json` to connect the agent with the Runtime MCP.

### 4.3 Hexagonal Architecture Standard
All generated code must adhere to a strict hexagonal directory layout (ADR-0013):
- `domain/`: Pure business logic; no framework dependencies.
- `ports/`: Interfaces/contracts for external interactions.
- `adapters/`: Concrete implementations (e.g., MCP servers, API endpoints, database clients).
*Why:* As projects expose logic via Model Context Protocol (MCP), domain logic must be completely isolated from the delivery mechanism for testability.

### 4.4 Multi-Platform Agent Context (`AGENTS.md`)
A unified prompt architecture prevents context drift across different LLM platforms.
- `CLAUDE.md`, `GEMINI.md`, and `.cursorrules` are thin wrappers that all delegate to `AGENTS.md` as the single source of truth.
- The context router dynamically loads capability-specific fragments (e.g., `.agents/AGENTS.server.md`).

---

## 5. Agentic Infrastructure & Evolution

### 5.1 Skills as Executable Source Code (`cornerstone-agents`)
Cornerstone treats `.agents/skills/**/*.md` files as executable prompt logic with strict behavioral contracts (ADR-0021). Changing a skill alters agent behavior and therefore requires an ADR and semantic versioning.
- **Taxonomy (3-layer)**: `common/` (always included), `capabilities/` (e.g., archaeology, server, frontend), and `integrations/`.
- **Skill Anatomy**:
  - `SKILL.md`: Implementation instructions.
  - `soul.md`: Specification and invariant rules (requires an ADR to change).
  - `evals/evals.json`: Contract and test cases.

### 5.2 Synchronization & Git Sparse-Checkout
Skills live in a shared repository (`deagentic/cornerstone-agents`). Projects declare capabilities in their `.cornerstone` file (e.g., `["server", "archaeology"]`).
- `cornerstone sync` uses Git sparse-checkout to pull only the relevant capabilities and integrations into the local `.agents/skills/` directory (ADR-0031).

### 5.3 Skill Speciation & The Eval Gate (ADR-0030)
When syncing skills, `cornerstone/runtime/eval_gate.py` runs tests to prevent regressions:

```mermaid
sequenceDiagram
    participant A as Agente / MCP startup
    participant S as cornerstone sync
    participant G as eval_gate.py

    A->>S: cornerstone sync
    S->>G: run_eval_gate(skill, old_version, new_version)
    alt nuevo gana en todos los evals
        G-->>S: ACCEPT → overwrite local
    else nuevo viola soul.md o regresa en evals
        G-->>S: REJECT → restaurar versión anterior
    else nuevo tiene behaviors nuevos pero falla evals viejos
        G->>G: cornerstone new agent --eval-only
        G-->>S: SPECIATE → crear dos sub-agentes especializados
    end
```
*Why:* Speciation prevents a generalist skill from degrading over time. Instead of forcing a compromise, it branches into specialized sub-agents.

### 5.4 Swarm Anti-Drift (Ruflo Integration)
Integrated patterns from Ruflo (ADR-0038) orchestrate multi-agent sessions without diverging context:
- **Agent Booster**: Local AST-based transforms for trivial edits to save tokens.
- **SPARC Methodology**: Specification → Pseudocode → Architecture → Refinement → Completion.

---

## 6. The 5 Core Pipelines & The Knowledge Bridge

Cornerstone standardizes the workflow into 5 sequential pipelines:

1. **Archaeology**: `software-archeologist` and `retro-engineer` analyze legacy code using `squit_client` to produce dependency graphs and BDD stubs.
2. **Docs**: `adr-writer` and `decision-logger` formalize decisions into MADR formatted ADRs.
3. **Architecture**: The `architect` and `code-reviewer` establish structural designs.
4. **Re-implementation**: Specialized skills (`tool-writer`, `database-expert`) build the modernized code (dbt, Kedro).
5. **TDD+BDD**: The forward-engineering pipeline. `tech-lead` acts as the mandatory intake gate, and `tdd-developer` enforces a Red→Green→Refactor cycle (ADR-0039).

### The Knowledge Bridge
The handoff between the Legacy state and the Modern state is strictly governed by the `learning-protocol` skill:
- **`.feature` files**: Produced by archaeology (bdd-writer) → Consumed by forward-TDD (tdd-developer).
- **`glossary.md` / `data-models.md`**: Shared across all teams via the `docs/knowledge/` directory.

---

## 7. Governance, Telemetry & Security

### 7.1 Governance by Template
Templates are the authoritative delivery vehicle for the full governance stack (ADR-0049).
- **CI/CD Pipeline (`ci.yml`)**: Enforces the ADR gate (`check_adr_gate.py`), Atomic Commits (`check_atomic_commit.py`), and Gitflow branching strategies natively using CLI subcommands.

### 7.2 Centralized Observability & Telemetry
A central FastAPI + PostgreSQL service at `<VPS_IP>:8000` ingests telemetry.
- **JSONB Schema**: A single `events` table accommodates 6 core event types: `project.generated`, `skill.invoked`, `tool.executed`, `ci.run`, `knowledge.created`, `knowledge.used` (ADR-0002).
- **SDK (`.telemetry/`)**: Python decorators (`@skill_span`, `@tool_span`) emit data.
- **Opt-In Mandate**: Activated exclusively via the `AGENTIC_TELEMETRY_URL` environment variable. If unconfigured, it fails silently to prevent breaking isolated CI pipelines (ADR-0003).

### 7.3 Quality Gates & SonarQube
All generated projects feed six distinct reports (bandit, flake8, mypy, pylint, ruff, pytest-cov) into a self-hosted SonarQube quality gate (ADR-0027, ADR-0051) for holistic tracking of security hotspots and code smells.

### 7.4 Security Architecture
- **Environment Scaffold**: Secrets (e.g., `SQUIT_API_KEY`) are scaffolded into an empty `.env` file at generation time to prevent hardcoding (OWASP A02 / ADR-0006).
- **MCP Security**: The `mcp-security-auditor` skill protects against unique Model Context Protocol attack vectors, like prompt injections via tool descriptions (ADR-0042).

---

## 8. Development & Debugging Guide

When operating on the Cornerstone framework itself, agents and developers must adhere to the following mapping:

### Codebase Map
- **CLI Commands**: Defined in `cornerstone/cli.py` and implemented in `cornerstone/runtime/` (e.g., `doctor.py`, `sync.py`, `status.py`).
- **Templates**: Located in `cornerstone/data/starters/`. To change scaffolding, modify the archetype or `common/`.
- **Agent Tools**: Reside in `tools/` and are inherited by generated projects. Discovery tools live in `tools/software/discovery/` (e.g., `squit_client.py`).
- **Swarm Testing**: To verify emergent agent behavior, run `cornerstone eval` which uses `cornerstone/runtime/eval.py` to trigger full multi-agent modernization tasks in `tests/fixtures/legacy_app/`.

### Key Environment Variables (`.env`)
- `SQUIT_API_KEY`: Auth for the SQUIT MCP semantic SQL search service.
- `AGENTIC_TELEMETRY_URL`: Enables observability emission (e.g., `http://<VPS_IP>:8000`).
- `AGENTIC_TELEMETRY_DEBUG`: Set to `1` to force telemetry logs to stderr for debugging.

### Health and Diagnostics
- **`cornerstone status`**: Validates the `.env` completeness, observability reachability, skills sync freshness, and GH auth.
- **`cornerstone doctor`**: Self-healing tool that checks system dependencies, Claude Code hooks (`type: "command"` validation), and fixes broken configurations (ADR-0044).
