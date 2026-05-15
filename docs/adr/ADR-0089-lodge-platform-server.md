# ADR-0089: Lodge — Cornerstone Platform Server

**Status:** accepted
**Deciders:** DeAcero Platform Team
**Date:** 2026-05-15

---

## Context and Problem Statement

Pre-mortem finding FM-01 (issue #334) identified a P0 blocker: `cornerstone new` calls
`POST /api/v1/projects/init` to a central server (`cs.empresa.com`), and the Device Flow
authentication in `proposed_architecture/device_enrollment.mermaid` also requires this server.
**This server has no architecture, no starter, no Dockerfile, and no deployment guide.**

Any organization attempting to self-host Cornerstone hits this gap on day one. The entire
L0 onboarding flow (`cornerstone login` → `cornerstone new` → first CI run) is unexecutable
without this server.

Beyond bootstrapping, the ecosystem needs a single authoritative coordinator that:

- Knows every actor (teams, users, projects, MCP servers) in the org
- Distributes exactly the information each actor needs, when it needs it — no more
- Tracks infrastructure provisioning, agent costs (FinOps), and project growth
- Enforces RBAC across all Cornerstone operations

---

## Naming Decision

The server was initially considered as "Capstone" (CAPS = Central Agentic Platform Service),
following the stone-material naming convention of CornerStone and KeyStone. This was rejected
because the server is not a passive material — it is an **active coordinator**.

**Chosen name: Lodge** (`deagentic/lodge`)

In masonry tradition, the *Lodge* (logia) is the institution where master masons coordinate:
assign roles, share knowledge, and control who knows what. This encodes the server's exact role.

Backronym: **L**ifecycle · **O**rchestration · **D**istribution · **G**overnance · **E**vents

The naming progression is:
```
CornerStone (CS) — Central Scaffolder       — passive material, the foundation
KeyStone    (KS) — Knowledge System         — passive material, the arch lock
Lodge     (LODGE) — Lifecycle·Orch·Dist·Gov·Events — active institution, the coordinator
```

---

## Decision Drivers

- Resolves FM-01 / issue #334 — the L0 onboarding gap must be closed before v1.x GA
- Need-to-know distribution — each actor receives only what it needs, when it needs it
- Self-hostable — any org can run Lodge via `docker compose up`
- IdP-agnostic — supports Google Workspace, Azure AD, Okta, Keycloak; configurable at deploy time
- ADR-0013 compliance — hexagonal architecture; domain logic isolated from FastAPI and SQLAlchemy
- Parity with existing services — follows the same patterns as `services/observability/`

---

## Considered Options

### Option A — Embed server logic into the `cornerstone` CLI package

Make `cornerstone serve` start a local server. Zero new repos; teams run it alongside their
project.

**Rejected:** A local server cannot serve as the authoritative org-wide registry. It cannot
broker authentication across teams. It cannot aggregate FinOps data from all projects.
The entire value proposition requires a shared, persistent, org-scoped deployment.

### Option B — Extend `services/observability/` with auth and registry endpoints

Add Device Flow, RBAC, and project registry to the existing observability FastAPI service.

**Rejected:** `services/observability/` has a single responsibility (telemetry ingest/query).
Conflating auth, RBAC, project registry, and FinOps into it would violate SRP and make the
observability service a deployment dependency for authentication — unacceptable blast radius.

### Option C — Standalone FastAPI server in `deagentic/lodge` (chosen)

A dedicated repository scaffolded with the `api` starter (FastAPI + PostgreSQL + hexagonal
architecture). Exposes a REST API consumed by the Cornerstone CLI and integrates with the
telemetry pipeline, crisol-gateway, and the org IdP.

**Chosen:** Clean separation of concerns, self-contained deployment artifact, ADR-0013
compliant, and can be iterated independently of the CLI release cycle.

---

## Decision Outcome

**Chosen option: Option C — `deagentic/lodge`, scaffolded from the `api` starter.**

### Architecture

Lodge follows the hexagonal architecture mandated by ADR-0013:

```
lodge/
├── src/lodge/
│   ├── domain/          # Pure Python — no FastAPI, no SQLAlchemy
│   │   ├── auth/        # Device flow logic, token issuance, RBAC rules
│   │   ├── projects/    # Project registration, lifecycle state machine
│   │   ├── finops/      # Cost aggregation, burn rate computation
│   │   └── events/      # Event validation and routing (telemetry)
│   ├── ports/           # Abstract interfaces (repositories, IdP client, notifier)
│   ├── adapters/
│   │   ├── inbound/     # FastAPI routers (one per domain)
│   │   └── outbound/    # SQLAlchemy repos, IdP HTTP client, GitHub client
│   └── server.py        # FastAPI app composition root
├── docs/adr/
│   └── ADR-0001-lodge-architecture.md   # First ADR inside the Lodge project
├── docker-compose.yml
└── sonar-project.properties
```

### The 6 domains and their endpoints

**① Auth / Identity**
```
POST /api/v1/auth/device/request     # cornerstone login — returns user_code + verification_uri
POST /api/v1/auth/device/exchange    # Poll to exchange device_code → scoped API key
GET  /api/v1/auth/me                 # Validate token, return RBAC claims
DELETE /api/v1/auth/token            # cornerstone logout
```

**② Project Registry**
```
POST /api/v1/projects/init           # cornerstone new — register project slug, starter, repo, team
GET  /api/v1/projects                # List projects for org/team (paginated + filtered)
GET  /api/v1/projects/{slug}         # Project detail + health status
PATCH /api/v1/projects/{slug}        # Update metadata (description, team, tags)
```

**③ RBAC**
```
GET  /api/v1/rbac/roles              # List roles for current user
POST /api/v1/rbac/grants             # Platform admin: grant role to user
DELETE /api/v1/rbac/grants/{id}      # Revoke grant
```

**④ FinOps**
```
GET  /api/v1/finops/summary          # Cost breakdown: by team / project / model / date range
GET  /api/v1/finops/burn-rate        # Current burn vs budget (org-wide and per team)
GET  /api/v1/finops/top-consumers    # Top 10 cost drivers (skill, tool, model)
```

**⑤ Events / Telemetry** (replaces / extends `services/observability/`)
```
POST /v1/events                      # Ingest telemetry (batch accepted) — same schema as ADR-0001
GET  /v1/events                      # Query events (filter by type, project, date range)
GET  /v1/events/aggregate            # Pre-computed aggregates for dashboards
```

**⑥ MCP Catalog**
```
POST /api/v1/mcp/register            # cornerstone mcp register → open PR on crisol-gateway
GET  /api/v1/mcp/catalog             # List registered MCPs + security_audit status
PATCH /api/v1/mcp/catalog/{name}     # Update catalog entry
```

**System**
```
GET  /v1/healthz                     # cornerstone doctor reachability check
GET  /v1/ready                       # Readiness probe (DB connected, IdP reachable)
```

### Data model (PostgreSQL)

| Table | Key columns | Purpose |
|-------|-------------|---------|
| `users` | `id`, `email`, `org_domain`, `created_at` | Identity record created at first login |
| `api_keys` | `id`, `user_id`, `scopes`, `expires_at`, `revoked` | Scoped tokens issued by Device Flow |
| `rbac_grants` | `user_id`, `role`, `resource`, `granted_by` | Role assignments |
| `projects` | `slug`, `starter`, `github_repo`, `team`, `org`, `registered_at` | Project registry |
| `events` | (existing schema from ADR-0002) | Telemetry — migrated from observability service |
| `mcp_catalog` | `name`, `owner`, `route`, `security_audit_status`, `registered_at` | MCP registry |

### Integration points

| System | How Lodge integrates |
|--------|----------------------|
| **Cornerstone CLI** | `cornerstone login/logout/new/mcp register/doctor` call Lodge REST API; API key stored in `~/.cornerstone/credentials` (chmod 600) |
| **Org IdP** | Lodge delegates authentication to the org IdP (Google/Azure/Okta/Keycloak) via OAuth 2.0 + PKCE; only issues Lodge-scoped API keys after IdP confirms identity |
| **crisol-gateway** | `POST /api/v1/mcp/register` opens a PR on `deagentic/crisol-gateway` with the `mcp-catalog.yaml` entry; merge = publish |
| **Telemetry pipeline** | Lodge is the authoritative receiver for `POST /v1/events`; replaces `services/observability/` as the long-term home for telemetry ingest |
| **SonarQube** | Lodge registers itself on `snr.kronosb.com` at first CI run (ADR-0088 provisioning step) |

### Self-hosting

```yaml
# docker-compose.yml (minimal self-host)
services:
  lodge:
    image: ghcr.io/deagentic/lodge:latest
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql+asyncpg://lodge:lodge@db/lodge
      IDP_PROVIDER: google          # google | azure | okta | keycloak
      IDP_CLIENT_ID: <placeholder>
      IDP_CLIENT_SECRET: <placeholder>
      IDP_DOMAIN: <org-domain>
      GITHUB_TOKEN: <placeholder>   # for crisol-gateway PR creation
      SECRET_KEY: <placeholder>     # JWT signing key
    depends_on: [db]
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: lodge
      POSTGRES_USER: lodge
      POSTGRES_PASSWORD: lodge
    volumes: [lodge_db:/var/lib/postgresql/data]
volumes:
  lodge_db:
```

---

## Consequences

### Positive
- FM-01 / issue #334 is resolved — L0 onboarding is fully executable for external adopters
- `cornerstone doctor` can now perform a real reachability check against Lodge's `/v1/healthz`
- FinOps and usage data are centralized — platform team can track cost and adoption across all
  teams from a single dashboard
- RBAC is authoritative — Lodge issues scoped API keys; no credential sprawl
- Telemetry and observability converge — Lodge absorbs `services/observability/` responsibilities
  long-term (migration path, not a hard cutover)

### Negative
- Lodge is a new deployment dependency — teams that previously needed only the CLI and GitHub
  Actions now need a running Lodge instance to unlock `login`, `new`, and `mcp register`
- The IdP integration requires per-org configuration — platform team must document setup for
  each supported provider
- `services/observability/` remains the short-term telemetry receiver until Lodge reaches parity;
  two receivers will co-exist during the transition

### Neutral
- Lodge is scaffolded from the `api` starter, which means it governs itself with the same
  ADR-first, TDD+BDD, SonarQube pipeline it provides to generated projects — it is a
  reference implementation of the Cornerstone governance model

---

## Implementation Plan

| Week | Deliverable |
|------|-------------|
| 1 | Scaffold `deagentic/lodge` from `api` starter; write ADR-0001 inside Lodge |
| 1 | `proposed_architecture/cornerstone_server.mermaid` → `proposed_architecture/lodge.mermaid` |
| 2 | Domain layer: auth + project registry; Device Flow endpoints; `docker-compose.yml` |
| 3 | FinOps domain; telemetry ingest parity with `services/observability/` |
| 4 | RBAC domain; MCP catalog integration with crisol-gateway |
| 5 | `cornerstone doctor --fix` detects missing Lodge config and outputs actionable instructions |
| GA | Getting-started guide: "Running your own Lodge instance" in `docs/getting_started.md` |

Closes: issue #334 (FM-01 — CornerStone Server has no deployment artifact)
