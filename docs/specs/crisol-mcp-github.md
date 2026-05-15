# Spec: deagentic/crisol-mcp-github

| Field | Value |
|---|---|
| **Repository** | `deagentic/crisol-mcp-github` |
| **Starter** | `mcp` |
| **Wave** | 2 |
| **Status** | Active — normalisation required |
| **Related ADRs** | ADR-0042, ADR-0049, ADR-0050, ADR-0052, ADR-0063, ADR-0083, ADR-0085, ADR-0086, ADR-0087 |

---

## 1. Purpose

`crisol-mcp-github` exposes the GitHub API as an MCP tool surface for AI agents. Agents use it to inspect repositories, issues, pull requests, and file contents without needing direct GitHub credentials. Access is mediated through the crisol-gateway, which enforces organisational identity and tool-level authorisation before any call reaches this backend.

The service combines two components:

- **github-mcp-server** (upstream, NOT forked) — the official GitHub MCP server binary, which speaks the stdio MCP transport.
- **supergateway** — a bridge process that translates between HTTP Streamable transport (what the crisol-gateway sends) and stdio (what github-mcp-server expects).

This is an intentional architectural pattern: the MCP specification requires HTTP Streamable transport for networked deployments, but github-mcp-server is designed as a local stdio process. Supergateway provides the adapter without requiring a fork of the upstream server.

---

## 2. Architecture

```mermaid
graph LR
    subgraph gateway["crisol-gateway"]
        AG[AgentGateway]
    end

    subgraph cloudrun["Cloud Run — crisol-mcp-github"]
        SG[supergateway\nHTTP Streamable -> stdio]
        GH[github-mcp-server\nstdio MCP process]
    end

    subgraph github["GitHub API"]
        API[api.github.com]
    end

    AG -->|HTTP POST /github/...| SG
    SG -->|stdin JSON-RPC| GH
    GH -->|stdout JSON-RPC| SG
    SG -->|HTTP response| AG
    GH -->|HTTPS + GITHUB_TOKEN| API
```

### 2.1 Why supergateway

The MCP specification (2025-03-26 and later) defines two transports: stdio (for local processes) and HTTP Streamable (for networked services). Cloud Run exposes an HTTP endpoint. Agents behind crisol-gateway speak HTTP Streamable. `github-mcp-server` speaks only stdio.

Supergateway is a small Go binary that:

1. Binds an HTTP server on `0.0.0.0:$PORT`.
2. On each incoming MCP request, spawns `github-mcp-server` as a child process (or keeps a persistent process pool, depending on version).
3. Writes the JSON-RPC request to the child's stdin.
4. Reads the JSON-RPC response from stdout.
5. Returns the response over HTTP.

This keeps `github-mcp-server` at the upstream version without modification. When GitHub releases a new version of their MCP server, this service only needs to update the binary reference in the `Dockerfile`.

### 2.2 GITHUB_TOKEN handling

`github-mcp-server` requires a `GITHUB_TOKEN` environment variable. This token must:

- Be a GitHub App installation token or a fine-grained PAT scoped to the repositories the organisation wants agents to access.
- Be stored in Google Secret Manager at `projects/<org>-mcp-prj-<env>/secrets/github-mcp-token/versions/latest`.
- Be injected into the Cloud Run service via the `--set-secrets` Cloud Run deployment flag (never baked into the image or committed to the repository).
- Be rotated on a schedule defined in the organisation's key-management policy.

The Cloud Run service identity (a dedicated service account) must have `roles/secretmanager.secretAccessor` on the specific secret resource. IAM bindings are declared in `infrastructure/iam.tf` (Terraform) or equivalent IaC files in the repository.

### 2.3 Container startup sequence

```
ENTRYPOINT: supergateway --port $PORT --command "github-mcp-server stdio"
```

The `Dockerfile` pins both binaries to specific versions:

```dockerfile
FROM golang:<go-version>-alpine AS build-supergateway
# ... build supergateway binary

FROM ghcr.io/github/github-mcp-server:<upstream-version> AS github-mcp

FROM debian:bookworm-slim
COPY --from=build-supergateway /supergateway /usr/local/bin/supergateway
COPY --from=github-mcp /github-mcp-server /usr/local/bin/github-mcp-server
EXPOSE 8080
ENTRYPOINT ["supergateway", "--port", "8080", "--command", "github-mcp-server stdio"]
```

---

## 3. Interface Contracts

### 3.1 Health endpoint

```
GET /health
```

Response (200 OK):

```json
{"status": "ok", "version": "<semver>"}
```

This endpoint must respond without requiring the `X-Pomerium-Jwt-Assertion` header. It is used by:

- Cloud Run liveness probe (configured in the service YAML).
- The gateway team's post-deploy smoke test.
- The `crisol-register` CI job's pre-registration connectivity check.

### 3.2 MCP protocol endpoints

All standard MCP endpoints are served under the gateway route prefix `/<mcp-name>`:

```
POST /<mcp-name>/           → MCP initialize
POST /<mcp-name>/tools/list → list available tools
POST /<mcp-name>/tools/call → invoke a tool
```

The JWT assertion header is forwarded from AgentGateway. Supergateway does not validate the JWT — that validation occurs in AgentGateway before the request reaches this service.

### 3.3 Catalog manifest — `catalog/github-mcp.yaml`

The catalog schema is defined in the gateway spec at [crisol-gateway.md — Catalog schema](./crisol-gateway.md#31-catalog-schema----catalogname-mcpyaml). The manifest for this service:

```yaml
name: "github-mcp"
owner: "<gateway-team-slug>"
repo: "https://github.com/<org>/crisol-mcp-github"
description: "GitHub API MCP surface for AI agents"

security_audit:
  status: pending
  last_run_sha: ""
  last_run_date: ""

cloudRun:
  service: "crisol-mcp-github"
  region: "<gcp-region>"
  project: "<org>-mcp-prj-<env>"
  ingress: internal-and-cloud-load-balancing
  allowUnauthenticated: false

route: "/github"

tools_allowlist:
  # Read-only tools — available to all organisational users
  - get_file_contents
  - search_repositories
  - list_branches
  - get_commit
  - list_pull_requests
  - get_pull_request
  - list_issues
  - get_issue
  - search_code
  - get_me
  # Write tools — NOT in this allowlist by default.
  # Adding write tools requires security sign-off and explicit approver RBAC.

rbac:
  reader:
    description: "Read-only GitHub access for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - get_file_contents
      - search_repositories
      - list_branches
      - get_commit
      - list_pull_requests
      - get_pull_request
      - list_issues
      - get_issue
      - search_code
      - get_me

secrets:
  - "projects/<org>-mcp-prj-<env>/secrets/github-mcp-token/versions/latest"

env:
  LOG_LEVEL: "info"
```

**Write tools policy:** Tools that mutate GitHub state (create issue, merge PR, push commit) must NOT be added to `tools_allowlist` without:

1. An approved security sign-off documented in the `adrs` ledger branch.
2. An explicit `rbac.writer` block with a named email list (not a domain wildcard).
3. A catalog PR review from the gateway team security lead.

### 3.4 MCP request/response examples

**tools/list (initialize + list):**

```json
// Request
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list",
  "params": {}
}

// Response
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "get_file_contents",
        "description": "Get the contents of a file in a GitHub repository",
        "inputSchema": {
          "type": "object",
          "properties": {
            "owner": {"type": "string"},
            "repo": {"type": "string"},
            "path": {"type": "string"},
            "ref": {"type": "string"}
          },
          "required": ["owner", "repo", "path"]
        }
      }
    ]
  }
}
```

**tools/call — whoami (identity pass-through test):**

```json
// Request
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "get_me",
    "arguments": {}
  }
}

// Response
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"login\": \"<github-app-bot>\", ...}"
      }
    ]
  }
}
```

---

## 4. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → build-docker → tests → roundtrip → crisol-register → SonarQube |
| Test coverage | >= 90% on health endpoint, initialize, tools/list, tools/call routing, JWT pass-through |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 4.1 Test surface

```
tests/
  test_health.py              # GET /health returns 200 {"status":"ok"}
  test_mcp_initialize.py      # POST /github/ with initialize method returns capabilities
  test_tools_list.py          # tools/list returns only allowlisted tools
  test_tools_call_whoami.py   # tools/call get_me returns structured response
  test_jwt_passthrough.py     # request without valid JWT is rejected by supergateway with 401
  test_docker_build.py        # (slow) docker build succeeds; no unpinned layers
```

**Roundtrip test:** The CI `roundtrip` job spins up the container locally using Docker Compose, calls `GET /health`, calls `tools/list`, and verifies the allowlist subset is returned. This test runs against the actual `github-mcp-server` binary, using a test-scoped GitHub App installation token stored as a GitHub Actions secret (`GITHUB_MCP_TEST_TOKEN`).

### 4.2 `crisol-register` CI job

Follows the shape defined in [crisol-gateway.md — crisol-register CI job](./crisol-gateway.md#7-crisol-register-ci-job-requirements-adr-0087). The manifest path is `catalog/github-mcp.yaml`.

**FM-07 applies:** This job MUST NOT use `continue-on-error: true`.

---

## 5. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-07 | `crisol-register` job must fail loudly if gateway unreachable | Open | CI lint rule rejects `continue-on-error` in this job. See gateway spec section 7. | MCP team |

---

## 6. Implementation Checklist

### Repository bootstrap

- [ ] Run `cornerstone new mcp --name crisol-mcp-github` to scaffold the repository
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring stdio bridge architecture
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Containerisation

- [ ] Pin `github-mcp-server` to a specific upstream version tag in `Dockerfile`
- [ ] Pin `supergateway` to a specific version tag or commit SHA
- [ ] Add Dependabot or Renovate config to track upstream version bumps
- [ ] Validate container starts cleanly: `docker run --rm -e GITHUB_TOKEN=test <image> /health`

### Secret management

- [ ] Create Secret Manager secret `github-mcp-token` in `<org>-mcp-prj-<env>`
- [ ] Bind Cloud Run service account to `roles/secretmanager.secretAccessor`
- [ ] Document rotation schedule in `adrs` ledger branch

### Catalog

- [ ] Create `catalog/github-mcp.yaml` using schema from gateway spec
- [ ] Populate `tools_allowlist` with read-only tools only
- [ ] Confirm `allowUnauthenticated: false`
- [ ] Obtain security sign-off before adding any write tools

### Quality gates

- [ ] Pre-commit hooks installed (ruff, ruff-format, ADR gate, public-safety, hexagonal, cognitive-complexity)
- [ ] Roundtrip test implemented against real github-mcp-server binary
- [ ] SonarQube project created; quality gate >= 90% coverage
- [ ] `crisol-register` job added to CI; `continue-on-error` absent

### FM resolution

- [ ] FM-07: Confirm `continue-on-error` is absent from `crisol-register` job; add CI lint rule

---

## 7. Upstream Version Management

`github-mcp-server` is not forked — it is consumed as a pre-built binary from the upstream GitHub Container Registry. This is intentional: the tool behaviour is entirely upstream's responsibility. The service owns only the bridge layer (supergateway + container composition).

**Version bump procedure:**

1. A Dependabot or Renovate PR is opened against the `Dockerfile` when a new `github-mcp-server` version is released.
2. The PR triggers a full CI run including the roundtrip test against the new binary version.
3. If the roundtrip test passes and the `tools/list` response still contains all allowlisted tools, the PR can be merged.
4. If tools have been added or removed upstream, the `tools_allowlist` in `catalog/github-mcp.yaml` must be updated and a new catalog PR opened to the gateway repo.

**Never pin to `latest`:** The `Dockerfile` must always pin to a specific version tag (e.g., `ghcr.io/github/github-mcp-server:v1.2.3`). The pre-commit hexagonal check includes a custom rule that blocks `FROM ...:latest` lines.

---

## 8. GitHub App vs Personal Access Token

The `GITHUB_TOKEN` injected into `github-mcp-server` should be a GitHub App installation token rather than a Personal Access Token (PAT), because:

- GitHub App tokens are scoped to specific repositories and expire after 1 hour (auto-rotated).
- PATs are long-lived, organisation-wide, and tied to a human user account.
- GitHub App tokens are auditable under the App identity, not a person's identity.

**GitHub App setup:**

1. Create a GitHub App in the organisation settings.
2. Grant the App only the minimum repository permissions needed for the allowlisted tools (Contents: read, Pull Requests: read, Issues: read).
3. Install the App on the repositories that agents need to access.
4. Store the App private key in Secret Manager. A sidecar process or startup script generates a short-lived installation token and writes it to the `GITHUB_TOKEN` environment variable at container startup.

Until a GitHub App is configured, a fine-grained PAT scoped to specific repositories is acceptable for development. PATs must not be used in production without a documented exception in the `adrs` ledger branch.

---

## 9. Allowlist Tool Extension Protocol

When the platform team or a team member wants to add a new tool to `tools_allowlist`:

1. Confirm the tool exists in the upstream `github-mcp-server` by checking the upstream changelog or running `tools/list` against the deployed container.
2. Classify the tool: read (safe) or write (requires security sign-off).
3. If write: open a discussion in `deagentic/crisol-gateway` to obtain security sign-off before any catalog PR.
4. Update `catalog/github-mcp.yaml`: add the tool to `tools_allowlist` and the appropriate `rbac` block.
5. Open a `crisol-register` CI run manually (`workflow_dispatch`) or wait for the next merge to `main`.
6. The gateway team reviews the catalog PR. If the tool is a write tool, the security sign-off document must be linked in the PR description.

**Tools that will never be allowlisted without an org-wide policy decision:**

- `push_files` — commits to the default branch
- `create_or_update_file` — writes to any branch
- `delete_file` — deletes content
- `merge_pull_request` — merges PRs without human review
