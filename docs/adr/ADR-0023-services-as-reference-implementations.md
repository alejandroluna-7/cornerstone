# ADR-0023: `services/` as Cornerstone Archetype Reference Implementations

**Date:** 2026-03-27
**Status:** Accepted
**Deciders:** DeAcero Agentic CI team
**Supersedes:** Initial draft that proposed extracting observability to a standalone repo

---

## Context

Cornerstone is a cookiecutter template that can scaffold different project archetypes.
The `services/` directory contains **live, working reference implementations** of each
archetype — code that is:

1. Actually deployed and used by DeAcero infrastructure
2. The canonical example agents use when generating a new project of that type
3. The ground truth that template stubs (`builder/`) are kept in sync with

Currently two archetypes exist in `services/`:

| Service | Archetype | Stack |
|---------|-----------|-------|
| `services/graph-service/` | `mcp-only` | FastMCP + hexagonal architecture |
| `services/observability/` | `api` | FastAPI + PostgreSQL + Alembic |

A third archetype family is planned:

| Planned | Archetype | Stack |
|---------|-----------|-------|
| _(future)_ | `microservice` | Background worker / event consumer |

## Decision

**Keep `services/` inside the Cornerstone repository as the reference implementation gallery.**

Each service in `services/` is simultaneously:
- A real deployed service used by DeAcero
- The working example agents read when building a new project of that archetype
- The integration test bed for the template's tooling (ADR gate, CI, etc.)

### The three flavors

```
services/
├── graph-service/      ← archetype: mcp-only
│   └── (hexagonal arch, MCP protocol, no HTTP)
└── observability/      ← archetype: api
    └── (FastAPI, PostgreSQL, Alembic, dashboard, CLI)
```

### Lint dependencies

Because Cornerstone lints its reference implementations as part of its own CI, the root
`pyproject.toml` `[lint]` extras must include the stacks used by those implementations:

```toml
lint = [
    "pylint", "bandit", "flake8", "flake8-cognitive-complexity",
    "fastmcp",              # graph-service (mcp-only)
    "fastapi",              # observability (api)
    "sqlalchemy",           # observability (api)
    "alembic",              # observability (api)
    "pydantic",             # observability (api)
    "pydantic-settings",    # observability (api)
]
```

When a new archetype is added, its stack dependencies are added here too.

### Deployment

Each reference implementation is also deployed independently. The observability service
is deployed to `kronosb.com`. Its Dockerfile and docker-compose are in `services/observability/`.
The repository `github.com/deagentic/cornerstone-observability` mirrors the deployed state
and is generated from this service as a scaffold example.

## Consequences

### Positive
- Agents can always find a working example of each archetype inside this repo
- Template stubs stay in sync with real, tested code
- Lint gates cover all archetype stacks
- One repo to understand Cornerstone end-to-end

### Negative
- Cornerstone CI installs more dependencies (mitigated: only in `[lint]` extras, not `[dev]`)
- Release coupling between the template and reference implementations (mitigated by ADR-first)

## Implementation Notes

- Reference implementations follow Cornerstone project conventions (AGENTS.md, CLAUDE.md,
  ADR-first, hexagonal or layered architecture per archetype)
- `services/observability/` is the canonical `api` archetype — it will be updated as the
  template evolves
- Issue #24 tracks deployment of the observability service to kronosb.com
