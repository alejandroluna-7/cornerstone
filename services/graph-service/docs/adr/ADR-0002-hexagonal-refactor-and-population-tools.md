# ADR-0002: Hexagonal Refactor + Graph Population Tools

- **Status:** Accepted
- **Date:** 2026-03-20
- **Deciders:** DeAcero Agentic Team
- **Follows:** Cornerstone ADR-0013 (hexagonal architecture standard)

---

## Context

The initial `graph-service` implementation (scaffolded via `cornerstone-builder` `mcp-only`
archetype) placed all logic in a single `server.py`:

- Domain logic (`_is_external()`, `_edges_from()`, `_edges_to()`) mixed with MCP decorators
- I/O (`_load_graph()`, `GRAPH_STORE` path) mixed with business logic
- No unit tests possible without a running FastMCP server
- Three missing tools needed for graph store population: `build_graph`, `rebuild_graph`,
  `get_build_status` — which could not be cleanly added without a domain boundary

Cornerstone ADR-0013 mandates hexagonal architecture for all builder archetypes.
This ADR applies that standard to graph-service and adds the population tools.

---

## Decision

### 1. Hexagonal refactor

Restructure `src/graph_service/` into four layers:

**`domain/service.py`** — `GraphService` class; pure Python, zero framework imports:
- All query methods: `get_callers`, `get_callees`, `get_reads`, `get_writes`,
  `get_side_effects`, `get_entry_points`, `get_cross_server_refs`, `get_schedule`
- All population methods: `build_graph`, `rebuild_graph`, `get_build_status`
- Private helpers: `_edges_from`, `_edges_to`, `_is_external`
- `EXTERNAL_KEYWORDS` constant

**`ports/interfaces.py`** — two Protocol definitions:
- `GraphStorePort`: `load(db_name) → dict`, `save(db_name, graph, meta)`, `exists(db_name)`,
  `list_databases(query) → list[str]`, `get_meta(db_name) → dict | None`
- `GraphBuilderPort`: `build(source_path) → dict` — runs graph_builder, returns raw graph dict

**`adapters/outbound/store.py`** — `JsonFileGraphStore` implements `GraphStorePort`:
- Reads/writes `graph.json` and `build_meta.json` under `GRAPH_STORE/<db_name>/`

**`adapters/outbound/builder_runner.py`** — `SubprocessGraphBuilder` implements `GraphBuilderPort`:
- Runs `python -m graph_builder.main <source_path>` as a subprocess
- Parses stdout JSON output into a graph dict

**`adapters/inbound/mcp.py`** — thin `@mcp.tool()` wrappers; each is one line:
```python
@mcp.tool()
def get_callers(db_name: str, sp_name: str) -> dict:
    return service.get_callers(db_name=db_name, sp_name=sp_name)
```

**`server.py`** — composition root (< 20 lines):
```python
store = JsonFileGraphStore(GRAPH_STORE)
builder = SubprocessGraphBuilder()
service = GraphService(store=store, builder=builder)
mcp = create_mcp_app(service)
if __name__ == "__main__": mcp.run()
```

### 2. Population tools

Three new MCP tools driven by `tests/features/graph_population.feature`:

| Tool | Domain method | Description |
|---|---|---|
| `build_graph(db_name, source_path)` | `GraphService.build_graph` | Runs graph_builder, persists result; status=built |
| `rebuild_graph(db_name, source_path)` | `GraphService.rebuild_graph` | Overwrites existing graph; status=rebuilt |
| `get_build_status(db_name)` | `GraphService.get_build_status` | Returns ready / not_built + metadata |

Build metadata stored as `<db_name>/build_meta.json`:
```json
{"built_at": "ISO-8601", "node_count": N, "edge_count": N, "source_path": "..."}
```

### 3. Test structure

```
tests/
├── unit/test_service.py         ← tests GraphService with stub GraphStorePort
├── integration/test_mcp.py      ← tests MCP tools via FastMCP Client
├── features/graph_queries.feature
├── features/graph_population.feature
└── step_defs/conftest.py        ← drives through full stack
```

---

## Consequences

### Positive
- `pytest tests/unit/ -v` runs without Docker, graph store, or graph_builder installed
- `build_graph` / `rebuild_graph` close the population loop: agents can now trigger graph
  construction from within the agentic pipeline
- `get_build_status` enables polling patterns: trigger build, poll until ready, then query
- Hexagonal boundary makes `SubprocessGraphBuilder` swappable for a direct Python import
  of `graph_builder` without touching any domain or adapter code

### Negative
- Two additional outbound adapter files (`store.py`, `builder_runner.py`)
- `SubprocessGraphBuilder` depends on `graph_builder` being installed and on PATH;
  projects that haven't run `setup/install.sh` will get a runtime error on `build_graph`
  (mitigated: `get_build_status` returns `not_built` gracefully; query tools still work
  for manually-populated stores)

### Dependencies
- Cornerstone ADR-0013 (hexagonal standard)
- `graph_builder` package (from `graph_builder.zip`, ADR-0010) — runtime dep for population tools
- FastMCP ≥ 2.0
