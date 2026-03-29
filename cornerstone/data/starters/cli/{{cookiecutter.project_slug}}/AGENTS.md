# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Implement a dual-mode application (CLI + MCP server) with all logic residing in a pure domain layer.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any file in `src/{{cookiecutter.package_name}}/`. CI enforces this.
- **Hexagonal Architecture:** Strictly separate domain logic from CLI arguments, frameworks, and I/O.
- **Dual-Mode execution:** CLI arguments must map into domain objects, which are identical to what the FastMCP handlers use.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `src/*/cli.py`             | READ `.agents/AGENTS.cli.md`               |
| `src/` or `adapters/`      | READ `.agents/AGENTS.server.md`            |
| `tests/` or `docs/`        | Use standard `common/` skills              |

## 4. Environment
- **ADR gate timeout**: 60s
