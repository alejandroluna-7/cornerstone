# Spec: deagentic/crisol-gateway

| Field | Value |
|---|---|
| **Repository** | `deagentic/crisol-gateway` |
| **Starter** | `base` |
| **Wave** | 1 |
| **Status** | Active — normalisation required |
| **Related ADRs** | ADR-0042, ADR-0049, ADR-0050, ADR-0052, ADR-0063, ADR-0083, ADR-0085, ADR-0086, ADR-0087 |

---

## 1. Purpose

`crisol-gateway` is the unified identity and tool-governance boundary for every AI agent operating inside the organisation. No MCP server is reachable by agents without passing through this gateway. It enforces two things at the network layer before any tool call reaches a backend:

1. **Authentication** — every request must carry a valid organisational identity token (OIDC/OAuth 2.0 issued by the organisation IdP).
2. **Authorisation** — every tool call is evaluated against a per-tool CEL expression that gates access by identity attribute (currently email domain; future: workspace group membership — see FM-02).

The stack is two components in series:

- **Pomerium** — reverse proxy that handles the OAuth 2.0 / OIDC flow, issues a signed Pomerium JWT, and forwards requests upstream with that JWT as the `X-Pomerium-Jwt-Assertion` header.
- **AgentGateway** — MCP-aware routing layer that validates the Pomerium JWT, evaluates CEL authorisation rules per tool, and proxies the MCP JSON-RPC request to the correct Cloud Run backend.

---

## 2. Architecture

```mermaid
graph LR
    subgraph client["Agent / Claude Code"]
        A[MCP Client]
    end

    subgraph pomerium["Pomerium (auth proxy)"]
        P[OAuth2/OIDC Flow]
        PJ[Sign JWT]
    end

    subgraph agentgateway["AgentGateway"]
        JV[JWT Validation]
        CEL[CEL Authorisation]
        R[Route Dispatch]
    end

    subgraph backends["Cloud Run Backends"]
        GH[crisol-mcp-github]
        CTX[crisol-context-mcp]
        BQ[crisol-bigquery-mcp]
    end

    A -->|HTTPS| P
    P --> PJ
    PJ -->|strips Authorization header| JV
    JV --> CEL
    CEL -->|tool allowed| R
    R --> GH
    R --> CTX
    R --> BQ
```

### 2.1 JWT flow

1. Agent client presents a credential (browser OAuth or device flow token) to Pomerium.
2. Pomerium validates the credential against the organisation IdP (`<issuer-url>`).
3. Pomerium issues a short-lived signed JWT and attaches it as `X-Pomerium-Jwt-Assertion`.
4. Pomerium **strips** the original `Authorization` header before forwarding.
5. AgentGateway is configured with `bearerHeaderName: X-Pomerium-Jwt-Assertion`. It validates the JWT signature using the Pomerium public key.
6. AgentGateway evaluates the CEL rule for the requested tool, using claims from the JWT (e.g., `email`, `groups`).
7. On pass: request is proxied to the backend Cloud Run service.
8. On fail: `403 Forbidden` with a structured error body.

### 2.2 Current RBAC model (email-based CEL — FM-02)

CEL rules are evaluated per tool entry in `agentgateway/config.yaml`. The current model uses email domain matching:

```yaml
# Example CEL expression — reader access for any organisational user
mcpAuthorization:
  rule: >
    jwt.claims.email.endsWith("@<org-domain>")
```

Write-tool grants require an explicit email list:

```yaml
# Example CEL expression — write access for named approvers only
mcpAuthorization:
  rule: >
    jwt.claims.email in [
      "approver-a@<org-domain>",
      "approver-b@<org-domain>"
    ]
```

**FM-02 note:** `workspace_groups.rs` RBAC (group membership from IdP groups) is future scope. All current rules are email-based. Any write-tools granted to non-explicit-email roles requires a security sign-off and a documented exception in the `adrs` ledger branch before the catalog PR is merged.

### 2.3 Catalog system

Every MCP backend is declared in `catalog/<name>-mcp.yaml`. The CI job in each MCP backend repo opens a PR to this directory (see [ADR-0087 / ADR-0063](#7-crisol-register-ci-job-requirements-adr-0087)). The gateway team reviews and merges the PR, which triggers `agentgateway/config.yaml` regeneration (manual today; automated config-gen is a future ADR).

---

## 3. Interface Contracts

### 3.1 Catalog schema — `catalog/<name>-mcp.yaml`

This is the authoritative schema. All MCP backend specs reference this section rather than duplicate it.

```yaml
# catalog/<name>-mcp.yaml
# Submitted via PR from the MCP backend repo's crisol-register CI job.

name: "<mcp-name>"              # slug, kebab-case, unique in catalog/
owner: "<github-team>"          # GitHub team slug responsible for this MCP
repo: "https://github.com/<org>/<repo>"
description: "<one-line description>"

security_audit:
  status: pending               # pending | passed | failed
  last_run_sha: ""              # git SHA of last passing red-team gate
  last_run_date: ""             # ISO-8601 date

cloudRun:
  service: "<cloud-run-service-name>"
  region: "<gcp-region>"
  project: "<org>-mcp-prj-<env>"
  ingress: internal-and-cloud-load-balancing
  allowUnauthenticated: false

route: "/<mcp-name>"            # path prefix under gateway host

# List of @mcp.tool() function names permitted through the gateway.
# Functions absent from this list are filtered before the request reaches the backend.
tools_allowlist:
  - tool_name_read_a
  - tool_name_read_b

rbac:
  reader:
    description: "Read-only access for all organisational users"
    cel: 'jwt.claims.email.endsWith("@<org-domain>")'
    tools:
      - tool_name_read_a
      - tool_name_read_b
  writer:
    description: "Write access — explicit approver list only"
    cel: 'jwt.claims.email in ["approver@<org-domain>"]'
    tools: []                   # populate only after security sign-off

secrets: []                     # Secret Manager resource names injected at deploy time
env: {}                         # Non-secret env vars for the backend
```

**Validation rules enforced by CI before the PR can be merged:**

- `name` must be unique across all files in `catalog/`.
- `cloudRun.allowUnauthenticated` must be `false`.
- `security_audit.status` must be `passed` for the PR to be auto-approved (pending is allowed for draft PRs).
- Any tool in `rbac.writer.tools` that is also in `tools_allowlist` triggers a mandatory security-review label on the PR.

### 3.2 AgentGateway `config.yaml` structure

```yaml
# agentgateway/config.yaml
# Regenerated from catalog/ entries. Do not edit by hand between CI runs.

version: "1"

binds:
  - address: "0.0.0.0:<agentgateway-port>"

listeners:
  - name: mcp
    protocol: MCP

mcpAuthentication:
  bearerHeaderName: X-Pomerium-Jwt-Assertion
  issuer: "<pomerium-jwt-issuer>"
  audience: "<agentgateway-audience>"
  jwksUri: "<pomerium-jwks-endpoint>"

routes:
  - name: "<mcp-name>"
    matcher:
      prefix: "/<mcp-name>"
    mcpAuthorization:
      rule: '<cel-expression-from-catalog>'
    backend:
      name: "<mcp-name>-backend"

backends:
  - name: "<mcp-name>-backend"
    targets:
      - host: "<cloud-run-internal-hostname>"
        port: 443
    tls:
      sni: "<cloud-run-internal-hostname>"

backendAuth:
  # AgentGateway attaches a GCP service-account OIDC token when forwarding
  # to Cloud Run. Cloud Run validates this token against its IAM policy.
  type: GCPServiceAccount
  serviceAccount: "<agentgateway-sa>@<org>-mcp-prj-<env>.iam.gserviceaccount.com"
  audience: "<cloud-run-service-url>"
```

### 3.3 Pomerium policy snippet (reference)

```yaml
# pomerium/config.yaml — policy section (excerpt)
policy:
  - allow:
      or:
        - email:
            is: <any-user>@<org-domain>
    from: "https://<gateway-host>"
    to: "http://agentgateway:<agentgateway-port>"
    pass_identity_headers: true
    remove_request_headers:
      - Authorization
```

---

## 4. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → lint → schema-validate-catalog → tests → SonarQube |
| Test coverage | >= 90% on catalog validation logic and CEL expression parser |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |
| TLS chain | See FM-17 — deployment checklist item before every release |

### 4.1 Catalog validation test suite (minimum)

```
tests/
  test_catalog_schema.py       # validates each catalog/*.yaml against JSON Schema
  test_cel_expressions.py      # unit-tests CEL rules against fixture JWT claims
  test_allowlist_parity.py     # tools_allowlist subset of declared tools per backend
  test_write_tool_rbac.py      # any writer.tools entry requires security_audit.status==passed
```

---

## 5. AgentGateway Fork Maintenance Policy (FM-04)

AgentGateway is forked from an upstream open-source project. Fork drift accumulates merge debt and CVE exposure.

**Policy (must be documented in the `adrs` ledger branch):**

1. **Monthly upstream sync:** On the first Monday of each month, a `feature/upstream-sync-YYYY-MM` branch is created by the gateway team. The upstream remote is fetched and a merge is attempted. Conflicts are resolved before the branch is promoted to `staging`.
2. **CVE scan:** Each upstream sync PR must include output from `grype` or `trivy` against the AgentGateway binary. Any critical CVE blocks the merge until patched or accepted via a documented exception.
3. **Pinned version:** `agentgateway/Dockerfile` pins to a specific upstream tag or commit SHA. Unpinned `latest` is blocked by the hexagonal check pre-commit hook (custom rule: `no-unpinned-docker-image`).
4. **Upstream tracking:** The upstream remote is registered as `upstream` in the local git config. Sync history is preserved in the `adrs` ledger branch as a log entry.

---

## 6. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-02 | `workspace_groups.rs` RBAC (group-based CEL rules) is future scope; current rules are email-based | Open | All write-tool grants require explicit email list and security sign-off. Document limitation in `adrs` branch. | Gateway team |
| FM-04 | AgentGateway fork accumulates merge debt without a structured upstream sync process | Open | Monthly upstream sync policy defined in section 5. Must be formalised as an ADR before v1. | Gateway team |
| FM-07 | `crisol-register` CI job must NOT use `continue-on-error: true` per ADR-0087 | Open | See section 4.3. Any PR adding `continue-on-error` to the registration job is automatically rejected by CI. | Gateway team + MCP owners |
| FM-17 | TLS chain completeness has no automated validation; broken chains cause silent 502 errors | Open | Add `tls-chain-validate.sh` to deployment checklist. Before every release, run `openssl verify` against each backend's TLS chain. Automate in a post-deploy smoke test. | Gateway team |

---

## 7. `crisol-register` CI Job Requirements (ADR-0087)

Every MCP backend's CI must contain a `crisol-register` job that satisfies all of the following. This is enforced by the gateway team during catalog PR review.

**CRITICAL — FM-07:** The `crisol-register` job MUST NOT contain `continue-on-error: true`. If the gateway is unreachable, the job must exit with a non-zero code and the CI run must fail visibly. Silent failure masks registration problems and leads to ungoverned MCPs.

```yaml
# .github/workflows/ci.yml — crisol-register job (required shape)
crisol-register:
  name: Crisol Gateway Registration
  runs-on: ubuntu-latest
  needs: [policy-gates, tests]
  if: >
    github.ref == 'refs/heads/main' &&
    github.event_name == 'push'
  # NO continue-on-error here — FM-07
  steps:
    - uses: actions/checkout@v4
    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: "3.11"
    - name: Install cornerstone
      run: pip install "cornerstone[dev]"
    - name: Register with crisol-gateway
      env:
        CRISOL_GATEWAY_TOKEN: ${{ secrets.CRISOL_GATEWAY_TOKEN }}
        CRISOL_GATEWAY_REPO: ${{ vars.CRISOL_GATEWAY_REPO }}
      run: |
        cornerstone mcp register \
          --manifest catalog/<name>-mcp.yaml \
          --gateway-repo "$CRISOL_GATEWAY_REPO"
```

**Failure modes and required behaviour:**

| Scenario | Required behaviour |
|---|---|
| Gateway repo unreachable (network) | Non-zero exit; CI fails |
| `CRISOL_GATEWAY_TOKEN` absent | Non-zero exit; CI fails with actionable error message |
| `security_audit.status != passed` | Exit 0 with warning; registration deferred — this is not an error |
| `tools_allowlist` empty | Exit 0 with warning; registration deferred |
| Duplicate open PR already exists | Update existing PR branch; exit 0 |
| Emergency hotfix override | Set `SKIP_CRISOL_REGISTER=1`; generates an audit log entry; does NOT suppress the exit code on genuine failures |

---

## 8. TLS Chain Validation Checklist (FM-17)

Before every production release, the deployment engineer must run:

```bash
# Validate each backend's TLS chain
for backend in <cloud-run-host-a> <cloud-run-host-b>; do
  echo "Checking $backend..."
  openssl s_client -connect "$backend:443" -showcerts </dev/null 2>/dev/null \
    | openssl verify -CAfile /etc/ssl/certs/ca-certificates.crt
done

# Validate gateway's own TLS certificate
openssl s_client -connect <gateway-host>:443 -servername <gateway-host> </dev/null 2>/dev/null \
  | openssl x509 -noout -dates
```

**Automated smoke test (post-deploy):** The CI `smoke-test` job must include a step that performs an HTTPS GET to `https://<gateway-host>/health` and validates that the TLS handshake completes without certificate errors. A failed handshake must block the deployment promotion from `staging` to `main`.

---

## 9. Implementation Checklist

### Repository bootstrap

- [ ] Run `cornerstone new base --name crisol-gateway` to scaffold the repository
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring gateway architecture
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Pomerium

- [ ] Confirm IdP OIDC configuration uses `<issuer-url>` placeholder; no hardcoded URLs
- [ ] Validate that `Authorization` header is stripped before forwarding to AgentGateway
- [ ] Document JWT claims schema (at minimum: `email`, `sub`, `iss`, `aud`, `exp`)

### AgentGateway

- [ ] Pin upstream version in `agentgateway/Dockerfile` (no `latest`)
- [ ] Register upstream remote as `upstream` in `.git/config`
- [ ] Add monthly upstream sync job to `adrs` ledger branch schedule

### Catalog

- [ ] Add JSON Schema for `catalog/*.yaml` to `schema/catalog-schema.json`
- [ ] CI validates all catalog files against schema on every PR
- [ ] CI blocks any `allowUnauthenticated: true` entry

### Quality gates

- [ ] Pre-commit hooks installed (ruff, ruff-format, ADR gate, public-safety, hexagonal, cognitive-complexity)
- [ ] SonarQube project created; quality gate threshold >= 90% coverage
- [ ] `mkdocs build --strict` passes in CI

### Security

- [ ] TLS chain validation step added to deployment checklist (FM-17)
- [ ] Post-deploy smoke test validates TLS handshake
- [ ] Write-tool grants reviewed and documented before any catalog PR with `rbac.writer.tools` non-empty

### FM resolution

- [ ] FM-02: Draft ADR for `workspace_groups.rs` RBAC; mark as planned in `adrs` branch
- [ ] FM-04: Formalise monthly upstream sync as an ADR; add to team calendar
- [ ] FM-07: Add CI lint rule rejecting `continue-on-error` in `crisol-register` job
- [ ] FM-17: Automate TLS chain check in post-deploy smoke test

---

## 10. Catalog Drift Detection (Future ADR)

The current catalog model has a known drift vector: the `tools_allowlist` in `catalog/<name>-mcp.yaml` can diverge from the actual `@mcp.tool()` functions defined in the backend service. If a tool is added to the backend but not to the allowlist, it is silently unavailable to agents. If a tool is removed from the backend but remains in the allowlist, AgentGateway forwards calls to a non-existent function, producing opaque 500 errors.

**Interim mitigation (until a catalog drift detection ADR is accepted):**

Each MCP backend's test suite must include a `test_allowlist_parity.py` test that:

1. Imports the tool list from the deployed backend (or the local source) via `tools/list`.
2. Reads `catalog/<name>-mcp.yaml` and extracts `tools_allowlist`.
3. Asserts that every tool in the backend is present in the allowlist (missing tools are a warning, not a failure — a team may intentionally withhold a tool from the gateway).
4. Asserts that every tool in the allowlist exists in the backend (a tool in the allowlist that does not exist in the backend is a hard failure).

```python
# tests/test_allowlist_parity.py (template for all MCP backend repos)
import yaml
from pathlib import Path

def test_allowlist_tools_exist_in_backend(mcp_client):
    """Every allowlisted tool must exist in the backend's tools/list response."""
    manifest = yaml.safe_load(Path("catalog/<name>-mcp.yaml").read_text())
    allowlist = set(manifest["tools_allowlist"])

    response = mcp_client.list_tools()
    backend_tools = {t["name"] for t in response["result"]["tools"]}

    missing_from_backend = allowlist - backend_tools
    assert not missing_from_backend, (
        f"Tools in allowlist but absent from backend: {missing_from_backend}. "
        "Remove them from catalog/<name>-mcp.yaml or implement the tool."
    )
```

This test should be added to the CI `roundtrip` job and run against the container image, not the source, to catch containerisation issues.

---

## 11. Operational Runbook Stubs

The following runbook stubs must be completed by the gateway team before going to production. They are listed here as a reminder that the spec is the starting point, not the complete operational picture.

### 11.1 Adding a new MCP backend to the gateway

1. Receive the catalog PR from the MCP backend's `crisol-register` CI job.
2. Validate `catalog/<name>-mcp.yaml` against `schema/catalog-schema.json`.
3. Confirm `security_audit.status: passed` or request the backend team to run the red-team gate.
4. Confirm `allowUnauthenticated: false` in the `cloudRun` block.
5. If the new backend has write tools (`rbac.writer.tools` non-empty), request security sign-off.
6. Merge the PR to `main`.
7. Trigger the AgentGateway config regeneration job (manual today — see catalog drift detection note).
8. Run the post-deploy smoke test to confirm the new route is reachable and TLS is valid.

### 11.2 Revoking a backend's gateway access

1. Open a PR to `deagentic/crisol-gateway` removing `catalog/<name>-mcp.yaml`.
2. Merge to `main` after 1 reviewer approval.
3. Trigger AgentGateway config regeneration.
4. Confirm the route returns 404 from the gateway.
5. Update the `security_audit` state in the backend repo to `deprecated`.

### 11.3 Responding to a Pomerium JWT validation failure

Symptom: agents receive 401 responses with `"invalid JWT"` body.

Triage:

1. Check Pomerium logs: `gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="pomerium"' --limit 50`.
2. Confirm the Pomerium public key endpoint (`<pomerium-jwks-endpoint>`) is reachable from AgentGateway.
3. Confirm the JWT `iss` claim matches `<pomerium-jwt-issuer>` in AgentGateway config.
4. If the Pomerium signing key has been rotated, update `mcpAuthentication.jwksUri` in `agentgateway/config.yaml` and redeploy.
