# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate

* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Implement the stubs in `src/` until all BDD tests pass. Every behavior must trace to a `.feature` file or an ADR.

## 2. Repository Layout

```
{{cookiecutter.project_slug}}/
├── CLAUDE.md               ← Claude Code entry point
├── AGENTS.md               ← single source of truth for all AI agents (this file)
├── docs/adr/               ← Architecture Decision Records
├── input/features/         ← verified .feature files from characterization-tester
├── src/
│   └── {{cookiecutter.package_name}}/
│       ├── server.py            ← composition root (< 20 lines)
│       ├── domain/
│       │   └── service.py       ← pure Python business logic; zero framework imports
│       ├── ports/
│       │   └── interfaces.py    ← Protocol definitions (StorePort, etc.)
│       └── adapters/
│           ├── inbound/
│           │   └── mcp.py       ← thin @mcp.tool() wrappers via create_mcp_app()
│           └── outbound/
│               └── store.py     ← JsonFileStore implements StorePort
├── tests/
│   ├── unit/                    ← domain layer only; no FastMCP, no I/O
│   ├── integration/             ← full stack via FastMCP in-process client
│   ├── features/                ← BDD feature files (copied from input/features/)
│   └── step_defs/
│       └── conftest.py          ← pytest-bdd step definitions; hexagonal fixtures
├── tools/
│   ├── check_adr_gate.py        ← enforces ADR-first mandate
│   └── check_hexagonal_structure.py ← layer invariant checker
├── docker-compose.yml
├── pyproject.toml
├── Dockerfile
└── .github/workflows/ci.yml
```

## 3. Routing Directives

1. **Architecture decisions**: read `.agents/skills/software/architecture/architect/SKILL.md`
2. **ADR writing**: read `.agents/skills/software/architecture/adr-writer/SKILL.md`
3. **BDD feature files**: read `.agents/skills/software/quality/bdd-writer/SKILL.md`
4. **Code review**: read `.agents/skills/software/quality/code-reviewer/SKILL.md`
5. **Security review**: read `.agents/skills/security/security-expert/SKILL.md`

## 4. ADR-First Mandate

**HARD STOP. No exceptions.**
> Write an ADR before changing any file in `src/{{cookiecutter.package_name}}/`.

CI enforces this via `tools/check_adr_gate.py`. Bypass only for trivial fixes with `[skip-adr]`.

## 5. Implementation Protocol

The project starts with failing BDD tests — that is intentional.

1. Read `tests/features/*.feature` to understand what each tool must do
2. Write an ADR for each significant implementation decision
3. Implement domain methods in `src/{{cookiecutter.package_name}}/domain/service.py`
   - The inbound adapter (`adapters/inbound/mcp.py`) delegates to these methods
   - The outbound adapter (`adapters/outbound/store.py`) handles persistence
4. Run `pytest tests/unit/ -v` first (fast feedback, no I/O)
5. Run `pytest tests/ -v` — all green = done
6. Verify hexagonal invariants: `python tools/check_hexagonal_structure.py src/{{cookiecutter.package_name}}`
7. Repeat per feature file

## 6. Environment

{% if cookiecutter.graph_service_url %}
- **graph-service MCP**: `{{cookiecutter.graph_service_url}}` — query dependency graphs
{% endif %}
{% if cookiecutter.squit_api_key %}
- **SQUIT MCP**: API key configured — semantic search over legacy SQL objects
{% endif %}
- **ADR gate timeout**: 60s (configurable in `.claude/settings.json`)
