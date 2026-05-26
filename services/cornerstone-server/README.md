# [skip-adr] governed by ADR-0089

# Cornerstone Server

The CornerStone Server is **Lodge** (`deagentic/lodge`) — a self-hosted FastAPI platform server
that provides authentication (Device Flow), project registration, RBAC, FinOps tracking, and an
MCP catalog.

**Source and full documentation:** <https://github.com/deagentic/lodge>

## Architecture

See [`proposed_architecture/lodge.mermaid`](../../proposed_architecture/lodge.mermaid) for the
internal architecture diagram, and [ADR-0089](../../docs/adr/ADR-0089-lodge-platform-server.md)
for the architectural decision record.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- A GitHub OAuth App (for the default `IDP_PROVIDER=github`)

### 1. Create `.env`

```bash
cp .env.example .env
```

Minimum required variables:

| Variable | Description |
|----------|-------------|
| `POSTGRES_PASSWORD` | PostgreSQL password for the `lodge` user |
| `GITHUB_CLIENT_ID` | GitHub OAuth App client ID |
| `GITHUB_CLIENT_SECRET` | GitHub OAuth App client secret |

Optional:

| Variable | Default | Description |
|----------|---------|-------------|
| `IDP_PROVIDER` | `github` | Identity provider (`github`, `google`, `azure`, `keycloak`) |
| `GITHUB_GATEWAY_REPO` | `deagentic/crisol-gateway` | Repo where MCP catalog PRs are opened |
| `PORT` | `8000` | Host port |
| `MONTHLY_BUDGET_USD` | — | Org-level monthly AI spend budget |

### 2. Start

```bash
docker compose up -d
```

The REST API is available at `http://localhost:8000`.
The dashboard is available at `http://localhost:8000/ui`.

### 3. Wire the CLI

```bash
cornerstone login --server-url http://localhost:8000
```

From this point `cornerstone new`, `cornerstone doctor`, and `cornerstone mcp register`
can communicate with your Lodge instance.

## Deployment

Lodge supports two production deployment targets:

| Target | Workflow |
|--------|---------|
| Google Cloud Run | `deploy-cloudrun.yml` in your Lodge fork |
| Hostinger VPS | `deploy-hostinger.yml` in your Lodge fork |

Both workflows run tests before building and tag images with the git SHA.

## Health Check

```bash
curl http://localhost:8000/v1/healthz
```

`cornerstone doctor` hits this endpoint automatically when a server URL is configured.
