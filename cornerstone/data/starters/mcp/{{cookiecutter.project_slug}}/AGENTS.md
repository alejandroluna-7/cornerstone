# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Implement the stubs in `src/` until all BDD tests pass. Every behavior must trace to a `.feature` file or an ADR.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any file in `src/{{cookiecutter.package_name}}/`. CI enforces this via `tools/check_adr_gate.py`.
- **BDD-First:** All features must be driven by `.feature` files.
- **Hexagonal Architecture:** Strictly separate domain logic from frameworks and I/O.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `src/` or `adapters/`      | READ `.agents/AGENTS.server.md`            |
| `tests/` or `docs/`        | Use standard `common/` skills              |

## 4. Environment
{% if cookiecutter.graph_service_url %}
- **graph-service MCP**: `{{cookiecutter.graph_service_url}}` — query dependency graphs
{% endif %}
{% if cookiecutter.squit_api_key %}
- **SQUIT MCP**: API key configured — semantic search over legacy SQL objects
{% endif %}
- **ADR gate timeout**: 60s (configurable in `.claude/settings.json`)
