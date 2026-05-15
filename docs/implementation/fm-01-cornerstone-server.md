# FM-01 Implementation Spec: CornerStone Server

**Status:** Draft — Requires ADR before implementation
**Priority:** Blocker
**Related ADRs:** TBD (ADR must be written before any `src/` work begins)
**Related architecture:** `docs/architecture/device_enrolement.mermaid`, `docs/architecture/bootstrap.mermaid`

---

## 1. Problem Statement

`cornerstone new <starter> <name>` calls `POST /api/v1/projects/init` on a central CornerStone Server.
This server does not exist. There is no architecture, no starter, no Dockerfile, no deployment guide,
and no authentication system. The current CLI exits with a `ConnectionRefusedError` or silently falls
back to local-only scaffold mode (no org repo creation, no skill URL injection, no collaborator setup).

The server is also the Device Flow authentication authority defined in
`docs/architecture/device_enrolement.mermaid`. Without it, `cornerstone login` cannot issue scoped
API keys, meaning every downstream authorization feature (RBAC, per-template access, org Git
integration) is blocked.

**Current impact:** All multi-user org deployments are impossible. Single-developer mode works only
because the CLI does not strictly require the server endpoint to scaffold a project locally.

---

## 2. Goals

- Provide a deployable FastAPI + PostgreSQL server that implements the full Device Flow handshake.
- Implement `POST /api/v1/projects/init`: create Git repos in the org, inject env vars, return URLs.
- Expose `GET /api/v1/starters` from the community repo with org-level override support.
- Ship as the `api` Cornerstone starter with an accompanying `base` starter for infra config.
- All hostnames, org names, project IDs are `<placeholders>` — no deployer-specific values in source.

## 3. Non-Goals

- The server is not an LLM proxy, eval gate, or skills sync host.
- It does not run MCP tools. Crisol Gateway (FM-02) handles MCP authorization separately.
- It does not replace the IdP. It delegates authentication to the deployer's existing IdP.
- The community edition does not include billing or multi-tenancy at the database level.

---

## 4. Proposed Design

### 4.1 Starter Selection

The CornerStone Server is scaffolded using two Cornerstone starters:

- `base`: Infrastructure configuration (docker-compose, Nginx/Caddy reverse proxy, Alembic config,
  GitHub Actions deploy workflow, environment variable template). No application code.
- `api`: FastAPI application. Imports are from `src/cs_server/`. Depends on `base` for runtime config.

The `api` starter generates the full FastAPI app. The `base` starter provides `compose.yml`,
`Caddyfile`, `.env.template`, and `deploy/` directory with GitHub Actions workflows.

### 4.2 Runtime Stack

```
FastAPI 0.111+
  Python 3.11
  Uvicorn (ASGI)
  asyncpg + SQLAlchemy 2 (async)
  Alembic (migrations)
  PyJWT (token validation)
  httpx (outbound GitHub API calls)

PostgreSQL 16
  Primary + 1 replica recommended for production
  Single-node acceptable for community deployments

Reverse Proxy: Caddy (recommended) or Nginx
TLS: required; wildcard or per-host cert
```

### 4.3 Component Map

```
cs_server/
  main.py               — FastAPI app factory, lifespan, middleware
  routers/
    auth.py             — /api/v1/auth/*
    projects.py         — /api/v1/projects/*
    starters.py         — /api/v1/starters
    health.py           — /health
  domain/
    models.py           — SQLAlchemy ORM models
    schemas.py          — Pydantic request/response schemas
  services/
    device_flow.py      — Device code generation, polling, token issuance
    git_org.py          — GitHub/GitLab API calls to create repos
    starter_registry.py — Community + org-override starter resolution
    rbac.py             — Token scoping, group-to-template ACL
  adapters/
    idp.py              — IdP user-info endpoint adapter (OIDC userinfo or LDAP)
    secret_store.py     — Secret Manager adapter (env vars → projects)
  migrations/           — Alembic revisions
```

---

## 5. API Contract

All endpoints require `Content-Type: application/json`. Authenticated endpoints require
`Authorization: Bearer <api-key>` (except Device Flow initiation endpoints).

### 5.1 `GET /health`

```yaml
GET /health
Responses:
  200:
    description: Server is healthy
    schema:
      type: object
      properties:
        status:
          type: string
          enum: [ok]
        version:
          type: string
          example: "0.1.0"
        db:
          type: string
          enum: [ok, degraded]
```

### 5.2 `POST /api/v1/auth/device/code`

Initiates Device Flow. No authentication required. Rate-limited to 10 requests per IP per minute.

```yaml
POST /api/v1/auth/device/code
Request:
  body:
    application/json:
      schema:
        type: object
        required: [client_id]
        properties:
          client_id:
            type: string
            description: "Cornerstone CLI version identifier (e.g., cornerstone-cli-0.53)"
          scope:
            type: string
            description: "Space-separated scopes. Default: 'projects:read projects:write'"
            default: "projects:read projects:write"
Responses:
  200:
    schema:
      type: object
      properties:
        device_code:
          type: string
          description: Opaque code for CLI polling
        user_code:
          type: string
          description: Short human-readable code (e.g., "XKCD-4729") displayed in browser
        verification_uri:
          type: string
          description: "https://<cornerstone-host>/activate"
        verification_uri_complete:
          type: string
          description: URI with user_code pre-filled
        expires_in:
          type: integer
          description: Seconds until device_code expires (default 900)
        interval:
          type: integer
          description: Polling interval in seconds (default 5)
  429:
    description: Rate limit exceeded
```

**FM-13 Mitigation:** The `verification_uri_complete` URL is the safe path. The callback flow
(automatic redirect to `localhost:<ephemeral-port>`) MUST be attempted first by the CLI. The
manual paste path (showing the API key in terminal) is the fallback only when localhost callback
fails. The server NEVER includes the API key in the `verification_uri_complete` URL; the key is
delivered only via the callback redirect or the polling endpoint after authentication completes.

### 5.3 `GET /api/v1/auth/device/token`

Polling endpoint. CLI polls at `interval` seconds until token is ready.

```yaml
GET /api/v1/auth/device/token
Query parameters:
  device_code:
    type: string
    required: true
  client_id:
    type: string
    required: true
Responses:
  200:
    description: Authentication complete
    schema:
      type: object
      properties:
        access_token:
          type: string
          description: Scoped API key
        token_type:
          type: string
          enum: [Bearer]
        expires_in:
          type: integer
          description: Seconds until token expires (default 86400 * 90 = 90 days)
        scope:
          type: string
  202:
    description: Pending — user has not completed IdP authentication yet
    schema:
      type: object
      properties:
        error:
          type: string
          enum: [authorization_pending]
  400:
    description: Device code expired or invalid
    schema:
      type: object
      properties:
        error:
          type: string
          enum: [expired_token, invalid_grant, slow_down]
```

`slow_down` is returned if the CLI polls faster than `interval`. The server doubles the required
interval on each `slow_down` response (exponential backoff enforcement).

### 5.4 `GET /api/v1/starters`

Returns available starter names and metadata. Requires a valid API key.

```yaml
GET /api/v1/starters
Headers:
  Authorization: Bearer <api-key>
Responses:
  200:
    schema:
      type: object
      properties:
        starters:
          type: array
          items:
            type: object
            properties:
              name:
                type: string
              description:
                type: string
              version:
                type: string
              source:
                type: string
                enum: [community, org-override]
              variables:
                type: array
                items:
                  type: string
                description: Required template variables
```

Org-override starters shadow community starters of the same name. The `starter_registry.py` service
fetches community starters from `https://github.com/<community-starters-repo>` using sparse
checkout (same mechanism as skills sync, ADR-0031). Org overrides live in a private Git repo
configured at deploy time.

### 5.5 `POST /api/v1/projects/init`

Core endpoint. Creates the Git repository, prepares secrets, returns config to CLI.
Requires a valid API key with `projects:write` scope.

```yaml
POST /api/v1/projects/init
Headers:
  Authorization: Bearer <api-key>
Request:
  body:
    application/json:
      schema:
        type: object
        required: [starter, project_name, org]
        properties:
          starter:
            type: string
            description: Name of the starter to use (must be in GET /api/v1/starters)
          project_name:
            type: string
            pattern: "^[a-z][a-z0-9-]{2,62}$"
            description: Slug used as repo name and project identifier
          org:
            type: string
            description: Organization slug (must match the token's org claim)
          description:
            type: string
          visibility:
            type: string
            enum: [private, internal, public]
            default: private
          extra_collaborators:
            type: array
            items:
              type: string
            description: List of IdP emails to add as collaborators
Responses:
  201:
    description: Project initialized
    schema:
      type: object
      properties:
        project_id:
          type: string
          description: UUID of the created project record
        git_url:
          type: string
          description: Clone URL of the newly created repository
        skill_urls:
          type: object
          additionalProperties:
            type: string
          description: |
            Map of capability name to URL.
            Example: {"common": "https://.../agents/common.tar.gz"}
        env_vars:
          type: object
          additionalProperties:
            type: string
          description: |
            Non-secret env vars to inject into .env.
            Secrets are NOT returned here (FM-13 safety).
        mcp_config:
          type: object
          description: |
            Partial MCP connector config to merge into .cornerstone.
            Includes gateway base URL and per-backend routes.
  409:
    description: Project name already taken in this org
  422:
    description: Starter not found or project_name fails validation
  403:
    description: Token does not have projects:write scope
```

**Cold-start logic:** When the org template repo does not exist (first project in an org), the server:
1. Fetches the community version of the requested starter from the community repo.
2. Applies org-level template overrides (org name, domain placeholders).
3. Creates the Git repo via the Git provider API.
4. Pushes the scaffolded content.
5. Stores the mapping in the `projects` table.

---

## 6. PostgreSQL Schema

```sql
-- migrations/V001__initial_schema.sql

CREATE TABLE projects (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug        VARCHAR(64) NOT NULL,
    org         VARCHAR(128) NOT NULL,
    template    VARCHAR(64) NOT NULL,
    status      VARCHAR(32) NOT NULL DEFAULT 'initializing',
                -- states: initializing | ready | failed | archived
    git_url     TEXT,
    git_provider VARCHAR(32) NOT NULL DEFAULT 'github',
                -- values: github | gitlab | gitea
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  TEXT NOT NULL,  -- email from IdP token
    UNIQUE(slug, org)
);

CREATE INDEX idx_projects_org ON projects(org);
CREATE INDEX idx_projects_status ON projects(status);

CREATE TABLE access_tokens (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash   CHAR(64) NOT NULL UNIQUE,
                 -- SHA-256 of the raw token; raw token never stored
    user_email   TEXT NOT NULL,
    org          TEXT NOT NULL,
    scope        TEXT NOT NULL,  -- space-separated scopes
    template_acl TEXT[],         -- NULL = all starters; non-NULL = allowlist
    issued_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at   TIMESTAMPTZ NOT NULL,
    revoked_at   TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ
);

CREATE INDEX idx_tokens_hash ON access_tokens(token_hash);
CREATE INDEX idx_tokens_user ON access_tokens(user_email, org);

CREATE TABLE device_codes (
    device_code   TEXT PRIMARY KEY,
    user_code     TEXT NOT NULL UNIQUE,
    client_id     TEXT NOT NULL,
    scope         TEXT NOT NULL,
    status        VARCHAR(32) NOT NULL DEFAULT 'pending',
                  -- pending | authorized | consumed | expired
    user_email    TEXT,           -- populated after IdP callback
    org           TEXT,
    idp_groups    TEXT[],
    issued_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at    TIMESTAMPTZ NOT NULL,
    interval_sec  INTEGER NOT NULL DEFAULT 5
);

CREATE INDEX idx_device_codes_user_code ON device_codes(user_code);
```

---

## 7. RBAC Model

Token scoping is enforced at two levels:

**Level 1 — Scope claims:** Each token carries space-separated scopes. Current defined scopes:
- `projects:read` — may call `GET /api/v1/starters`
- `projects:write` — may call `POST /api/v1/projects/init`
- `admin` — may revoke tokens, view all projects in org

**Level 2 — Template ACL:** `access_tokens.template_acl` is a PostgreSQL text array. When non-NULL,
the token may only use starters in that list. This is populated at token issuance time based on the
IdP group membership at login: `rbac.py` maps IdP groups (e.g., `<org>-devs`, `<org>-infra`) to
starter allowlists defined in `rbac_config.yaml` (deploy-time config, not stored in DB).

```yaml
# rbac_config.yaml — deploy-time, not committed with credentials
group_mappings:
  - group: "<org>-developers"
    allowed_starters: ["api", "mcp", "base"]
    scopes: ["projects:read", "projects:write"]
  - group: "<org>-platform"
    allowed_starters: null   # null = all starters
    scopes: ["projects:read", "projects:write", "admin"]
  - group: "<org>-readonly"
    allowed_starters: []
    scopes: ["projects:read"]
```

---

## 8. Git Org Integration

The `git_org.py` service abstracts over Git providers. The interface:

```python
from typing import Protocol

class GitOrgAdapter(Protocol):
    async def create_repo(
        self,
        org: str,
        name: str,
        description: str,
        visibility: str,  # "private" | "internal" | "public"
    ) -> str:
        """Returns clone URL of the created repo."""
        ...

    async def add_collaborator(
        self,
        org: str,
        repo: str,
        user_email: str,
        permission: str,  # "read" | "write" | "admin"
    ) -> None: ...

    async def push_scaffold(
        self,
        clone_url: str,
        local_path: Path,
        commit_message: str,
    ) -> None: ...
```

`GitHubAdapter` is the v1 implementation using `httpx` and the GitHub REST API v3. The PAT used for
GitHub calls is loaded from the deployer's secret store, never hardcoded. A `GitLabAdapter` skeleton
should be included for completeness but may be left unimplemented (raise `NotImplementedError`).

---

## 9. Credential Security

The CLI stores credentials after successful Device Flow as follows:

```python
# cornerstone/cli/auth.py
import stat
from pathlib import Path

CREDENTIALS_PATH = Path.home() / ".cornerstone" / "credentials"

def store_credentials(server_url: str, api_key: str) -> None:
    CREDENTIALS_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    CREDENTIALS_PATH.write_text(
        f"[default]\nserver_url = {server_url}\napi_key = {api_key}\n",
        encoding="utf-8",
    )
    CREDENTIALS_PATH.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0o600
```

The API key in `access_tokens.token_hash` is stored as SHA-256 of the raw token. The raw token is
generated as 32 random bytes (base64url-encoded, 43 chars). The server issues it once (on first
successful poll of `/api/v1/auth/device/token`), and never returns it again.

**Token rotation:** A client may call `POST /api/v1/auth/device/code` again at any time to rotate.
The old token is not automatically revoked; an `admin`-scoped token may revoke by hash.

---

## 10. Deployment

### Minimal (VPS, single-node)

```yaml
# compose.yml — generated by `base` starter
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: <cs-db-name>
      POSTGRES_USER: <cs-db-user>
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - pgdata:/var/lib/postgresql/data
    secrets:
      - db_password

  api:
    image: <cs-server-image>:<tag>
    environment:
      DATABASE_URL: postgresql+asyncpg://<cs-db-user>@db/<cs-db-name>
      CS_GITHUB_PAT_SECRET: /run/secrets/github_pat
      CS_IDP_USERINFO_URL: <idp-userinfo-endpoint>
      CS_JWT_SECRET_FILE: /run/secrets/jwt_secret
    depends_on: [db]
    secrets:
      - db_password
      - github_pat
      - jwt_secret

secrets:
  db_password:
    file: ./secrets/db_password.txt
  github_pat:
    file: ./secrets/github_pat.txt
  jwt_secret:
    file: ./secrets/jwt_secret.txt

volumes:
  pgdata:
```

### Production

Use the same image in Cloud Run, GKE, or ECS. Replace file-mounted secrets with the platform's
native secret manager. The `base` starter includes a `deploy/gcp/` directory with a Cloud Run
service YAML template and a Cloud Build trigger config, both with `<placeholder>` values.

---

## 11. Security Requirements

- All endpoints are HTTPS-only. The server MUST refuse HTTP connections (307 redirect or TCP reset).
- Rate limiting on `/api/v1/auth/device/code`: 10 req/IP/min, 50 req/IP/hour.
- Rate limiting on `/api/v1/auth/device/token`: 1 req/device_code/5s (enforced via `slow_down`).
- The `user_code` displayed in the browser is 8 characters (letters + digits), case-insensitive,
  excluding visually ambiguous chars (O, 0, I, l). Entropy: ~38 bits. Expires in 15 minutes.
- Secrets (PAT, JWT signing key) are never logged. The FastAPI app MUST configure a log filter that
  redacts any field containing `token`, `key`, `secret`, `password`, or `credential`.
- CORS: restricted to `https://<cornerstone-host>` for the browser activation page. The API does
  not need CORS headers (CLI access is not browser-based).

---

## 12. Testing Requirements

- Unit test coverage: ≥ 90% line coverage (`pytest-cov`).
- Integration tests run against a real PostgreSQL instance (use `pytest-asyncio` + `testcontainers`).
- Integration test coverage must include:
  - Full Device Flow happy path: initiate → poll (authorization_pending) → IdP callback → poll
    (token returned) → use token to call `/api/v1/projects/init`.
  - Token expiry: device code expires mid-poll, verify 400 + `expired_token`.
  - Slow-down enforcement: poll twice faster than interval, verify `slow_down` response.
  - RBAC: token with `projects:read` scope cannot call `POST /api/v1/projects/init`.
  - Template ACL: token with `allowed_starters: ["api"]` cannot scaffold an `mcp` project.
  - Cold start: `POST /api/v1/projects/init` with a starter that has no org repo yet.
  - Rate limit: 11th request in 60 seconds returns 429.

---

## 13. Open Questions (for ADR phase)

1. Which IdP adapter protocol to support first: OIDC userinfo endpoint or SAML assertion?
2. Should device codes use a database table (current design) or Redis TTL keys?
3. Multi-org support: is a single deployment expected to serve multiple orgs, or is one deployment
   per org the intended topology?
4. GitHub App vs. PAT for Git org integration: Apps have better audit trails but more setup friction.
5. Localhost callback port: should the CLI bind to a fixed port (e.g., 9517) or a random ephemeral
   port? Fixed is predictable; random avoids conflicts.

---

## 14. References

- `docs/architecture/device_enrolement.mermaid` — Device Flow sequence diagram
- `docs/architecture/bootstrap.mermaid` — System bootstrap flow
- RFC 8628 — OAuth 2.0 Device Authorization Grant
- ADR-0031 — Sparse-checkout sync (skill URL delivery mechanism)
- ADR-0063 — Cornerstone MCP registration (Crisol integration)
- `fm-02-rbac-workspace-groups.md` — Crisol Gateway RBAC (parallel dependency)
