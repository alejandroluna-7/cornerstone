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
| Starting a new feature     | `.agents/skills/software/quality/tech-lead/SKILL.md` |
| Writing tests              | `.agents/skills/software/quality/tdd-developer/SKILL.md` |
| Writing BDD scenarios      | `.agents/skills/software/quality/bdd-writer/SKILL.md` |
| Reviewing code             | `.agents/skills/software/quality/code-reviewer/SKILL.md` |
| Validating before merge    | `.agents/skills/software/quality/qa-validator/SKILL.md` |

## 3a. TDD+BDD Development Workflow (mandatory for all new features)

```
Story
 ├── 1. tech-lead      → define ACs and DoD (BLOCK if ACs are vague)
 ├── 2. bdd-writer     → write Gherkin scenarios (BEFORE any code)
 ├── 3. tdd-developer  → write failing unit tests (RED phase)
 ├── 4. tdd-developer  → implement until green (GREEN + REFACTOR)
 ├── 5. code-reviewer  → review diff + TDD discipline check
 └── 6. qa-validator   → scenario coverage audit + exploratory testing
```

**Invariant:** No implementation without prior failing tests. The `.feature` files
in `tests/features/` are the source of truth — do not modify them without tech-lead approval.

## 4. Environment
{% if cookiecutter.graph_service_url %}
- **graph-service MCP**: `{{cookiecutter.graph_service_url}}` — query dependency graphs
{% endif %}
{% if cookiecutter.squit_api_key %}
- **SQUIT MCP**: API key configured — semantic search over legacy SQL objects
{% endif %}
- **ADR gate timeout**: 60s (configurable in `.claude/settings.json`)
