"""
Integration tests for the MCP inbound adapter.
Wires the full hexagonal stack (real JsonFileGraphStore, stub builder)
and exercises every tool via the FastMCP in-process Client.
"""

import asyncio
import json
import pytest
from pathlib import Path


# ── Helpers ───────────────────────────────────────────────────────────────────


def _run(coro):
    """Run an async coroutine synchronously."""
    return asyncio.run(coro)


def _parse_result(raw) -> dict:
    """Extract the JSON dict from a FastMCP tool result (compatible with FastMCP 2.x)."""
    content = raw.content if hasattr(raw, "content") else raw
    first = content[0]
    text = first.text if hasattr(first, "text") else str(first)
    return json.loads(text)


_FACTURACION_GRAPH = {
    "nodes": [
        {"id": "sp_generar_factura"},
        {"id": "sp_calcular_impuesto"},
    ],
    "edges": [
        {"from": "sp_generar_factura", "to": "sp_calcular_impuesto", "type": "CALLS"},
        {"from": "sp_generar_factura", "to": "facturas", "type": "WRITES", "operation": "INSERT"},
        {"from": "sp_generar_factura", "to": "clientes", "type": "READS"},
        {"from": "sp_calcular_impuesto", "to": "impuestos", "type": "READS"},
    ],
    "cross_server_refs": {"sp_generar_factura": []},
    "schedule": {},
}

_FACTURACION_META = {
    "built_at": "2026-03-20T10:00:00",
    "node_count": 2,
    "edge_count": 4,
    "source_path": "/tmp/facturacion_src",
}


class _StubBuilder:
    def build(self, source_path: str) -> dict:  # pylint: disable=unused-argument
        return {
            "nodes": [{"id": "sp_stub"}],
            "edges": [],
            "cross_server_refs": {},
            "schedule": {},
        }


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def graph_store(tmp_path, monkeypatch) -> Path:
    store = tmp_path / "graph_store"
    store.mkdir()
    monkeypatch.setenv("GRAPH_STORE_PATH", str(store))
    db_dir = store / "FACTURACION"
    db_dir.mkdir()
    (db_dir / "graph.json").write_text(json.dumps(_FACTURACION_GRAPH))
    (db_dir / "build_meta.json").write_text(json.dumps(_FACTURACION_META))
    return store


@pytest.fixture
def app(graph_store):
    from graph_service.domain.service import GraphService
    from graph_service.adapters.outbound.store import JsonFileGraphStore
    from graph_service.adapters.inbound.mcp import create_mcp_app

    store = JsonFileGraphStore(str(graph_store))
    service = GraphService(store=store, builder=_StubBuilder())
    return create_mcp_app(service)


# ── Tests ─────────────────────────────────────────────────────────────────────


def test_get_callers_returns_list(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool(
                "get_callers", {"db_name": "FACTURACION", "sp_name": "sp_calcular_impuesto"}
            )
            result = _parse_result(raw)
            assert "callers" in result
            assert isinstance(result["callers"], list)
            assert "sp_generar_factura" in result["callers"]

    _run(_test())


def test_get_callees_returns_list(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool(
                "get_callees", {"db_name": "FACTURACION", "sp_name": "sp_generar_factura"}
            )
            result = _parse_result(raw)
            assert "callees" in result
            assert "sp_calcular_impuesto" in result["callees"]

    _run(_test())


def test_get_reads_returns_list(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool(
                "get_reads", {"db_name": "FACTURACION", "sp_name": "sp_generar_factura"}
            )
            result = _parse_result(raw)
            assert "reads" in result
            tables = [r["table"] for r in result["reads"]]
            assert "clientes" in tables

    _run(_test())


def test_get_writes_returns_list(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool(
                "get_writes", {"db_name": "FACTURACION", "sp_name": "sp_generar_factura"}
            )
            result = _parse_result(raw)
            assert "writes" in result
            for entry in result["writes"]:
                assert "table" in entry
                assert "operation" in entry

    _run(_test())


def test_list_databases(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool("list_databases", {"query": ""})
            result = _parse_result(raw)
            assert "FACTURACION" in result["databases"]

    _run(_test())


def test_get_build_status_ready(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool("get_build_status", {"db_name": "FACTURACION"})
            result = _parse_result(raw)
            assert result["status"] == "ready"
            assert "built_at" in result

    _run(_test())


def test_get_build_status_not_built(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool("get_build_status", {"db_name": "UNBUILT_DB"})
            result = _parse_result(raw)
            assert result["status"] == "not_built"

    _run(_test())


def test_missing_db_raises_error(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            try:
                await client.call_tool(
                    "get_callers", {"db_name": "NONEXISTENT_DB", "sp_name": "sp_any"}
                )
                pytest.fail("Expected an error for missing database")
            except Exception as exc:  # pylint: disable=broad-exception-caught
                assert "graph_builder" in str(exc).lower() or "NONEXISTENT_DB" in str(exc)

    _run(_test())


def test_query_graph_select_nodes(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            raw = await client.call_tool(
                "query_graph", {"db_name": "FACTURACION", "sql": "SELECT id FROM nodes"}
            )
            result = _parse_result(raw)
            assert "rows" in result
            assert "row_count" in result
            assert isinstance(result["rows"], list)
            ids = [r["id"] for r in result["rows"]]
            assert "sp_generar_factura" in ids

    _run(_test())


def test_query_graph_rejects_mutation(app):
    async def _test():
        from fastmcp import Client

        async with Client(app) as client:
            try:
                await client.call_tool(
                    "query_graph", {"db_name": "FACTURACION", "sql": "DELETE FROM nodes"}
                )
                pytest.fail("Expected rejection of DELETE query")
            except Exception:  # pylint: disable=broad-exception-caught
                pass  # any error is correct behaviour

    _run(_test())
