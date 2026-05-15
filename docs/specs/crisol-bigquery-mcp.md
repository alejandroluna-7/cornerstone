# Spec: deagentic/crisol-bigquery-mcp

| Field | Value |
|---|---|
| **Repository** | `deagentic/crisol-bigquery-mcp` |
| **Starter** | `mcp` |
| **Wave** | 3 |
| **Status** | PLANNED — not yet implemented |
| **Related ADRs** | ADR-0042, ADR-0049, ADR-0050, ADR-0052, ADR-0063, ADR-0083, ADR-0085, ADR-0086, ADR-0087 |

---

## 1. Purpose

`crisol-bigquery-mcp` will expose the organisation's BigQuery data warehouse as a controlled MCP tool surface for AI agents. Agents will be able to run read-only queries, discover datasets and tables, inspect schemas, and explain query plans — all without direct access to BigQuery credentials or the ability to modify data.

**This service does not yet exist.** This document is a planning specification. No implementation work should begin until the prerequisites in section 6 are satisfied, particularly the FM-09 threat model review.

### 1.1 Design intent

BigQuery contains production analytics data, financial reporting, and operational metrics. The access model must be strictly read-only by default. Any write capability is deferred and requires an explicit security review cycle before it can be designed, let alone implemented.

The service follows the same pattern as `crisol-mcp-github`: a FastAPI MCP server deployed to Cloud Run, registered with the crisol-gateway via the catalog PR workflow (ADR-0087).

---

## 2. Architecture (Proposed)

```mermaid
graph LR
    subgraph gateway["crisol-gateway"]
        AG[AgentGateway\nCEL RBAC]
    end

    subgraph cloudrun["Cloud Run — crisol-bigquery-mcp"]
        SVC[FastAPI + MCP tools]
        SA[Workload Identity\nService Account]
    end

    subgraph bq["Google BigQuery"]
        DS[Datasets]
        TBL[Tables]
        JOBS[Query Jobs]
    end

    AG -->|HTTP + JWT| SVC
    SA -->|roles/bigquery.dataViewer\nroles/bigquery.jobUser| BQ
    SVC --> DS
    SVC --> TBL
    SVC --> JOBS
```

### 2.1 Authentication to BigQuery

The service must use Workload Identity Federation — no service account JSON key files. The Cloud Run service account is bound to BigQuery IAM roles at the project or dataset level:

- `roles/bigquery.dataViewer` — read data from tables.
- `roles/bigquery.jobUser` — run query jobs.
- `roles/bigquery.metadataViewer` — list datasets, tables, and schema.

Write roles (`roles/bigquery.dataEditor`, `roles/bigquery.dataOwner`) must NOT be granted to the service account without a documented exception approved through the security sign-off process.

### 2.2 Query safety model

All queries executed via `bq_query` must be run with:

- **Read-only mode** (`createDisposition: CREATE_NEVER`, `writeDisposition: WRITE_EMPTY`).
- **Cost cap:** A maximum bytes billed limit (`maximumBytesBilled`) set to a value approved by the data team (placeholder: `<bq-max-bytes-billed>`).
- **Dry-run first:** The service must run a dry-run pass before executing any query. If the dry-run estimated cost exceeds the cap, the query is rejected with a structured error.
- **No DDL/DML:** The service must parse the query and reject any DDL (`CREATE`, `DROP`, `ALTER`) or DML (`INSERT`, `UPDATE`, `DELETE`, `MERGE`) statements before sending to BigQuery.

---

## 3. Interface Contracts (Proposed)

### 3.1 Tool definitions

**`bq_list_datasets`** — list accessible datasets in the configured BigQuery project.

```json
// Input
{
  "project_id": "<gcp-project-id>",   // optional; defaults to service project
  "max_results": 50                   // optional; default 50, max 200
}

// Output
{
  "datasets": [
    {
      "dataset_id": "analytics_gold",
      "project_id": "<gcp-project-id>",
      "location": "US",
      "description": "Gold layer analytics data"
    }
  ]
}
```

**`bq_list_tables`** — list tables in a specific dataset.

```json
// Input
{
  "dataset_id": "analytics_gold",
  "project_id": "<gcp-project-id>",   // optional
  "max_results": 100
}

// Output
{
  "tables": [
    {
      "table_id": "ventas_diarias",
      "dataset_id": "analytics_gold",
      "type": "TABLE",
      "num_rows": 1500000,
      "size_bytes": 45000000,
      "last_modified": "2026-05-13T20:00:00Z"
    }
  ]
}
```

**`bq_get_schema`** — retrieve the schema of a specific table.

```json
// Input
{
  "dataset_id": "analytics_gold",
  "table_id": "ventas_diarias",
  "project_id": "<gcp-project-id>"   // optional
}

// Output
{
  "table": "analytics_gold.ventas_diarias",
  "schema": [
    {
      "name": "fecha",
      "type": "DATE",
      "mode": "REQUIRED",
      "description": "Sale date"
    },
    {
      "name": "monto_total",
      "type": "NUMERIC",
      "mode": "NULLABLE",
      "description": "Total sale amount in MXN"
    }
  ],
  "num_rows": 1500000,
  "partitioning": {"type": "DAY", "field": "fecha"}
}
```

**`bq_query`** — run a read-only SQL query and return results.

```json
// Input
{
  "sql": "SELECT fecha, SUM(monto_total) AS total FROM `<gcp-project-id>.analytics_gold.ventas_diarias` WHERE fecha >= '2026-01-01' GROUP BY fecha ORDER BY fecha",
  "max_results": 100,               // rows to return; default 100, max 1000
  "timeout_ms": 30000               // query timeout; default 30s, max 120s
}

// Output
{
  "rows": [
    {"fecha": "2026-01-01", "total": "150000.50"},
    {"fecha": "2026-01-02", "total": "162000.00"}
  ],
  "total_rows": 90,
  "bytes_processed": 2400000,
  "cache_hit": false,
  "schema": [
    {"name": "fecha", "type": "DATE"},
    {"name": "total", "type": "NUMERIC"}
  ]
}

// Error response (DDL rejected)
{
  "error": {
    "code": "QUERY_REJECTED",
    "message": "DDL statements are not permitted. Detected: CREATE",
    "type": "safety_violation"
  }
}
```

**`bq_explain_query`** — return the query plan without executing the query.

```json
// Input
{
  "sql": "SELECT ...",
  "project_id": "<gcp-project-id>"  // optional
}

// Output
{
  "estimated_bytes_processed": 2400000,
  "estimated_rows_affected": 90,
  "query_plan": [
    {
      "name": "S00: Input",
      "steps": ["READ analytics_gold.ventas_diarias"],
      "records_read": 1500000,
      "parallel_inputs": 4
    }
  ],
  "would_be_cached": false
}
```

### 3.2 RBAC definitions

| Role | Description | CEL expression | Permitted tools |
|---|---|---|---|
| reader | Any authenticated organisational user | `jwt.claims.email.endsWith("@<org-domain>")` | bq_list_datasets, bq_list_tables, bq_get_schema, bq_explain_query |
| analyst | Authenticated users with query permissions (may equal reader initially) | `jwt.claims.email.endsWith("@<org-domain>")` | + bq_query |
| approver | Reserved for future write tools — not yet defined | `jwt.claims.email in ["<approver>@<org-domain>"]` | (none currently) |

Write tools are not defined in this spec. They require a separate security review cycle.

### 3.3 Catalog manifest — `catalog/bigquery-mcp.yaml`

```yaml
name: "bigquery-mcp"
owner: "<data-platform-team-slug>"
repo: "https://github.com/<org>/crisol-bigquery-mcp"
description: "BigQuery read-only MCP surface for AI agents"

security_audit:
  status: pending
  last_run_sha: ""
  last_run_date: ""

cloudRun:
  service: "crisol-bigquery-mcp"
  region: "<gcp-region>"
  project: "<org>-mcp-prj-<env>"
  ingress: internal-and-cloud-load-balancing
  allowUnauthenticated: false

route: "/bigquery"

tools_allowlist:
  - bq_list_datasets
  - bq_list_tables
  - bq_get_schema
  - bq_explain_query
  - bq_query

rbac:
  reader:
    description: "Schema and metadata access for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - bq_list_datasets
      - bq_list_tables
      - bq_get_schema
      - bq_explain_query
  analyst:
    description: "Query execution for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - bq_query

secrets: []   # No secrets — uses Workload Identity Federation

env:
  BQ_DEFAULT_PROJECT: "<gcp-project-id>"
  BQ_MAX_BYTES_BILLED: "<bq-max-bytes-billed>"
  BQ_QUERY_MAX_RESULTS: "100"
  BQ_QUERY_TIMEOUT_MS: "30000"
  LOG_LEVEL: "info"
```

---

## 4. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → tests → roundtrip → crisol-register → SonarQube |
| Test coverage | >= 90% on all five tools, DDL rejection, cost cap enforcement, error handling |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 4.1 Test surface (required before Wave 3 work begins)

```
tests/
  test_bq_list_datasets.py        # lists datasets; pagination respected
  test_bq_list_tables.py          # lists tables; filters by dataset
  test_bq_get_schema.py           # returns schema; unknown table returns structured error
  test_bq_explain_query.py        # dry-run; cost estimate returned without execution
  test_bq_query.py                # valid SELECT executes; DDL rejected; DML rejected
  test_cost_cap.py                # query exceeding BQ_MAX_BYTES_BILLED is rejected pre-execution
  test_rbac_enforcement.py        # reader cannot call bq_query without analyst role (if separated)
  test_workload_identity.py       # service starts without JSON key file; Workload Identity resolves
  test_health.py                  # GET /health returns 200
```

### 4.2 `crisol-register` CI job

Follows the shape defined in [crisol-gateway.md — crisol-register CI job](./crisol-gateway.md#7-crisol-register-ci-job-requirements-adr-0087).

**FM-07 applies:** This job MUST NOT use `continue-on-error: true`.

---

## 5. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-09 | Threat model for BigQuery data access patterns has not been conducted | Blocking | Implementation MUST NOT begin until FM-09 threat model is complete and reviewed by security. See section 6. | Data platform team + Security |
| FM-07 | `crisol-register` job must fail loudly if gateway unreachable | Open | CI lint rule rejects `continue-on-error` in this job. See gateway spec section 7. | MCP team |

---

## 6. Implementation Prerequisites

**None of the following work should begin until these prerequisites are met:**

1. **FM-09 Threat Model:** A documented threat model covering BigQuery data access patterns must be completed and reviewed by the security team. At minimum, it must address:
   - Data classification of each dataset accessible to the service account.
   - SQL injection via the `bq_query` tool.
   - Cost amplification attacks (queries designed to maximise bytes processed).
   - Data exfiltration via large result sets.
   - Logging and audit trail of all query executions.

2. **Dataset allowlist:** The data platform team must define which datasets the service account is permitted to read. The service should enforce this allowlist at the application layer in addition to IAM.

3. **Cost governance approval:** The `BQ_MAX_BYTES_BILLED` limit must be approved by the data platform team and finance stakeholders before the service is deployed to production.

4. **Workload Identity setup:** The GCP project `<org>-mcp-prj-<env>` must have Workload Identity Federation configured for the Cloud Run service account before the implementation sprint begins.

---

## 7. Implementation Checklist

### Prerequisites (must complete before any implementation)

- [ ] FM-09 threat model completed and approved by security team
- [ ] Dataset allowlist defined and documented in `adrs` ledger branch
- [ ] `BQ_MAX_BYTES_BILLED` value approved by data platform team and finance
- [ ] Workload Identity Federation configured in `<org>-mcp-prj-<env>`

### Repository bootstrap (after prerequisites)

- [ ] Run `cornerstone new mcp --name crisol-bigquery-mcp` to scaffold the repository
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring read-only query model
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Tool implementation

- [ ] Implement DDL/DML rejection parser (must run before any BigQuery API call)
- [ ] Implement dry-run gate with cost cap check
- [ ] Implement dataset allowlist enforcement
- [ ] Implement all five tools with docstrings declaring input/output schema
- [ ] Map BigQuery API errors to structured MCP error responses

### Security

- [ ] Confirm service account has no write roles (`dataEditor`, `dataOwner`)
- [ ] Confirm `allowUnauthenticated: false` in Cloud Run deployment
- [ ] Add query execution audit log (structured JSON to Cloud Logging)

### Catalog

- [ ] Create `catalog/bigquery-mcp.yaml` using schema from gateway spec
- [ ] Obtain security sign-off before any analyst-role tools are added to the gateway

### Quality gates

- [ ] Pre-commit hooks installed
- [ ] All five tools have test coverage >= 90% including DDL rejection and cost cap
- [ ] Roundtrip test uses a dedicated test dataset with synthetic data
- [ ] SonarQube project created; quality gate >= 90% coverage
- [ ] `crisol-register` job added to CI; `continue-on-error` absent

### FM resolution

- [ ] FM-09: Threat model complete and linked from `adrs` ledger branch
- [ ] FM-07: Confirm `continue-on-error` is absent from `crisol-register` job
