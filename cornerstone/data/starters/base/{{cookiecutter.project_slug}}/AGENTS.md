# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Understand, document, build, and evolve this codebase with full traceability.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any library source code. CI enforces this via `tools/check_adr_gate.py`.
- **Traceability Mandate:** Every legacy function or transformation must be "Excavated" — its meaning must be documented.
- **Bottom-Up Protocol:** Analysis MUST start from the "Leaf" procedures.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `{{cookiecutter.library_path}}/` | Use standard `common/` skills        |
| `docs/` or `tests/`        | Use standard `common/` skills              |

## 4. The Cornerstone Swarm (Ruflo-Inspired)
- **The Orchestrator:** The primary "Queen" agent skill for task decomposition and coordination.
- **Agent Booster:** Local WASM/AST-based optimization for simple code tasks (formatting, linting).
- **Context Autopilot:** Local session memory store and retrieval to overcome context limits.
- **Self-Learning Intelligence:** Automated routing based on success-rate telemetry and local logs.
