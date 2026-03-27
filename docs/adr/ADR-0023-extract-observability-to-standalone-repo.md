# ADR-0023: Extract Observability Service to Standalone Repository

**Date:** 2026-03-27
**Status:** Accepted
**Deciders:** DeAcero Agentic CI team
**Relates to:** ADR-0001 (Observability System), ADR-0003 (Opt-in Telemetry)

---

## Context

`services/observability/` is a complete FastAPI + PostgreSQL microservice with its own
Dockerfile, docker-compose, Alembic migrations, dashboard, and CLI. It is the telemetry
hub that Cornerstone-generated projects report to via `AGENTIC_TELEMETRY_URL`.

Keeping it inside the Cornerstone monorepo creates several problems:

- **Coupled release cycles**: every Cornerstone version bump (even trivial template fixes)
  forces a new observability "release", and vice versa.
- **CI bloat**: Cornerstone CI must install `fastapi`, `sqlalchemy`, `alembic`, `asyncpg`,
  and `pydantic` just to lint the service.
- **Conceptual boundary violation**: Cornerstone is a cookiecutter template scaffolder.
  The observability service is deployment infrastructure that generated projects point at.
  It is a peer, not a child, of Cornerstone.
- **Deployment friction**: operators who only want the observability dashboard must clone
  the entire Cornerstone repo.

## Decision

Extract `services/observability/` into a new standalone repository:
**`github.com/deagentic/cornerstone-observability`**.

### New repository structure

```
cornerstone-observability/
├── app/                    ← FastAPI application (unchanged)
├── alembic/                ← Database migrations (unchanged)
├── cli/                    ← `cornerstone report` subcommands (unchanged)
├── dashboard/static/       ← HTML dashboard (unchanged)
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml          ← installable as `pip install cornerstone-observability`
├── requirements.txt
├── README.md
└── .github/workflows/ci.yml
```

### CLI entry point

The `cornerstone report` subcommands in `cli/report.py` are exposed as a pip entry point
so that teams can install the CLI independently:

```
pip install cornerstone-observability
cornerstone-obs report summary --url https://obs.example.com
```

### Cornerstone changes

- Remove `services/observability/` directory
- Update `pyproject.toml`: remove observability from pylint `init-hook` sys.path
- Update CI: remove `pip install -e services/observability/.[dev]`
- Update `AGENTS.md` and docs: reference observability as external service
- Keep ADRs 0001–0003 and 0007 in place (they document the observability architecture)

### What does NOT change

- The `.telemetry/` client SDK in generated projects (it only needs `AGENTIC_TELEMETRY_URL`)
- `tools/cornerstone.py` health-check (still pings the URL, no import dependency)
- All existing ADRs about observability design remain canonical

## Considered Alternatives

### Keep as monorepo subpackage
**Rejected.** The coupling problems above compound over time. The service is operationally
independent — it runs as a Docker container with its own database.

### Git subtree / submodule
**Rejected.** Adds workflow complexity without solving the conceptual boundary problem.
A separate repo with a clear interface (HTTP API + pip package) is cleaner.

## Consequences

### Positive
- Cornerstone CI is leaner (fewer dependencies to install)
- Observability can be versioned, released, and deployed independently
- Operators can use the dashboard without Cornerstone scaffolding
- Clearer ownership: the observability service is infrastructure, not a template

### Negative
- Two repos to maintain instead of one
- Contributors need to know where to find the service (mitigated by cross-repo links in docs)

## Implementation

Tracked in: https://github.com/deagentic/cornerstone/issues/34
