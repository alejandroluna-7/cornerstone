# ADR-0001: Pipeline Architecture — Kedro + FastMCP + Hexagonal MCP Layer

**Status:** Accepted
**Deciders:** [Author]
**Date:** [YYYY-MM-DD]
**Technical Story:** Initial architectural decision for {{cookiecutter.project_name}}.

---

## Context and Problem Statement

{{cookiecutter.description}}. We need to decide how to structure the pipeline, how to expose it to AI agents, and how to enforce testability and separation of concerns from day one.

---

## Decision Drivers

- Kedro 0.19 is the standard data pipeline framework for this project (ADR-0040)
- FastMCP is the standard MCP protocol layer (CORNERSTONE pipeline starter)
- Nodes must be pure functions (no I/O) to enable testing with `MemoryDataset`
- 100% test coverage is a non-negotiable gate
- The MCP layer must not leak Kedro internals to AI agents

---

## Decision Outcome

**Chosen option:** Kedro nodes + hexagonal MCP layer (from CORNERSTONE pipeline starter).

**Architecture:**
```
FastMCP tools (adapters/inbound/mcp.py)
    ↓ IPipelineRunner port (ports/interfaces.py)
KedroSessionRunner (adapters/outbound/runner.py)
    ↓ KedroSession
Pipeline DAG (pipelines/<name>/pipeline.py)
    ↓ DataCatalog
Catalog entries (conf/base/catalog.yml)
```

**Key invariants:**
1. Nodes (`pipelines/*/nodes.py`) are pure functions — zero I/O
2. All I/O is declared in `conf/base/catalog.yml`
3. Parameters come from `conf/base/parameters.yml` via `params:key`
4. MCP tools never expose Kedro internals — only domain results
5. Tests use `MemoryDataset` exclusively — no file system or network

---

## Consequences

- Positive: Nodes are trivially unit-testable
- Positive: MCP tools can be tested with `FakePipelineRunner`
- Positive: Adding a new data source = adding a catalog entry, not changing nodes
- Negative: Kedro session startup has ~2s overhead for MCP tool calls
