# ADR-0040: Pipeline Starter — Kedro + FastMCP

**Status:** Accepted
**Deciders:** Claude, Karim (ElCuboNegro)
**Date:** 2026-04-05
**Technical Story:** Normalization of `grupodeacero/squit` exposed that no CORNERSTONE starter covers the "data pipeline with MCP exposure" archetype. The closest fit was `mcp` (70%) but it lacks Kedro structure and BigQuery-native patterns central to DeAcero's data platform.

---

## Context and Problem Statement

CORNERSTONE has five starters (base, cli, mcp, api, archaeology). When classifying `squit` — a FastMCP server backed by a BigQuery chunking + embedding pipeline — none matched cleanly. The `mcp` starter covers the MCP layer but has no model for Kedro pipelines, catalog management, or data ingestion workflows. DeAcero operates 15+ SQL Server instances and multiple BigQuery datasets; pipeline projects are a first-class concern in the roadmap (F1–F3). We need a starter that makes "Kedro pipeline exposed via MCP" the natural default.

---

## Decision Drivers

- DeAcero's data modernization roadmap (F1 Ingesta Managed, F2 Transformación) is pipeline-heavy
- `squit` is the first of many pipeline-centric projects that need CORNERSTONE normalization
- The `server+pipeline` integration in cornerstone-agents already anticipates this (ADR-0029, stub in kedro-mcp-adapter)
- ADR-0030 (planned Kedro MCP adapter) has been a stub for too long — a concrete starter forces it to materialize
- All starters must ship with ADR-first, BDD-first, TDD, observability, and SonarQube (ADR-0039)

---

## Considered Options

1. **Extend `mcp` starter** with optional Kedro scaffolding via a `--feature kedro` flag
2. **New `pipeline` starter** as a first-class sixth starter alongside the existing five
3. **New `data` capability** on top of existing starters without a dedicated starter

---

## Decision Outcome

**Chosen option: New `pipeline` starter** (option 2), because it gives Kedro projects a clear identity, a dedicated AGENTS.md with pipeline-specific routing, and enables the `mcp+pipeline` integration to materialize. Option 1 would pollute the `mcp` starter with conditionals. Option 3 would leave the "how to start a pipeline project" question unanswered.

### Positive Consequences

- `cornerstone new --starter pipeline` generates a working Kedro project with MCP server out of the box
- Forces ADR-0030 (kedro-mcp-adapter) to become a real implementation, not a stub
- The `mcp+pipeline` integration in cornerstone-agents activates automatically for pipeline projects
- `squit` normalization uses this starter as the reference implementation — dogfooding from day one
- Future pipeline projects (F1 Ingesta Managed MCP, replication monitor) have a clear starting point

### Negative Consequences

- Adds a sixth starter to maintain; the test matrix for `cornerstone new` grows
- Kedro 0.19.x is the minimum — projects must upgrade when Kedro releases breaking changes
- The Kedro + hexagonal architecture reconciliation requires a new import-linter contract pattern

---

## Pros and Cons of the Options

### Option 1: Extend `mcp` with `--feature kedro`

- Good, because it avoids starter proliferation
- Bad, because it creates conditional logic inside the template (fragile cookiecutter Jinja)
- Bad, because it blurs the identity of the `mcp` starter (pure MCP server vs. pipeline MCP)

### Option 2: New `pipeline` starter ✅

- Good, because pipeline projects have distinct concerns (catalog, conf/, runners, DAG) that deserve a clean template
- Good, because it forces ADR-0030 to be implemented, not just referenced
- Good, because the `mcp+pipeline` integration in cornerstone-agents finally has a concrete consumer
- Bad, because it adds a sixth starter to maintain

### Option 3: New `data` capability without a dedicated starter

- Good, because it minimizes starter count
- Bad, because it leaves "how to start a pipeline project from scratch" undefined
- Bad, because capabilities are opt-in add-ons, not project archetypes

---

## Architecture: Kedro + Hexagonal Reconciliation

Kedro is inherently opinionated. Rather than force pure hexagonal on Kedro internals, we layer it:

```
adapters/inbound/mcp.py       ← FastMCP tools (list, describe, run, visualize)
adapters/outbound/runner.py   ← KedroSession adapter
adapters/outbound/catalog.py  ← DataCatalog adapter
ports/interfaces.py           ← IPipelineRunner, ICatalog abstract ports
domain/                       ← EMPTY — Kedro nodes ARE the domain
  ↕ (replaced by Kedro conventions below)
src/{{package_name}}/
  pipeline_registry.py        ← register_pipelines() (Kedro entry point)
  settings.py                 ← Kedro hooks and plugins
  nodes/                      ← pure transform functions (no I/O)
  pipelines/                  ← pipeline DAG definitions
conf/base/
  catalog.yml                 ← DataCatalog entries
  parameters.yml              ← pipeline parameters
```

**Import-linter contracts:**
1. `nodes/` and `pipelines/` MUST NOT import from `adapters/` or `ports/`
2. `adapters/inbound/mcp.py` MUST NOT import from `adapters/outbound/`
3. `adapters/outbound/` MUST NOT import from `adapters/inbound/`

---

## MCP Tool Surface (ADR-0030 implementation)

The pipeline starter ships with these MCP tools pre-wired:

| Tool | Description |
|------|-------------|
| `list_pipelines` | Returns all registered pipeline names and node counts |
| `describe_pipeline(name)` | Returns nodes, inputs, outputs for a named pipeline |
| `run_pipeline(name, params)` | Executes a named pipeline with parameter overrides |
| `get_catalog_entry(name)` | Returns metadata and schema for a catalog dataset |
| `visualize_dag(name)` | Returns a Mermaid diagram of the pipeline DAG |

---

## Links

- Supersedes stub in: ADR-0030 (kedro-mcp-adapter stub — now implemented in this starter)
- Related: ADR-0029 (composable capabilities — `mcp+pipeline` integration)
- Related: ADR-0039 (TDD+BDD dream team — all starters must ship quality skills)
- Related: ADR-0024 (starters system)
- Implements: `integrations/mcp+pipeline/` in cornerstone-agents
