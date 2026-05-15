# Cornerstone Ecosystem — Repository Specifications

This directory contains self-contained reference specifications for every repository in the Cornerstone ecosystem. Each spec defines purpose, architecture, interface contracts, quality requirements, open failure modes, and an implementation checklist. A development team can pick up any single spec and implement or normalise that repository without reading the others.

---

## Repository Roster

| Spec | Repository | Starter | Wave | Status | Key FM items |
|---|---|---|---|---|---|
| [cornerstone-agents.md](./cornerstone-agents.md) | `deagentic/cornerstone-agents` | `agents` | 1 | Active | FM-15 (SPECIATE PR spam) |
| [crisol-gateway.md](./crisol-gateway.md) | `deagentic/crisol-gateway` | `base` | 1 | Active | FM-02, FM-04, FM-07, FM-17 |
| [crisol-mcp-github.md](./crisol-mcp-github.md) | `deagentic/crisol-mcp-github` | `mcp` | 2 | Active | FM-07 |
| [crisol-context-mcp.md](./crisol-context-mcp.md) | `deagentic/crisol-context-mcp` | `mcp` | 2 | Active | FM-07 |
| [keystone.md](./keystone.md) | `keystone/` (submodule) | `api` | 2 | Active | FM-03, FM-06 |
| [crisol-bigquery-mcp.md](./crisol-bigquery-mcp.md) | `deagentic/crisol-bigquery-mcp` | `mcp` | 3 | PLANNED | FM-07, FM-09 |
| [cornerstone-server.md](./cornerstone-server.md) | `deagentic/cornerstone-server` | `api` | New | PLANNED (FM-01) | FM-01, FM-13 |

---

## Quick Reference — Failure Modes

All failure modes referenced across specs are defined in the master pre-mortem. The table below maps each FM item to its spec and describes the mitigation direction.

| FM | Spec | Description | Mitigation direction |
|---|---|---|---|
| FM-01 | [cornerstone-server.md](./cornerstone-server.md) | Service does not exist | Full spec provided; scaffold with `api` starter |
| FM-02 | [crisol-gateway.md](./crisol-gateway.md) | `workspace_groups.rs` RBAC is future scope; current rules are email-based | Email-list CEL rules; write-tool grants require security sign-off |
| FM-03 | [keystone.md](./keystone.md) | Knowledge Bridge write serialisation absent; concurrent writes corrupt artifacts | File locking in `fs_adapter.py` before v1 |
| FM-04 | [crisol-gateway.md](./crisol-gateway.md) | AgentGateway fork accumulates merge debt | Monthly upstream sync policy; pinned version in Dockerfile |
| FM-06 | [keystone.md](./keystone.md) | Gemini `text-embedding-004` is a SPOF; outage makes search return nothing | BM25-only fallback must be implemented before v1 |
| FM-07 | [crisol-gateway.md](./crisol-gateway.md), [crisol-mcp-github.md](./crisol-mcp-github.md), [crisol-context-mcp.md](./crisol-context-mcp.md), [crisol-bigquery-mcp.md](./crisol-bigquery-mcp.md) | `crisol-register` CI job must NOT use `continue-on-error: true` | CI lint rule rejects `continue-on-error` in registration jobs |
| FM-09 | [crisol-bigquery-mcp.md](./crisol-bigquery-mcp.md) | No threat model for BigQuery data access patterns | Threat model required before any implementation begins |
| FM-13 | [cornerstone-server.md](./cornerstone-server.md) | API key exposed in manual flow terminal output | Token masking in CLI; `~/.cornerstone/credentials` chmod 600 |
| FM-15 | [cornerstone-agents.md](./cornerstone-agents.md) | SPECIATE verdict generates PR per CI run; PR spam | Rate-limit: at most one open SPECIATE PR per skill name |
| FM-17 | [crisol-gateway.md](./crisol-gateway.md) | TLS chain completeness has no automated validation | `openssl verify` in deployment checklist; post-deploy smoke test |

---

## Universal Standards Across All Repositories

All repositories in the Cornerstone ecosystem normalise to the following standards regardless of starter or wave.

### Branch strategy (ADR-0085)

```
main
  <- staging
       <- feature/<adr-or-topic>
       <- hotfix/<issue>
adrs  (permanent ledger branch — never rebased, never deleted)
```

Every design change begins with an ADR written on the `adrs` ledger branch. Implementation follows on a `feature/` branch. PRs target `staging`, then `main`.

### Pre-commit hooks (ADR-0086)

Every repository must have the following hooks installed via `pre-commit install`:

- `ruff` — Python linting
- `ruff-format` — Python formatting
- `adr-gate` — blocks commits that touch core logic without a corresponding ADR
- `public-safety` — blocks secrets, credentials, and real hostnames
- `hexagonal-check` — enforces import direction (adapters must not import from other adapters)
- `cognitive-complexity` — blocks functions exceeding the configured threshold

### CI pipeline shape (ADR-0050)

```yaml
jobs:
  policy-gates:    # cornerstone gate adr / gitflow / semver / conventional-commits
  tests:           # pytest --cov --cov-fail-under=90
  roundtrip:       # service-specific integration test
  sonarqube:       # sonar-scanner
  crisol-register: # MCP repos only — see FM-07 for required shape
```

### Quality gate

- Test coverage: >= 90% (enforced by pytest `--cov-fail-under=90` and SonarQube gate)
- No new critical or blocker SonarQube findings on each PR

### RTK (ADR-0083)

```bash
cornerstone rtk init --scope project
```

RTK must be enabled in every repository. `cornerstone status` treats missing RTK as a failure.

### MCP registration (ADR-0087 / ADR-0063)

MCP backend repositories (`crisol-mcp-github`, `crisol-context-mcp`, `crisol-bigquery-mcp`) must:

1. Have a `catalog/<name>-mcp.yaml` conforming to the schema defined in [crisol-gateway.md](./crisol-gateway.md#31-catalog-schema----catalogname-mcpyaml).
2. Have a `crisol-register` CI job that opens or updates a PR to `deagentic/crisol-gateway/catalog/`. This job MUST NOT use `continue-on-error: true` (FM-07).
3. Have `security_audit.status: passed` before any catalog PR can be merged.

---

## Reading Order for New Contributors

If you are new to the ecosystem, read in this order:

1. [crisol-gateway.md](./crisol-gateway.md) — defines the catalog schema and JWT flow that all MCP specs reference.
2. [crisol-mcp-github.md](./crisol-mcp-github.md) — the most concrete MCP implementation; use as the reference pattern.
3. [crisol-context-mcp.md](./crisol-context-mcp.md) and [crisol-bigquery-mcp.md](./crisol-bigquery-mcp.md) — variations on the MCP pattern.
4. [cornerstone-agents.md](./cornerstone-agents.md) — the skill library; no service component.
5. [keystone.md](./keystone.md) — the KDB submodule; hexagonal architecture and hybrid search.
6. [cornerstone-server.md](./cornerstone-server.md) — the greenfield server; largest API surface.
