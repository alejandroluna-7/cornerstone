# Spec: deagentic/crisol-context-mcp

| Field | Value |
|---|---|
| **Repository** | `deagentic/crisol-context-mcp` |
| **Starter** | `mcp` |
| **Wave** | 2 |
| **Status** | Active — normalisation required |
| **Related ADRs** | ADR-0042, ADR-0049, ADR-0050, ADR-0052, ADR-0063, ADR-0083, ADR-0085, ADR-0086, ADR-0087 |

---

## 1. Purpose

`crisol-context-mcp` democratises access to corporate knowledge for AI agents. It provides a structured read/write surface over functional-area context documents: policies, process summaries, operational notes, team references, and any structured knowledge that teams want agents to be aware of.

The backend storage is a GitHub repository (configured via `CONTEXT_MCP_TARGET_REPO`). Every context document is a Markdown file in that repository. This makes the knowledge base auditable, reviewable via pull requests, and naturally versioned. Agents interact through seven MCP tools with RBAC enforced at the tool level by the crisol-gateway.

This service is intentionally separate from the `keystone/` KDB submodule. The KDB is the engineering knowledge layer (ADRs, skills, patterns). `crisol-context-mcp` is the operational knowledge layer (functional-area context documents for non-engineering teams).

---

## 2. Architecture

```mermaid
graph LR
    subgraph gateway["crisol-gateway"]
        AG[AgentGateway\nCEL RBAC]
    end

    subgraph cloudrun["Cloud Run — crisol-context-mcp"]
        SVC[FastAPI + MCP tools]
    end

    subgraph storage["GitHub — CONTEXT_MCP_TARGET_REPO"]
        REPO[context documents\nMarkdown files]
        PR[Pull Requests\napproval workflow]
    end

    AG -->|HTTP + JWT| SVC
    SVC -->|GITHUB_TOKEN\nread/write| REPO
    SVC -->|propose_context| PR
```

### 2.1 GitHub-backed storage

Context documents are stored as Markdown files in `CONTEXT_MCP_TARGET_REPO` (a private GitHub repository). The directory structure follows functional areas:

```
context/
  hr/
    onboarding-process.md
    vacation-policy.md
  finance/
    expense-report-procedure.md
  legal/
    data-processing-agreement.md
  operations/
    plant-contact-list.md
```

Each document has a YAML front matter block:

```yaml
---
area: hr                    # functional area slug
title: "Onboarding Process"
status: approved            # pending | approved | deprecated
owner: "<team-email>"
last_updated: "2026-04-01"
approved_by: "<approver-email>"
---
```

The `GITHUB_TOKEN` used by this service must have `repo` scope on `CONTEXT_MCP_TARGET_REPO`. It is stored in Secret Manager (see section 3.3).

### 2.2 Tool execution model

Each tool maps to a GitHub API operation:

| Tool | GitHub operation | Minimum role |
|---|---|---|
| `listar_contexto` | `GET /repos/.../contents/context/<area>/` | reader |
| `leer_contexto` | `GET /repos/.../contents/context/<area>/<file>` | reader |
| `buscar_contexto` | `GET /search/code?q=...+repo:<target-repo>` | reader |
| `historial_contexto` | `GET /repos/.../commits?path=context/<area>/<file>` | reader |
| `pendientes_de_aprobacion` | `GET /repos/.../pulls?state=open&label=context-proposal` | contributor |
| `proponer_contexto` | Opens a PR with new/updated document | contributor |
| `aprobar_contexto` | Merges the PR after review | approver |

---

## 3. Interface Contracts

### 3.1 Tool definitions

**`listar_contexto`** — list context documents by functional area.

```json
// Input schema
{
  "area": "<functional-area-slug>",   // required
  "status": "approved"                // optional filter: pending | approved | deprecated
}

// Output
{
  "documents": [
    {
      "area": "hr",
      "filename": "onboarding-process.md",
      "title": "Onboarding Process",
      "status": "approved",
      "last_updated": "2026-04-01"
    }
  ]
}
```

**`leer_contexto`** — read a specific context document.

```json
// Input
{"area": "hr", "filename": "onboarding-process.md"}

// Output
{
  "area": "hr",
  "filename": "onboarding-process.md",
  "title": "Onboarding Process",
  "status": "approved",
  "content": "<full markdown body>",
  "owner": "<team-email>",
  "approved_by": "<approver-email>",
  "last_updated": "2026-04-01"
}
```

**`buscar_contexto`** — full-text search across all context documents.

```json
// Input
{"query": "expense report limit", "area": "finance"}

// Output
{
  "results": [
    {
      "area": "finance",
      "filename": "expense-report-procedure.md",
      "title": "Expense Report Procedure",
      "snippet": "...expense reports over <limit> require director approval...",
      "score": 0.87
    }
  ]
}
```

**`historial_contexto`** — git commit history for a document.

```json
// Input
{"area": "hr", "filename": "onboarding-process.md", "limit": 10}

// Output
{
  "history": [
    {
      "sha": "<commit-sha>",
      "message": "Update onboarding checklist for 2026",
      "author": "<email>",
      "date": "2026-03-15T10:30:00Z"
    }
  ]
}
```

**`pendientes_de_aprobacion`** — list context proposals awaiting approver review.

```json
// Input (no required fields)
{"area": "finance"}   // optional filter

// Output
{
  "pending": [
    {
      "pr_number": 42,
      "title": "feat(context): add Q2 budget approval process",
      "author": "<contributor-email>",
      "area": "finance",
      "created_at": "2026-05-10T14:00:00Z",
      "url": "https://github.com/<org>/<context-repo>/pull/42"
    }
  ]
}
```

**`proponer_contexto`** — propose a new or updated context document (opens a PR).

```json
// Input
{
  "area": "finance",
  "filename": "q2-budget-process.md",
  "title": "Q2 Budget Approval Process",
  "content": "## Overview\n\nThis document describes...",
  "description": "Adding Q2 budget process documentation per CFO request"
}

// Output
{
  "pr_number": 43,
  "pr_url": "https://github.com/<org>/<context-repo>/pull/43",
  "branch": "context/finance-q2-budget-process-<timestamp>",
  "status": "pending_review"
}
```

**`aprobar_contexto`** — approve and merge a pending context proposal (approver role only).

```json
// Input
{"pr_number": 43, "comment": "Reviewed with CFO. Approved."}

// Output
{
  "merged": true,
  "sha": "<merge-commit-sha>",
  "merged_at": "2026-05-14T09:00:00Z"
}
```

### 3.2 RBAC definitions

| Role | Description | CEL expression | Permitted tools |
|---|---|---|---|
| reader | Any authenticated organisational user | `jwt.claims.email.endsWith("@<org-domain>")` | listar, leer, buscar, historial |
| contributor | Any authenticated organisational user (same as reader by default) | `jwt.claims.email.endsWith("@<org-domain>")` | + pendientes, proponer |
| approver | Explicit named individuals only | `jwt.claims.email in ["<approver-a>@<org-domain>", "<approver-b>@<org-domain>"]` | + aprobar |

Note: reader and contributor share the same CEL expression by default. If the organisation needs to restrict proposal rights to a subset of users, the contributor CEL expression must be updated in `catalog/context-mcp.yaml` and reviewed via the gateway catalog PR process.

### 3.3 Catalog manifest — `catalog/context-mcp.yaml`

```yaml
name: "context-mcp"
owner: "<platform-team-slug>"
repo: "https://github.com/<org>/crisol-context-mcp"
description: "Corporate knowledge context MCP for AI agents"

security_audit:
  status: pending
  last_run_sha: ""
  last_run_date: ""

cloudRun:
  service: "crisol-context-mcp"
  region: "<gcp-region>"
  project: "<org>-mcp-prj-<env>"
  ingress: internal-and-cloud-load-balancing
  allowUnauthenticated: false

route: "/context"

tools_allowlist:
  - listar_contexto
  - leer_contexto
  - buscar_contexto
  - historial_contexto
  - pendientes_de_aprobacion
  - proponer_contexto
  - aprobar_contexto

rbac:
  reader:
    description: "Read access for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - listar_contexto
      - leer_contexto
      - buscar_contexto
      - historial_contexto
  contributor:
    description: "Proposal rights for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - pendientes_de_aprobacion
      - proponer_contexto
  approver:
    description: "Merge rights — explicit approver list"
    cel: 'jwt.claims.email in ["<approver-a>@<org-domain>", "<approver-b>@<org-domain>"]'
    tools:
      - aprobar_contexto

secrets:
  - "projects/<org>-mcp-prj-<env>/secrets/context-mcp-github-token/versions/latest"

env:
  CONTEXT_MCP_TARGET_REPO: "<org>/<context-documents-repo>"
  CONTEXT_MCP_DEFAULT_BRANCH: "main"
  LOG_LEVEL: "info"
```

### 3.4 Environment variables

| Variable | Required | Description |
|---|---|---|
| `GITHUB_TOKEN` | Yes | GitHub token with `repo` scope on `CONTEXT_MCP_TARGET_REPO`. Injected from Secret Manager. |
| `CONTEXT_MCP_TARGET_REPO` | Yes | `<org>/<repo>` slug of the context documents repository. |
| `CONTEXT_MCP_DEFAULT_BRANCH` | Yes | Branch to read from and merge into. Default: `main`. |
| `LOG_LEVEL` | No | Logging verbosity. Default: `info`. |

---

## 4. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → tests → roundtrip → crisol-register → SonarQube |
| Test coverage | >= 90% on all seven tools, RBAC enforcement, GitHub API error handling |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 4.1 Test surface

```
tests/
  test_listar_contexto.py         # lists documents by area; filters by status
  test_leer_contexto.py           # reads document content; returns 404-equivalent on missing
  test_buscar_contexto.py         # search returns ranked results; empty query returns error
  test_historial_contexto.py      # history returns commit list; limit respected
  test_pendientes.py              # lists open PRs with context-proposal label
  test_proponer_contexto.py       # opens PR; branch name is deterministic per area+filename
  test_aprobar_contexto.py        # merges PR; contributor role cannot call this tool (403)
  test_rbac_enforcement.py        # reader cannot call proponer; contributor cannot call aprobar
  test_github_error_handling.py   # GitHub API 4xx/5xx are mapped to structured MCP errors
  test_health.py                  # GET /health returns 200
```

**Roundtrip test:** Uses a test GitHub repository (`CONTEXT_MCP_TEST_REPO` secret) to exercise the full tool chain including PR creation and merge.

### 4.2 `crisol-register` CI job

Follows the shape defined in [crisol-gateway.md — crisol-register CI job](./crisol-gateway.md#7-crisol-register-ci-job-requirements-adr-0087). The manifest path is `catalog/context-mcp.yaml`.

**FM-07 applies:** This job MUST NOT use `continue-on-error: true`.

---

## 5. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-07 | `crisol-register` job must fail loudly if gateway unreachable | Open | CI lint rule rejects `continue-on-error` in this job. See gateway spec section 7. | MCP team |

---

## 6. Implementation Checklist

### Repository bootstrap

- [ ] Run `cornerstone new mcp --name crisol-context-mcp` to scaffold the repository
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring GitHub-backed storage architecture
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Storage repository

- [ ] Create the context documents repository (`<org>/<context-documents-repo>`)
- [ ] Define initial `context/` directory structure with one document per functional area
- [ ] Set up branch protection on `main`: require 1 approver review + CI green before merge

### Tool implementation

- [ ] Implement all seven tools with docstrings declaring input/output schema
- [ ] Implement RBAC guard decorator that reads the JWT claim from the request context
- [ ] Map GitHub API errors to structured MCP error responses with actionable messages

### Secret management

- [ ] Create Secret Manager secret `context-mcp-github-token` in `<org>-mcp-prj-<env>`
- [ ] Bind Cloud Run service account to `roles/secretmanager.secretAccessor`
- [ ] Document token scope requirements: `repo` scope on `CONTEXT_MCP_TARGET_REPO`

### Catalog

- [ ] Create `catalog/context-mcp.yaml` using schema from gateway spec
- [ ] Populate approver list with real email addresses before first deployment
- [ ] Confirm `allowUnauthenticated: false`

### Quality gates

- [ ] Pre-commit hooks installed
- [ ] All seven tools have test coverage >= 90%
- [ ] Roundtrip test implemented against test GitHub repository
- [ ] SonarQube project created; quality gate >= 90% coverage
- [ ] `crisol-register` job added to CI; `continue-on-error` absent

### FM resolution

- [ ] FM-07: Confirm `continue-on-error` is absent from `crisol-register` job
