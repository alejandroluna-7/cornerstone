# AGENTS.md — Cornerstone (Core CLI)
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/deagentic/cornerstone`
* **Description:** Cornerstone — the CLI factory and runtime infrastructure for DeAcero Agentic CI.
* **Core Objective:** Evolve and maintain the Cornerstone framework, CLI, and reference archetypes.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any core logic or template structure. CI enforces this.
- **Dogfooding:** Use `PYTHONPATH=. python3 -m cornerstone.cli` to test CLI changes locally before committing.
- **Quality Gate:** Every starter MUST have 100% test coverage and pass the live generation test.

## 3. Context Routing (ADR-0029)
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `cornerstone/`             | READ `.agents/AGENTS.cli.md`               |
| `services/`                | READ `.agents/AGENTS.server.md`            |
| `docs/adr/`                | Use `adr-writer` from `common/`            |
| `tests/`                   | Use `code-reviewer` from `common/`         |

## 4. Initialization & Setup
Run the dogfooding setup:
```bash
pip install -e ".[dev]"
cornerstone init --mode runtime
cornerstone sync
```

## 5. DEDUPLICATION MANDATE
Consult `AGENTS.md` and `docs/index.md` before adding tools. Reuse capabilities from the shared brain (`deagentic/cornerstone-agents`).
