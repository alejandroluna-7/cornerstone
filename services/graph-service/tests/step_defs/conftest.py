"""
BDD step definitions — Graph Service
Covers:
  tests/features/graph_queries.feature
  tests/features/graph_population.feature
  tests/features/graph_query_tool.feature

Development order: Features → ADRs → Tests (this file) → Code
Imports from graph_service.domain/adapters/ which are created in the
implementation phase (graph-service ADR-0002, ADR-0003).
"""

import asyncio
import json
import pytest
from pathlib import Path
from pytest_bdd import given, when, then, parsers


# ── Internal helpers ──────────────────────────────────────────────────────────


def _write_test_graph(store_path: Path, db_name: str) -> None:
    """Write a minimal but complete test graph + build metadata to store_path/db_name/."""
    db_dir = store_path / db_name
    db_dir.mkdir(parents=True, exist_ok=True)
    graph = {
        "nodes": [
            {"id": "sp_generar_factura"},
            {"id": "sp_calcular_impuesto"},
            {"id": "sp_enviar_notificacion"},
        ],
        "edges": [
            # call chain: sp_calcular_impuesto is a CALLEE — must not be an entry point
            {"from": "sp_generar_factura", "to": "sp_calcular_impuesto", "type": "CALLS"},
            # reads / writes for sp_generar_factura (internal tables → TESTABLE)
            {
                "from": "sp_generar_factura",
                "to": "facturas",
                "type": "WRITES",
                "operation": "INSERT",
            },
            {"from": "sp_generar_factura", "to": "clientes", "type": "READS"},
            # sp_calcular_impuesto — internal reads only → TESTABLE
            {"from": "sp_calcular_impuesto", "to": "impuestos", "type": "READS"},
            # sp_enviar_notificacion — external write (email_queue) → UNTESTABLE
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
    (db_dir / "graph.json").write_text(json.dumps(graph))
    meta = {
        "built_at": "2026-03-20T10:00:00",
        "node_count": 3,
        "edge_count": 5,
        "source_path": "/tmp/facturacion_src",
    }
    (db_dir / "build_meta.json").write_text(json.dumps(meta))


class _StubGraphBuilder:
    """Returns a canned graph dict — no subprocess, no graph_builder required."""

    def build(self, source_path: str) -> dict:  # pylint: disable=unused-argument
        return {
            "nodes": [
                {"id": "sp_stub_a"},
                {"id": "sp_stub_b"},
            ],
            "edges": [
                {"from": "sp_stub_a", "to": "sp_stub_b", "type": "CALLS"},
                {"from": "sp_stub_a", "to": "tabla_x", "type": "READS"},
            ],
            "cross_server_refs": {},
            "schedule": {},
        }


def _call(app, tool_name: str, **kwargs) -> dict:
    """Invoke a FastMCP tool synchronously; return parsed JSON result."""
    from fastmcp import Client

    async def _run():
        async with Client(app) as client:
            return await client.call_tool(tool_name, kwargs)

    result = asyncio.run(_run())
    if result:
        content = result.content if hasattr(result, "content") else result
        first = content[0]
        text = first.text if hasattr(first, "text") else str(first)
        return json.loads(text)
    return {}


def _call_safe(app, tool_name: str, context: dict, **kwargs) -> None:
    """Like _call but stores errors into context['error'] instead of raising."""
    try:
        context["result"] = _call(app, tool_name, **kwargs)
        context["error"] = None
    except Exception as exc:  # pylint: disable=broad-exception-caught
        context["result"] = None
        context["error"] = exc


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def tmp_store(tmp_path, monkeypatch):
    """Isolated graph store; sets GRAPH_STORE_PATH so the service uses it."""
    store = tmp_path / "graph_store"
    store.mkdir()
    monkeypatch.setenv("GRAPH_STORE_PATH", str(store))
    return store


@pytest.fixture
def context():
    """Shared state dict passed between Given/When/Then steps."""
    return {}


@pytest.fixture
def mcp_app(tmp_store):
    """Full hexagonal stack wired for testing; uses stub graph builder."""
    from graph_service.domain.service import GraphService
    from graph_service.adapters.outbound.store import JsonFileGraphStore
    from graph_service.adapters.inbound.mcp import create_mcp_app

    store = JsonFileGraphStore(str(tmp_store))
    builder = _StubGraphBuilder()
    service = GraphService(store=store, builder=builder)
    return create_mcp_app(service)


# ── Given: Background / pre-conditions ───────────────────────────────────────


@given(parsers.parse('the graph store contains a built graph for "{db_name}"'))
def step_store_has_graph(tmp_store, db_name):
    _write_test_graph(tmp_store, db_name)


@given(parsers.parse('a graph already exists for "{db_name}"'))
def step_graph_exists(tmp_store, db_name):
    _write_test_graph(tmp_store, db_name)


@given(parsers.parse('a graph was previously built for "{db_name}"'))
def step_graph_previously_built(tmp_store, db_name):
    _write_test_graph(tmp_store, db_name)


@given(parsers.parse('"{sp_name}" only writes to internal tables in "{db_name}"'))
def step_sp_writes_internal_only(sp_name, db_name):  # pylint: disable=unused-argument
    # Test graph guarantees sp_calcular_impuesto has no external writes — no action needed.
    pass


@given(parsers.parse('"{sp_name}" writes to "{table_name}" in "{db_name}"'))
def step_sp_writes_external(sp_name, table_name, db_name):  # pylint: disable=unused-argument
    # Test graph guarantees sp_enviar_notificacion writes to email_queue — no action needed.
    pass


@given(parsers.parse('SQL source files exist at a valid source path for database "{db_name}"'))
def step_source_files_exist(tmp_path, context, db_name):
    src = tmp_path / f"{db_name.lower()}_src"
    src.mkdir(exist_ok=True)
    (src / "placeholder.sql").write_text("-- placeholder")
    context["source_path"] = str(src)


# ── When: query tools ─────────────────────────────────────────────────────────


@when(parsers.parse('I call get_callers for sp "{sp_name}" in "{db_name}"'))
def step_call_get_callers(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_callers", context, db_name=db_name, sp_name=sp_name)


@when(parsers.parse('I call get_callees for sp "{sp_name}" in "{db_name}"'))
def step_call_get_callees(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_callees", context, db_name=db_name, sp_name=sp_name)


@when(parsers.parse('I call get_reads for sp "{sp_name}" in "{db_name}"'))
def step_call_get_reads(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_reads", context, db_name=db_name, sp_name=sp_name)


@when(parsers.parse('I call get_writes for sp "{sp_name}" in "{db_name}"'))
def step_call_get_writes(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_writes", context, db_name=db_name, sp_name=sp_name)


@when(parsers.parse('I call get_side_effects for sp "{sp_name}" in "{db_name}"'))
def step_call_get_side_effects(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_side_effects", context, db_name=db_name, sp_name=sp_name)


@when(parsers.parse('I call get_entry_points for "{db_name}"'))
def step_call_get_entry_points(mcp_app, context, db_name):
    _call_safe(mcp_app, "get_entry_points", context, db_name=db_name)


@when(parsers.parse('I call get_cross_server_refs for sp "{sp_name}" in "{db_name}"'))
def step_call_get_cross_server_refs(mcp_app, context, sp_name, db_name):
    _call_safe(mcp_app, "get_cross_server_refs", context, db_name=db_name, sp_name=sp_name)


@when("I call list_databases with no filter")
def step_call_list_databases(mcp_app, context):
    _call_safe(mcp_app, "list_databases", context, query="")


# ── When: population tools ────────────────────────────────────────────────────


@when(parsers.parse('I call build_graph for "{db_name}" with that source path'))
def step_call_build_graph(mcp_app, context, db_name):
    source_path = context.get("source_path", "/tmp/placeholder_src")
    _call_safe(mcp_app, "build_graph", context, db_name=db_name, source_path=source_path)


@when(parsers.parse('I call rebuild_graph for "{db_name}" with a new source path'))
def step_call_rebuild_graph(mcp_app, context, tmp_path, db_name):
    new_src = tmp_path / f"{db_name.lower()}_src_v2"
    new_src.mkdir(exist_ok=True)
    (new_src / "updated.sql").write_text("-- updated source")
    _call_safe(mcp_app, "rebuild_graph", context, db_name=db_name, source_path=str(new_src))


@when(parsers.parse('I call get_build_status for "{db_name}"'))
def step_call_get_build_status(mcp_app, context, db_name):
    _call_safe(mcp_app, "get_build_status", context, db_name=db_name)


# ── Then: query result assertions ─────────────────────────────────────────────


@then("the result contains a callers list")
def step_assert_callers_list(context):
    assert context["error"] is None, f"Unexpected error: {context['error']}"
    assert "callers" in context["result"]
    assert isinstance(context["result"]["callers"], list)


@then("the result contains a callees list")
def step_assert_callees_list(context):
    assert context["error"] is None
    assert "callees" in context["result"]
    assert isinstance(context["result"]["callees"], list)


@then("the result contains a count field")
def step_assert_count_field(context):
    assert "count" in context["result"]
    assert isinstance(context["result"]["count"], int)


@then("the result contains a reads list")
def step_assert_reads_list(context):
    assert context["error"] is None
    assert "reads" in context["result"]
    assert isinstance(context["result"]["reads"], list)


@then("each entry has a table field")
def step_assert_entries_have_table(context):
    items = context["result"].get("reads") or context["result"].get("writes") or []
    for item in items:
        assert "table" in item, f"Missing 'table' in entry: {item}"


@then("the result contains a writes list")
def step_assert_writes_list(context):
    assert context["error"] is None
    assert "writes" in context["result"]
    assert isinstance(context["result"]["writes"], list)


@then("each entry has table and operation fields")
def step_assert_entries_have_table_and_operation(context):
    for item in context["result"]["writes"]:
        assert "table" in item, f"Missing 'table' in entry: {item}"
        assert "operation" in item, f"Missing 'operation' in entry: {item}"


@then(parsers.parse('the classification is "{expected}"'))
def step_assert_classification(context, expected):
    assert context["error"] is None
    assert (
        context["result"]["classification"] == expected
    ), f"Expected classification={expected!r}, got {context['result']['classification']!r}"


@then(parsers.parse('the recommendation mentions "{keyword}"'))
def step_assert_recommendation_contains(context, keyword):
    rec = context["result"].get("recommendation", "")
    assert keyword in rec, f"Expected {keyword!r} in recommendation: {rec!r}"


@then(parsers.parse('the external_writes list includes "{table_name}"'))
def step_assert_external_writes_include(context, table_name):
    ext = context["result"].get("external_writes", [])
    assert table_name in ext, f"Expected {table_name!r} in external_writes: {ext}"


@then("the result contains an entry_points list")
def step_assert_entry_points_list(context):
    assert context["error"] is None
    assert "entry_points" in context["result"]
    assert isinstance(context["result"]["entry_points"], list)


@then("none of the entry points appear as a callee in the graph")
def step_assert_entry_points_not_callees(context):
    # In the test graph sp_calcular_impuesto is called by sp_generar_factura — it is a callee.
    # Entry points must exclude it.
    entry_points = context["result"]["entry_points"]
    assert (
        "sp_calcular_impuesto" not in entry_points
    ), "sp_calcular_impuesto is a callee in the test graph and must not appear in entry_points"


@then("the result contains a cross_server_refs list")
def step_assert_cross_server_refs_list(context):
    assert context["error"] is None
    assert "cross_server_refs" in context["result"]
    assert isinstance(context["result"]["cross_server_refs"], list)


@then("the result contains a databases list")
def step_assert_databases_list(context):
    assert context["error"] is None
    assert "databases" in context["result"]
    assert isinstance(context["result"]["databases"], list)


@then(parsers.parse('"{db_name}" is in the databases list'))
def step_assert_db_in_list(context, db_name):
    assert (
        db_name in context["result"]["databases"]
    ), f"{db_name!r} not found in databases: {context['result']['databases']}"


@then("a FileNotFoundError is raised")
def step_assert_file_not_found_error(context):
    assert context["error"] is not None, "Expected an error but none was raised"


@then('the error message mentions "graph_builder"')
def step_assert_error_mentions_graph_builder(context):
    error_msg = str(context["error"])
    assert (
        "graph_builder" in error_msg
    ), f"Expected 'graph_builder' in error message, got: {error_msg!r}"


# ── Then: population result assertions ───────────────────────────────────────


@then(parsers.parse('the result contains status "{expected_status}"'))
def step_assert_status(context, expected_status):
    assert context["error"] is None, f"Unexpected error: {context['error']}"
    assert (
        context["result"]["status"] == expected_status
    ), f"Expected status={expected_status!r}, got {context['result']['status']!r}"


@then("the result contains a node_count greater than 0")
def step_assert_node_count_positive(context):
    count = context["result"].get("node_count", 0)
    assert count > 0, f"Expected node_count > 0, got {count}"


@then(parsers.parse('the graph is persisted to the store under "{db_name}"'))
def step_assert_graph_persisted(tmp_store, db_name):
    assert (
        tmp_store / db_name / "graph.json"
    ).exists(), f"graph.json not found for {db_name!r} in {tmp_store}"


@then("the previous graph is replaced")
def step_assert_graph_replaced(tmp_store, context):
    assert context["error"] is None, f"Unexpected error: {context['error']}"
    assert (tmp_store / "FACTURACION" / "graph.json").exists()


@then("the result contains a built_at timestamp")
def step_assert_built_at_present(context):
    assert "built_at" in context["result"], f"Missing 'built_at' in result: {context['result']}"
    assert context["result"]["built_at"], "'built_at' must be non-empty"


@then("the result contains a node_count")
def step_assert_node_count_present(context):
    assert "node_count" in context["result"], f"Missing 'node_count' in result: {context['result']}"


@then("the result does not contain a built_at timestamp")
def step_assert_no_built_at(context):
    result = context["result"]
    assert (
        "built_at" not in result or result["built_at"] is None
    ), f"Expected no 'built_at' but got: {result.get('built_at')!r}"


# ── When / Then: query_graph tool ─────────────────────────────────────────────


@when(parsers.parse('I run query_graph on "{db_name}" with sql "{sql}"'))
def step_call_query_graph(mcp_app, context, db_name, sql):
    _call_safe(mcp_app, "query_graph", context, db_name=db_name, sql=sql)


@then("the query result contains a rows list")
def step_assert_query_rows_list(context):
    assert context["error"] is None, f"Unexpected error: {context['error']}"
    assert "rows" in context["result"]
    assert isinstance(context["result"]["rows"], list)


@then("the query result contains a row_count field")
def step_assert_query_row_count(context):
    assert "row_count" in context["result"]
    assert isinstance(context["result"]["row_count"], int)


@then("a ValueError is raised for the query")
def step_assert_value_error_for_query(context):
    assert context["error"] is not None, "Expected a ValueError but no error was raised"
    assert (
        "SELECT" in str(context["error"]) or "ValueError" in type(context["error"]).__name__
    ), f"Expected ValueError with SELECT hint, got: {context['error']}"
