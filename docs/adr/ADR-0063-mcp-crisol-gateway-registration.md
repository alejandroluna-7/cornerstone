# ADR-0063: MCP Registration Protocol (Community Edition)

> ⚠️ **SUPERSEDIDO** — Este ADR describía el protocolo de registro de MCPs con `crisol-gateway` (Pomerium + AgentGateway). `crisol-gateway` fue reemplazado por **Lodge** (`deagentic/lodge`), que implementa el catálogo MCP en base de datos con registro vía API REST y GitHub OAuth Device Flow. Ver **[ADR-0089 — Lodge Platform Server](ADR-0089-lodge-platform-server.md)** para el modelo actual. Este documento se conserva como registro histórico del diseño anterior.

| Field | Value |
|---|---|
| **Status** | ~~In Discussion~~ — **Supersedido por ADR-0089** |
| **Date** | 2026-05-12 |
| **Deciders** | Juan Jose Alban Ortiz, Architect |
| **Related** | ADR-0042 (MCP security), ADR-0049 (governance via templates), ADR-0053 (configurable agent provider), ADR-0061 (submodule sync), ADR-0003 (opt-in telemetry) |
| **Supersedes** | — |
| **Superseded by** | [ADR-0089 — Lodge Platform Server](ADR-0089-lodge-platform-server.md) |
| **RFC** | [cornerstone Discussion #95](https://github.com/deagentic/cornerstone/discussions/95) |
| **Gateway-side** | [crisol-gateway #1](https://github.com/deagentic/crisol-gateway/issues/1) *(repo archivado)* |

---

## Context and Problem Statement

`deagentic/crisol-gateway` is the organization's unified MCP gateway: a stack of **Pomerium** (OAuth + RBAC) and **AgentGateway** (routing + tool filtering) running on Google Cloud Run. Every MCP that AI agents at the organization consume must be registered in this gateway to enforce identity, authorization, and tool-level governance.

Cornerstone is the factory that generates MCP projects (`mcp` starter). Without a registration protocol, every generated project is an ungoverned island: it can be deployed and called directly, bypassing Pomerium auth and AgentGateway tool filtering. This violates ADR-0049 (governance delivered at generation time) and ADR-0042 (security standards for every MCP tool).

**The question:** How should Cornerstone-generated MCP projects register themselves with crisol-gateway, and when does registration happen?

---

## Decision Drivers

- **ADR-0049 mandate** — Governance is delivered by the template, not opt-in. The generated project must include all artifacts required for gateway registration from commit zero.
- **ADR-0042 mandate** — The security audit status of every MCP must be surfaced in the registration manifest; ungoverned MCPs cannot be accepted by the gateway.
- **crisol-gateway's existing pattern** — The gateway already uses a PR-based catalog model: `catalog/<mcp-name>.yaml` files declare how the gateway exposes each MCP (route, Cloud Run target, tools allowlist, RBAC). Human review of the PR is the governance gate.
- **Availability** (IEC 62443, OT context) — Registration failure must never block a deployment. The MCP can be deployed without gateway exposure; registration is an async governance step, not a deployment prerequisite.
- **Idempotency** — `cornerstone mcp register` run multiple times must not create duplicate catalog entries or open duplicate PRs.
- **No credentials in the codebase or manifests** — Auth to GitHub (for opening the PR) and to GCP (for Cloud Run access) must use OIDC Workload Identity Federation or GitHub Actions secrets, never hardcoded tokens.

---

## Considered Options

### Option A — Registration at generation time (Cornerstone CLI POSTs at scaffold)

Cornerstone's scaffold command calls the crisol-gateway API at project creation and registers the project immediately.

- Bad: the MCP doesn't exist yet and has no tools, no Cloud Run URL, and no security audit.
- Bad: it creates a dependency on network access during scaffolding.
- Bad: creates an incomplete catalog entry that must be updated on every tool change.

### Option B — Full CI gate on every merge (CI always re-registers)

Every merge to `main` triggers `cornerstone mcp register`, which POSTs or patches the catalog entry via API.

- Good: catalog is always up-to-date.
- Bad: requires a writable API endpoint in crisol-gateway that doesn't currently exist; the gateway uses a PR-based catalog model.
- Bad: bypasses the human review gate that is the governance intent of the catalog PR model.

### Option C — Hybrid: manifest in repo, PR opened by CI on merge to main ✓ (chosen)

The MCP starter generates a `mcp-catalog.yaml` manifest in the project root at scaffold time. The file is reviewable, versionable, and declarative. On each merge to `main`, a CI step (`crisol-register`) calls `cornerstone mcp register`, which opens (or updates) a PR to `deagentic/crisol-gateway/catalog/<project_slug>.yaml`. The gateway team reviews and merges the PR, which triggers a redeploy.

- Good: aligns with the gateway's existing PR-based catalog pattern.
- Good: manifest is in the project repo — versioned, reviewable, and auditable alongside the code.
- Good: human review of the gateway PR is preserved as the governance gate.
- Good: CI failure on registration never blocks the build (warn-only, see fail-mode below).
- Bad: registration is asynchronous — the MCP is deployed before it is reachable via the gateway.
- Mitigation: this is the intended behavior; direct Cloud Run access is blocked by `allowUnauthenticated: false`.

---

## Decision Outcome

**Chosen: Option C — Hybrid manifest + PR-based registration.**

The manifest lives in the generated project; CI opens the gateway PR; the gateway team approves.

---

## Normative Specification

### 1. New cookiecutter variables (MCP starter `cookiecutter.json`)

| Variable | Default | Purpose |
|---|---|---|
| `crisol_gateway_url` | `""` | Base URL of the gateway. Empty = registration disabled. |
| `crisol_gateway_repo` | `"deagentic/crisol-gateway"` | Target repo for the catalog PR. |
| `cloud_run_project` | `""` | GCP project ID hosting the Cloud Run service. |
| `cloud_run_region` | `"us-central1"` | Cloud Run region. |
| `cloud_run_service_name` | `""` | Auto-derived from `project_slug` if blank. |
| `gateway_route` | `""` | Path under gateway domain. Auto-derived from `project_slug` if blank. |

If `crisol_gateway_url` is empty, all `crisol-register` steps are skipped. This is the default for projects that are not intended for the gateway (brownfield, internal tooling, etc.).

### 2. Generated manifest: `mcp-catalog.yaml`

Every MCP starter generates this file at the project root:

```yaml
# mcp-catalog.yaml — Organization crisol-gateway catalog entry
# This file declares how crisol-gateway exposes this MCP.
# Changes are submitted as a PR to deagentic/crisol-gateway/catalog/<project_slug>.yaml
# by the crisol-register CI step on every merge to main.

name: "{{ cookiecutter.project_slug }}"
owner: "{{ cookiecutter.author }}"
repo: "https://github.com/{{ cookiecutter.github_username }}/{{ cookiecutter.project_slug }}"
description: "{{ cookiecutter.description }}"

# Security audit metadata (populated by CI after red_team_mcp.py passes)
security_audit:
  status: pending         # pending | passed | failed
  last_run_sha: ""        # git SHA of last passing red-team gate
  last_run_date: ""       # ISO-8601 date

cloudRun:
  service: "{{ cookiecutter.cloud_run_service_name or cookiecutter.project_slug }}"
  region: "{{ cookiecutter.cloud_run_region }}"
  project: "{{ cookiecutter.cloud_run_project }}"
  ingress: internal-and-cloud-load-balancing
  allowUnauthenticated: false

route: "/{{ cookiecutter.gateway_route or cookiecutter.project_slug }}"

# Tools to expose via AgentGateway. Populated after first implementation sprint.
# Format: list of @mcp.tool() function names.
tools_allowlist: []

rbac:
  reader:
    description: "Any @org-domain.com user can call read-only tools"
    domains:
      - org-domain.com
    tools: []

secrets: []
env: {}
```

### 3. CLI command: `cornerstone mcp register`

**Signature:**
```
cornerstone mcp register [--manifest mcp-catalog.yaml] [--gateway-repo deagentic/crisol-gateway] [--dry-run]
```

**Behavior:**
1. Read and validate `mcp-catalog.yaml` (required fields: `name`, `repo`, `cloudRun.project`).
2. If `security_audit.status != "passed"`: warn and exit 0 (registration deferred, not failed).
3. Check `CRISOL_GATEWAY_TOKEN` env var (GitHub PAT with `repo` scope, injected by CI secrets). Absent → exit 0 with a warning.
4. Check if a PR already exists in the gateway repo targeting `catalog/<name>.yaml`. If yes, update the PR branch. If no, create a new branch and open a PR.
5. PR title: `feat(catalog): register <name> MCP [cornerstone auto]`
6. PR body includes: project description, repo link, security audit SHA, and a link back to the originating CI run.
7. Emit telemetry event `mcp.registered` (or `mcp.register_deferred`) to `agentic_telemetry_url`.

**Idempotency guarantee:** running the command N times for the same project+SHA produces exactly one open PR in the gateway repo.

### 4. CI gate: `crisol-register` (added to MCP starter `ci.yml`)

```yaml
crisol-register:
  name: Crisol Gateway Registration
  runs-on: ubuntu-latest
  needs: test                         # only runs after tests + security gate pass
  if: >
    github.ref == 'refs/heads/main' &&
    github.event_name == 'push' &&
    vars.CRISOL_GATEWAY_URL != ''
  steps:
    - uses: actions/checkout@v4
    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: "__PYTHON_VERSION__"
    - name: Install cornerstone
      run: pip install git+https://github.com/deagentic/cornerstone.git
    - name: Register with crisol-gateway
      env:
        CRISOL_GATEWAY_TOKEN: ${{ secrets.CRISOL_GATEWAY_TOKEN }}
      run: cornerstone mcp register --manifest mcp-catalog.yaml
      continue-on-error: true         # registration failure never blocks deployment
```

**Fail-mode policy:**

| Scenario | Behavior |
|---|---|
| `CRISOL_GATEWAY_URL` var not set | Step skipped entirely |
| `CRISOL_GATEWAY_TOKEN` secret absent | Warn + exit 0 (deferred) |
| `security_audit.status != passed` | Warn + exit 0 (deferred until security gate passes) |
| GitHub API unreachable | Warn + exit 0; CI log captures the failure |
| `tools_allowlist` empty | Warn + exit 0 (deferred until tools are defined) |
| Emergency hotfix override | Set `SKIP_CRISOL_REGISTER=1` in workflow env; logged in audit trail |

`continue-on-error: true` means the overall CI pipeline is green even if registration fails. The gateway team monitors failed registrations via the telemetry dashboard.

### 5. Security audit integration (ADR-0042 linkage)

The `crisol-register` step runs **after** the `MCP security gate` step in CI. The CI workflow is responsible for updating `security_audit.status` and `security_audit.last_run_sha` in `mcp-catalog.yaml` before calling `cornerstone mcp register`. The command will refuse to submit a catalog entry with `status: pending` or `status: failed`.

This means: **no unaudited MCP can be registered in the gateway.** The security gate is the prerequisite for registration.

### 6. Manifest lifecycle states

| State | Description | Gateway action |
|---|---|---|
| `pending` | Initial state, tests not yet run | Registration deferred |
| `passed` | `red_team_mcp.py` gate passed | PR opened / updated |
| `failed` | Security gate failed | PR closed (if open) |
| `deprecated` | MCP scheduled for removal | PR to remove from gateway catalog |

---

## Open Questions (blocking acceptance)

The following must be resolved before this ADR can be accepted. Tracked in [Discussion #95](https://github.com/deagentic/cornerstone/discussions/95) and [crisol-gateway #1](https://github.com/deagentic/crisol-gateway/issues/1).

| # | Question | Owner |
|---|---|---|
| Q1 | Does the crisol-gateway team accept automated PRs to `catalog/`? Today the catalog is manually managed. | crisol-gateway team |
| Q2 | What operationally constitutes a "passed" security audit — CI green + `red_team_mcp.py`? Or a separate sign-off? | ADR-0042 owner |
| Q3 | Who owns `cloudRun.project`? Does the generating project declare it, or does the gateway team assign it at PR review? | Both |
| Q4 | What is the gateway team's SLA for reviewing catalog PRs? Without a defined SLA, `mcp.register_deferred` becomes a permanent state. | crisol-gateway team |

---

## Consequences

### Positive

- Every Cornerstone-generated MCP arrives at the gateway with a governance-complete manifest on the first merge to `main` — no manual onboarding required from the gateway team beyond PR review.
- The gateway team's review is preserved as the human governance gate; Cornerstone automates the toil of manifest formatting, PR creation, and deduplication.
- ADR-0042's security audit status flows directly into the registration gate — unaudited MCPs are structurally prevented from being registered.
- `mcp-catalog.yaml` is versioned in the project repo alongside the code; drift between what's deployed and what's registered is visible in `git diff`.

### Negative

- New cookiecutter variables increase the complexity of the MCP starter's `cookiecutter.json`. Teams that do not intend to use crisol-gateway must explicitly set `crisol_gateway_url: ""`.
- `cornerstone mcp register` requires a `CRISOL_GATEWAY_TOKEN` GitHub PAT configured as a GitHub Actions secret in every generated project. This is operational overhead for new projects.
- Registration is asynchronous — the MCP is deployed before it is exposed via the gateway. Teams that expect immediate availability must be informed of this flow.
- `tools_allowlist` in `mcp-catalog.yaml` must be kept in sync with the actual `@mcp.tool()` definitions. Drift is not automatically detected in this ADR (deferred to a future ADR covering catalog drift detection).

---

## Links

- Implements the governance mandate from ADR-0049 for the gateway integration dimension
- Requires ADR-0042 security gate to pass before registration (enforced programmatically)
- crisol-gateway existing catalog pattern: `deagentic/crisol-gateway/catalog/context-mcp.yaml`
- AgentGateway configuration: `deagentic/crisol-gateway/agentgateway/config.yaml`
- Leads to future ADR: catalog drift detection (tools_allowlist vs @mcp.tool() parity)
- Leads to future ADR: AgentGateway `config.yaml` auto-generation from catalog entries
