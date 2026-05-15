# Spec: cornerstone-server (FM-01 — New Service)

| Field | Value |
|---|---|
| **Repository** | `deagentic/cornerstone-server` (does not yet exist) |
| **Starter** | `api` (FastAPI + PostgreSQL + hexagonal architecture) |
| **Wave** | New track |
| **Status** | PLANNED — FM-01: this service does not exist |
| **Related ADRs** | ADR-0013, ADR-0024, ADR-0025, ADR-0026, ADR-0049, ADR-0050, ADR-0052, ADR-0083, ADR-0085, ADR-0086 |

---

## 1. Purpose

`cornerstone-server` is the central API server that the `cornerstone new` CLI command calls when creating a new project. It serves three functions:

1. **Project initialisation** — `POST /api/v1/projects/init` accepts a template name, project name, and organisation slug. It clones the community template, creates the organisation repository, applies org-level configuration, and returns the repository URL and skill sync manifest.

2. **Device Flow authentication** — Implements the OAuth 2.0 Device Authorization Grant so that `cornerstone login` can authenticate users from a CLI environment without a browser redirect to localhost.

3. **Template registry** — `GET /api/v1/starters` lists available starter templates, filtered by the requesting user's organisation and group membership.

This server is the boundary between the open-source Cornerstone CLI and the deployer-specific organisation configuration (Git organisation, RBAC, billing). The community edition ships with `<placeholder>` values everywhere a deployer configures it.

---

## 2. Architecture

### 2.1 Hexagonal architecture (following `api` starter)

```
cornerstone-server/
  src/
    cornerstone_server/
      domain/
        project.py          # Project entity (id, slug, org, template, status, created_at)
        auth.py             # DeviceCode, Token value objects
        starter.py          # Starter entity (name, description, stack, variables)
        config.py           # Settings (pydantic-settings)
      ports/
        project_repo.py     # ProjectRepository interface
        git_provider.py     # GitProvider interface (clone, create-repo, add-collaborator)
        auth_store.py       # AuthStore interface (device codes, tokens)
        starter_registry.py # StarterRegistry interface
      adapters/
        inbound/
          api.py            # FastAPI routers (projects, auth, starters, health)
          auth_middleware.py # API key / JWT validation
        outbound/
          db/
            models.py       # SQLAlchemy ORM models
            project_repo.py # PostgreSQL implementation of ProjectRepository
            auth_store.py   # PostgreSQL implementation of AuthStore
          git/
            github_adapter.py  # GitHub API implementation of GitProvider
          starters/
            fs_registry.py     # filesystem/git implementation of StarterRegistry
  alembic/
    versions/
      0001_initial.py       # projects, device_codes, tokens tables
  tests/
    unit/
      test_project_domain.py
      test_auth_domain.py
    integration/
      test_projects_api.py
      test_auth_api.py
      test_starters_api.py
      test_health_api.py
  docs/
    adr/
```

### 2.2 Deployment

`cornerstone-server` runs as a Cloud Run service with internal-only ingress. External access is routed through Pomerium, which enforces organisational identity before any request reaches the service. The `cornerstone` CLI sends an API key in the `Authorization: Bearer <api-key>` header for machine-to-machine calls. Human interactive flows use the Device Authorization Grant (section 3.4).

```mermaid
graph LR
    subgraph cli["cornerstone CLI"]
        NEW["cornerstone new"]
        LOGIN["cornerstone login"]
    end

    subgraph pomerium["Pomerium"]
        P[Auth proxy]
    end

    subgraph server["Cloud Run — cornerstone-server"]
        API[FastAPI]
        DB[(PostgreSQL)]
    end

    subgraph github["GitHub"]
        GH[Organisation repos]
    end

    NEW -->|POST /api/v1/projects/init\nAuthorization: Bearer <api-key>| P
    LOGIN -->|POST /api/v1/auth/device/code| P
    P --> API
    API --> DB
    API -->|create repo + add collaborator| GH
```

---

## 3. Interface Contracts (Full API)

### 3.1 `POST /api/v1/projects/init`

Initialise a new project. The server clones the community template for the requested starter, creates the organisation repository, applies org-level AGENTS.md and `.cornerstone/` configuration, and returns the repository URL and sync manifest.

**Authentication:** API key (`Authorization: Bearer <api-key>`) or valid Device Flow token.

**Request:**

```json
{
  "template": "mcp",
  "name": "my-new-mcp-service",
  "org": "<org-slug>",
  "options": {
    "description": "My new MCP service",
    "python_version": "3.11",
    "enable_rtk": true
  }
}
```

**Response (201 Created):**

```json
{
  "project_id": "<uuid>",
  "slug": "my-new-mcp-service",
  "org": "<org-slug>",
  "template": "mcp",
  "status": "created",
  "git_url": "https://github.com/<org>/my-new-mcp-service",
  "skill_urls": [
    "https://github.com/<org>/cornerstone-agents/common/<skill>",
    "https://github.com/<org>/cornerstone-agents/capabilities/mcp/<skill>"
  ],
  "env_vars": {
    "AGENTIC_TELEMETRY_URL": "<telemetry-url>",
    "SQUIT_MCP_HOST": "<squit-mcp-host>"
  },
  "mcp_config": {
    "mcpServers": {
      "cornerstone": {
        "command": "cornerstone",
        "args": ["mcp"],
        "env": {}
      }
    }
  },
  "created_at": "2026-05-14T09:00:00Z"
}
```

**Error responses:**

```json
// 400 Bad Request — unknown template
{"error": "UNKNOWN_TEMPLATE", "message": "Template 'invalid' is not available.", "available": ["base", "cli", "mcp", "api", "pipeline", "agents"]}

// 403 Forbidden — template not available for this org's group membership
{"error": "TEMPLATE_FORBIDDEN", "message": "Your group does not have access to the 'api' template."}

// 409 Conflict — project slug already exists in the org
{"error": "PROJECT_EXISTS", "message": "A project named 'my-new-mcp-service' already exists in org '<org-slug>'."}
```

**Implementation notes:**

- The server must validate `name` against the slug pattern `[a-z0-9-]+` before creating any resources.
- Repository creation is idempotent within the same `(org, slug)` pair — if the GitHub repo already exists and is owned by the correct org, the server returns 200 with the existing project record.
- The server must not commit `env_vars` values to the repository. It passes them to the CLI response; the CLI writes them to `.env` locally.

### 3.2 `GET /api/v1/starters`

List available starter templates. Results are filtered by the requesting user's organisation and group membership.

**Authentication:** API key or Device Flow token.

**Response (200 OK):**

```json
{
  "starters": [
    {
      "name": "base",
      "description": "Foundation starter — Gitflow, pre-commit, CI, telemetry",
      "stack": ["python"],
      "variables": ["project_name", "python_version", "enable_rtk"],
      "available": true
    },
    {
      "name": "mcp",
      "description": "MCP server — FastMCP, crisol-gateway registration, tool scaffolding",
      "stack": ["python", "fastapi", "docker"],
      "variables": ["project_name", "python_version", "enable_rtk", "graph_service_url"],
      "available": true
    },
    {
      "name": "api",
      "description": "FastAPI + PostgreSQL service — hexagonal architecture, Alembic, BDD tests",
      "stack": ["python", "fastapi", "postgresql"],
      "variables": ["project_name", "python_version", "enable_rtk", "enable_dashboard_auth"],
      "available": false,
      "requires_group": "<premium-group-slug>"
    }
  ]
}
```

### 3.3 `POST /api/v1/auth/device/code`

Initiate the Device Authorization Grant. The CLI calls this before redirecting the user to the verification URL.

**Authentication:** None required (public endpoint).

**Request:**

```json
{
  "client_id": "<cornerstone-cli-client-id>"
}
```

**Response (200 OK):**

```json
{
  "device_code": "<opaque-device-code>",
  "user_code": "WDJB-MJHT",
  "verification_uri": "https://<server-host>/device",
  "verification_uri_complete": "https://<server-host>/device?user_code=WDJB-MJHT",
  "expires_in": 900,
  "interval": 5
}
```

**Implementation notes:**

- `device_code` is a cryptographically random 32-byte token stored in the `device_codes` table.
- `user_code` is a human-readable 8-character code (format: `XXXX-XXXX`) generated from a restricted alphabet (no ambiguous characters: 0, O, I, 1).
- The verification URI serves a web page where the user logs in via the organisation IdP and enters the user code.
- `expires_in` is 900 seconds (15 minutes). The server cleans up expired codes automatically.

### 3.4 `GET /api/v1/auth/device/token`

Poll for a completed Device Flow authentication. The CLI polls this endpoint at the `interval` returned by `/device/code`.

**Authentication:** None required (uses `device_code` as the credential).

**Request (query params):**

```
GET /api/v1/auth/device/token?device_code=<opaque-device-code>&client_id=<client-id>
```

**Response variants:**

```json
// 200 OK — authentication complete
{
  "access_token": "<api-key>",
  "token_type": "Bearer",
  "expires_in": 31536000,
  "scope": "projects:read projects:write starters:read"
}

// 202 Accepted — user has not yet completed authentication
{
  "error": "authorization_pending",
  "error_description": "The user has not yet completed authentication."
}

// 400 Bad Request — polling too fast
{
  "error": "slow_down",
  "error_description": "Polling interval too short. Wait at least 5 seconds.",
  "interval": 10
}

// 400 Bad Request — code expired
{
  "error": "expired_token",
  "error_description": "The device code has expired. Start a new flow."
}
```

**FM-13 note:** The `access_token` returned must NOT be shown in terminal output after the initial display to the user. The CLI must write it to `~/.cornerstone/credentials` with `chmod 600` immediately after receipt. Subsequent CLI invocations read it from that file. See section 5.

### 3.5 `GET /health`

Liveness probe. Returns without authentication.

**Response (200 OK):**

```json
{
  "status": "ok",
  "version": "<semver>",
  "database": "connected",
  "git_provider": "connected"
}
```

If the database is unreachable, response is 503 with `"database": "disconnected"`.

---

## 4. Database Schema

### 4.1 `projects` table

```sql
CREATE TABLE projects (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug        VARCHAR(100) NOT NULL,
    org         VARCHAR(100) NOT NULL,
    template    VARCHAR(50) NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'created',
                -- created | active | archived | failed
    git_url     TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (org, slug)
);
```

### 4.2 `device_codes` table

```sql
CREATE TABLE device_codes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_code     VARCHAR(64) NOT NULL UNIQUE,
    user_code       VARCHAR(9) NOT NULL UNIQUE,
    client_id       VARCHAR(100) NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'pending',
                    -- pending | approved | denied | expired
    user_email      VARCHAR(200),
    expires_at      TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.3 `tokens` table

```sql
CREATE TABLE tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash  VARCHAR(64) NOT NULL UNIQUE,
                -- SHA-256 of the raw token; raw token never stored
    user_email  VARCHAR(200) NOT NULL,
    org         VARCHAR(100) NOT NULL,
    scope       TEXT NOT NULL DEFAULT 'projects:read projects:write starters:read',
    expires_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at  TIMESTAMPTZ
);
```

**Security:** Raw API key tokens are never stored in the database. Only the SHA-256 hash is stored. On each request, the incoming bearer token is hashed and looked up in the `tokens` table.

---

## 5. Security

### 5.1 API key storage (FM-13)

The `cornerstone login` flow writes the API key to `~/.cornerstone/credentials` immediately after the Device Flow completes:

```ini
# ~/.cornerstone/credentials
[default]
api_key = <api-key>
server = https://<server-host>
org = <org-slug>
```

The file must be created with `chmod 600`. The CLI must NEVER print the API key after the initial display. If the key is displayed (e.g., during `cornerstone login --show-key`), it must be masked as `<api-key>****<last-4>` in all subsequent output.

**FM-13:** In the manual flow (where a user manually creates a project by copying template variables), the API key must not appear in the terminal at all. The manual flow must direct the user to check `~/.cornerstone/credentials` or the web dashboard.

### 5.2 Template access control (RBAC)

Template access is controlled by group membership in the organisation IdP. The server checks the requesting user's groups (from the JWT claim or stored profile) against the `requires_group` field on each starter:

- Starters with no `requires_group` are available to all authenticated users in the organisation.
- Starters with `requires_group` are available only to users in that group.
- The group list is configured at deployment time in `config.yaml` (deployer-specific; uses `<placeholder>` in the community edition template).

### 5.3 Deployment (internal-only ingress)

The Cloud Run service is deployed with `--ingress internal-and-cloud-load-balancing`. Direct internet access is blocked. All traffic routes through Pomerium, which enforces organisational identity before requests reach the service.

---

## 6. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → tests → roundtrip → SonarQube |
| Test coverage | >= 90% on all endpoints, domain logic, adapters |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 6.1 Test surface

```
tests/
  unit/
    test_project_domain.py       # Project entity creation, status transitions
    test_auth_domain.py          # DeviceCode expiry, user_code format, token hashing
    test_starter_domain.py       # Starter filtering by group
  integration/
    test_projects_api.py         # POST /init: happy path, conflict, unknown template, forbidden
    test_starters_api.py         # GET /starters: group filtering, unauthenticated returns 401
    test_auth_device_code.py     # POST /device/code: happy path, rate-limiting
    test_auth_device_token.py    # GET /device/token: pending, approved, expired, slow_down
    test_health_api.py           # GET /health: 200 with db connected; 503 with db down
    test_api_key_auth.py         # valid key accepted; invalid key returns 401; revoked key returns 401
    test_token_not_stored.py     # raw token never present in db; only hash stored
```

---

## 7. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-01 | This service does not exist | Open | This spec is the first artifact. A GitHub repository must be created and the `api` starter scaffolded before any implementation begins. | Cornerstone team |
| FM-13 | API key must not appear in manual flow terminal output | Open | See section 5.1. CLI must mask tokens after initial display. Enforced by `test_api_key_masking.py` in the CLI test suite. | CLI team + Server team |

---

## 8. Implementation Checklist

### Repository bootstrap

- [ ] Create GitHub repository `deagentic/cornerstone-server`
- [ ] Run `cornerstone new api --name cornerstone-server` to scaffold
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring Device Flow auth and project init API
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Database

- [ ] Run `alembic revision --autogenerate -m "initial"` to generate migration from ORM models
- [ ] Verify migration creates `projects`, `device_codes`, `tokens` tables
- [ ] Add index on `tokens.token_hash`, `device_codes.device_code`, `device_codes.user_code`
- [ ] Add index on `projects (org, slug)`

### API endpoints

- [ ] Implement `POST /api/v1/projects/init` with Git provider integration
- [ ] Implement `GET /api/v1/starters` with group-based filtering
- [ ] Implement `POST /api/v1/auth/device/code` with cryptographic code generation
- [ ] Implement `GET /api/v1/auth/device/token` with polling logic and slow-down header
- [ ] Implement `GET /health` with database and git provider connectivity checks
- [ ] Add verification URI web page (serve HTML form; not part of API contract)

### Security

- [ ] Token hashing: SHA-256 of raw token; raw token never written to database
- [ ] File permissions: `~/.cornerstone/credentials` created with mode 0o600 in CLI (FM-13)
- [ ] Internal-only ingress configured in Cloud Run deployment YAML
- [ ] Pomerium upstream configuration added to gateway

### Quality gates

- [ ] Pre-commit hooks installed
- [ ] All endpoints covered at >= 90% including error paths
- [ ] `test_token_not_stored.py` — verifies raw token never in database
- [ ] SonarQube project created; quality gate >= 90% coverage

### FM resolution

- [ ] FM-01: Repository created, starter scaffolded, ADR written — mark resolved
- [ ] FM-13: Token masking implemented in CLI; test added to CLI test suite
