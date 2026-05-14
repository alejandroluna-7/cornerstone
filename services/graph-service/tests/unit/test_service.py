"""
Unit tests for GraphService — domain layer only.
Uses stub implementations of GraphStorePort and GraphBuilderPort.
No FastMCP, no filesystem, no subprocess — runs in milliseconds.
"""

import pytest
from typing import Optional


# ── Stubs ─────────────────────────────────────────────────────────────────────


class _StubStore:
    """In-memory GraphStorePort stub."""

    def __init__(self):
        self._graphs: dict[str, dict] = {}
        self._meta: dict[str, dict] = {}

    def load(self, db_name: str) -> dict:
        if db_name not in self._graphs:
            raise FileNotFoundError(f"No graph found for '{db_name}'. Run graph_builder first.")
        return self._graphs[db_name]

    def save(self, db_name: str, graph: dict, meta: dict) -> None:
        self._graphs[db_name] = graph
        self._meta[db_name] = meta

    def exists(self, db_name: str) -> bool:
        return db_name in self._graphs

    def list_databases(self, query: str = "") -> list[str]:
        names = list(self._graphs.keys())
        if query:
            names = [n for n in names if query.lower() in n.lower()]
        return sorted(names)

    def get_meta(self, db_name: str) -> Optional[dict]:
        return self._meta.get(db_name)

    # Test helper
    def seed(self, db_name: str, graph: dict, meta: Optional[dict] = None) -> None:
        self._graphs[db_name] = graph
        if meta:
            self._meta[db_name] = meta


class _StubBuilder:
    """GraphBuilderPort stub; returns a configurable graph dict."""

    def __init__(self, graph: Optional[dict] = None):
        self._graph = graph or {
            "nodes": [{"id": "sp_a"}, {"id": "sp_b"}],
            "edges": [
                {"from": "sp_a", "to": "sp_b", "type": "CALLS"},
                {"from": "sp_a", "to": "tabla_x", "type": "READS"},
            ],
            "cross_server_refs": {},
            "schedule": {},
        }
        self.called_with: list[str] = []

    def build(self, source_path: str) -> dict:
        self.called_with.append(source_path)
        return self._graph


# ── Shared test graph ─────────────────────────────────────────────────────────

_TEST_GRAPH = {
    "nodes": [
        {"id": "sp_generar_factura"},
        {"id": "sp_calcular_impuesto"},
        {"id": "sp_enviar_notificacion"},
    ],
    "edges": [
        {"from": "sp_generar_factura", "to": "sp_calcular_impuesto", "type": "CALLS"},
        {"from": "sp_generar_factura", "to": "facturas", "type": "WRITES", "operation": "INSERT"},
        {"from": "sp_generar_factura", "to": "clientes", "type": "READS"},
        {"from": "sp_calcular_impuesto", "to": "impuestos", "type": "READS"},
        {
            "from": "sp_enviar_notificacion",
            "to": "email_queue",
            "type": "WRITES",
            "operation": "INSERT",
        },
    ],
    "cross_server_refs": {"sp_generar_factura": []},
    "schedule": {},
}

_TEST_META = {
    "built_at": "2026-03-20T10:00:00",
    "node_count": 3,
    "edge_count": 5,
    "source_path": "/tmp/facturacion_src",
}


@pytest.fixture
def store() -> _StubStore:
    s = _StubStore()
    s.seed("FACTURACION", _TEST_GRAPH, _TEST_META)
    return s


@pytest.fixture
def builder() -> _StubBuilder:
    return _StubBuilder()


@pytest.fixture
def svc(store, builder):
    from graph_service.domain.service import GraphService

    return GraphService(store=store, builder=builder)


# ── Query tool tests ──────────────────────────────────────────────────────────


class TestGetCallers:
    def test_returns_callers_list_and_count(self, svc):
        result = svc.get_callers(db_name="FACTURACION", sp_name="sp_calcular_impuesto")
        assert "callers" in result
        assert isinstance(result["callers"], list)
        assert "count" in result
        assert "sp_generar_factura" in result["callers"]

    def test_no_callers_returns_empty_list(self, svc):
        result = svc.get_callers(db_name="FACTURACION", sp_name="sp_generar_factura")
        assert result["callers"] == []
        assert result["count"] == 0

    def test_missing_db_raises(self, svc):
        with pytest.raises(FileNotFoundError):
            svc.get_callers(db_name="NONEXISTENT_DB", sp_name="sp_any")


class TestGetCallees:
    def test_returns_callees_list_and_count(self, svc):
        result = svc.get_callees(db_name="FACTURACION", sp_name="sp_generar_factura")
        assert "callees" in result
        assert "sp_calcular_impuesto" in result["callees"]
        assert result["count"] >= 1

    def test_no_callees_returns_empty_list(self, svc):
        result = svc.get_callees(db_name="FACTURACION", sp_name="sp_calcular_impuesto")
        assert result["callees"] == []


class TestGetReads:
    def test_returns_reads_list(self, svc):
        result = svc.get_reads(db_name="FACTURACION", sp_name="sp_generar_factura")
        assert "reads" in result
        tables = [r["table"] for r in result["reads"]]
        assert "clientes" in tables

    def test_each_entry_has_table_field(self, svc):
        result = svc.get_reads(db_name="FACTURACION", sp_name="sp_generar_factura")
        for entry in result["reads"]:
            assert "table" in entry


class TestGetWrites:
    def test_returns_writes_list(self, svc):
        result = svc.get_writes(db_name="FACTURACION", sp_name="sp_generar_factura")
        assert "writes" in result
        tables = [w["table"] for w in result["writes"]]
        assert "facturas" in tables

    def test_each_entry_has_table_and_operation(self, svc):
        result = svc.get_writes(db_name="FACTURACION", sp_name="sp_generar_factura")
        for entry in result["writes"]:
            assert "table" in entry
            assert "operation" in entry


class TestGetSideEffects:
    def test_internal_writes_only_is_testable(self, svc):
        result = svc.get_side_effects(db_name="FACTURACION", sp_name="sp_calcular_impuesto")
        assert result["classification"] == "TESTABLE"
        assert "BEGIN TRAN" in result["recommendation"]

    def test_external_write_is_untestable(self, svc):
        result = svc.get_side_effects(db_name="FACTURACION", sp_name="sp_enviar_notificacion")
        assert result["classification"] == "UNTESTABLE"
        assert "email_queue" in result["external_writes"]

    def test_sp_with_no_writes_is_testable(self, svc):
        # sp_calcular_impuesto only reads — TESTABLE
        result = svc.get_side_effects(db_name="FACTURACION", sp_name="sp_calcular_impuesto")
        assert result["classification"] == "TESTABLE"


class TestGetEntryPoints:
    def test_returns_entry_points_list(self, svc):
        result = svc.get_entry_points(db_name="FACTURACION")
        assert "entry_points" in result
        assert isinstance(result["entry_points"], list)

    def test_callee_excluded_from_entry_points(self, svc):
        # sp_calcular_impuesto is a callee — must not be an entry point
        result = svc.get_entry_points(db_name="FACTURACION")
        assert "sp_calcular_impuesto" not in result["entry_points"]

    def test_root_callers_included_in_entry_points(self, svc):
        result = svc.get_entry_points(db_name="FACTURACION")
        assert "sp_generar_factura" in result["entry_points"]


class TestGetCrossServerRefs:
    def test_returns_cross_server_refs_and_count(self, svc):
        result = svc.get_cross_server_refs(db_name="FACTURACION", sp_name="sp_generar_factura")
        assert "cross_server_refs" in result
        assert "count" in result
        assert isinstance(result["cross_server_refs"], list)


class TestListDatabases:
    def test_returns_seeded_databases(self, svc):
        result = svc.list_databases(query="")
        assert "databases" in result
        assert "FACTURACION" in result["databases"]

    def test_filter_narrows_results(self, svc, store):
        store.seed("NOMINA", _TEST_GRAPH)
        result = svc.list_databases(query="FAC")
        assert "FACTURACION" in result["databases"]
        assert "NOMINA" not in result["databases"]

    def test_empty_query_returns_all(self, svc, store):
        store.seed("NOMINA", _TEST_GRAPH)
        result = svc.list_databases(query="")
        assert len(result["databases"]) >= 2


# ── Population tool tests ─────────────────────────────────────────────────────


class TestBuildGraph:
    def test_build_persists_graph_and_returns_built(self, svc, store):
        result = svc.build_graph(db_name="NEW_DB", source_path="/tmp/new_db_src")
        assert result["status"] == "built"
        assert result["node_count"] > 0
        assert store.exists("NEW_DB")

    def test_build_invokes_builder_with_source_path(self, svc, builder):
        svc.build_graph(db_name="NEW_DB", source_path="/tmp/src")
        assert "/tmp/src" in builder.called_with

    def test_build_saves_metadata(self, svc, store):
        svc.build_graph(db_name="NEW_DB", source_path="/tmp/src")
        meta = store.get_meta("NEW_DB")
        assert meta is not None
        assert "built_at" in meta
        assert "node_count" in meta
        assert meta["source_path"] == "/tmp/src"


class TestRebuildGraph:
    def test_rebuild_replaces_existing_graph(self, svc, store):
        # FACTURACION already seeded; rebuild should overwrite it
        result = svc.rebuild_graph(db_name="FACTURACION", source_path="/tmp/updated_src")
        assert result["status"] == "rebuilt"
        assert store.exists("FACTURACION")

    def test_rebuild_updates_metadata_source_path(self, svc, store):
        svc.rebuild_graph(db_name="FACTURACION", source_path="/tmp/updated_src")
        meta = store.get_meta("FACTURACION")
        assert meta["source_path"] == "/tmp/updated_src"


class TestGetBuildStatus:
    def test_ready_when_graph_exists(self, svc):
        result = svc.get_build_status(db_name="FACTURACION")
        assert result["status"] == "ready"
        assert "built_at" in result
        assert "node_count" in result

    def test_not_built_when_no_graph(self, svc):
        result = svc.get_build_status(db_name="UNBUILT_DB")
        assert result["status"] == "not_built"
        assert "built_at" not in result or result.get("built_at") is None


class TestQueryGraph:
    def test_select_nodes_returns_rows_and_count(self, svc):
        result = svc.query_graph(db_name="FACTURACION", sql="SELECT id FROM nodes")
        assert "rows" in result
        assert "row_count" in result
        assert isinstance(result["rows"], list)
        assert result["row_count"] == len(result["rows"])
        ids = [r["id"] for r in result["rows"]]
        assert "sp_generar_factura" in ids

    def test_select_edges_filtered_by_type(self, svc):
        result = svc.query_graph(
            db_name="FACTURACION", sql="SELECT from_node, to_node FROM edges WHERE type = 'CALLS'"
        )
        assert result["row_count"] >= 1
        row = result["rows"][0]
        assert "from_node" in row
        assert "to_node" in row

    def test_aggregate_query_returns_grouped_results(self, svc):
        result = svc.query_graph(
            db_name="FACTURACION",
            sql="SELECT type, COUNT(*) as cnt FROM edges GROUP BY type ORDER BY cnt DESC",
        )
        assert result["row_count"] >= 1
        assert "type" in result["rows"][0]

    def test_with_query_is_allowed(self, svc):
        result = svc.query_graph(
            db_name="FACTURACION",
            sql="WITH e AS (SELECT * FROM edges) SELECT COUNT(*) as total FROM e",
        )
        assert result["row_count"] == 1

    def test_response_echoes_db_name_and_sql(self, svc):
        sql = "SELECT id FROM nodes"
        result = svc.query_graph(db_name="FACTURACION", sql=sql)
        assert result["db_name"] == "FACTURACION"
        assert result["sql"] == sql

    def test_delete_raises_value_error(self, svc):
        with pytest.raises(ValueError, match="SELECT"):
            svc.query_graph(db_name="FACTURACION", sql="DELETE FROM nodes")

    def test_drop_raises_value_error(self, svc):
        with pytest.raises(ValueError, match="SELECT"):
            svc.query_graph(db_name="FACTURACION", sql="DROP TABLE nodes")

    def test_insert_rejected_by_pragma(self, svc):
        with pytest.raises(Exception):
            svc.query_graph(
                db_name="FACTURACION",
                sql="WITH q AS (SELECT 1) INSERT INTO nodes VALUES ('evil')",
            )

    def test_missing_db_raises_file_not_found(self, svc):
        with pytest.raises(FileNotFoundError):
            svc.query_graph(db_name="NONEXISTENT_DB", sql="SELECT id FROM nodes")
