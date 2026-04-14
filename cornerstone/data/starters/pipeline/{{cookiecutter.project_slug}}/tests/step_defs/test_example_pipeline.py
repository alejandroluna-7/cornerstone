"""BDD step definitions for example_pipeline.feature.

Tests USAGE via the MCP tool interface — the same interface real agents use.
"""
import pandas as pd
import pytest
from kedro.io import DataCatalog, MemoryDataset
from kedro.runner import SequentialRunner
from pytest_bdd import given, parsers, scenarios, then, when

from {{cookiecutter.package_name}}.pipelines.example.pipeline import create_pipeline

scenarios("../features/example_pipeline.feature")

# ── State shared across steps within a scenario ───────────────────────────────

@pytest.fixture
def ctx() -> dict:
    return {}


# ── Given ─────────────────────────────────────────────────────────────────────

@given(parsers.parse("a raw dataset with columns {cols}"), target_fixture="ctx")
def raw_dataset_schema(ctx: dict) -> dict:
    ctx["schema"] = ["name", "active", "value"]
    return ctx


@given(
    parsers.parse("the parameters active_column is {active_col!r} and id_prefix is {prefix!r}"),
    target_fixture="ctx",
)
def params(ctx: dict, active_col: str, prefix: str) -> dict:
    ctx["active_col"] = active_col
    ctx["id_prefix"] = prefix
    return ctx


@given(
    parsers.parse("the raw dataset contains {n_active:d} active rows and {n_inactive:d} inactive rows"),
    target_fixture="ctx",
)
def raw_with_mixed(ctx: dict, n_active: int, n_inactive: int) -> dict:
    active_rows = [{"name": f"a_{i}", "active": True, "value": i} for i in range(n_active)]
    inactive_rows = [{"name": f"i_{i}", "active": False, "value": i} for i in range(n_inactive)]
    ctx["raw_df"] = pd.DataFrame(active_rows + inactive_rows)
    return ctx


@given("the raw dataset contains 0 rows", target_fixture="ctx")
def raw_empty(ctx: dict) -> dict:
    ctx["raw_df"] = pd.DataFrame({"name": [], "active": [], "value": []})
    return ctx


@given("the MCP server is running", target_fixture="ctx")
def mcp_running(ctx: dict, mcp_app: object) -> dict:
    ctx["mcp"] = mcp_app
    return ctx


# ── When ──────────────────────────────────────────────────────────────────────

@when("the example pipeline runs", target_fixture="ctx")
def run_pipeline(ctx: dict) -> dict:
    catalog = DataCatalog({
        "raw_data": MemoryDataset(ctx["raw_df"]),
        "params:active_column": MemoryDataset(ctx.get("active_col", "active")),
        "params:id_prefix": MemoryDataset(ctx.get("id_prefix", "rec")),
    })
    output = SequentialRunner().run(create_pipeline(), catalog)
    ctx["output"] = output
    ctx["run_status"] = "ok"
    return ctx


@when("I inspect the example pipeline structure", target_fixture="ctx")
def inspect_pipeline(ctx: dict) -> dict:
    ctx["pipeline"] = create_pipeline()
    return ctx


@when("an agent calls list_pipelines", target_fixture="ctx")
def call_list_pipelines(ctx: dict) -> dict:
    ctx["result"] = ctx["mcp"]._tool_manager.call_tool("list_pipelines", {})  # noqa: SLF001
    return ctx


@when(parsers.parse('an agent calls describe_pipeline with name {name!r}'), target_fixture="ctx")
def call_describe_pipeline(ctx: dict, name: str) -> dict:
    ctx["result"] = ctx["mcp"]._tool_manager.call_tool("describe_pipeline", {"name": name})  # noqa: SLF001
    return ctx


@when(parsers.parse('an agent calls visualize_dag with name {name!r}'), target_fixture="ctx")
def call_visualize_dag(ctx: dict, name: str) -> dict:
    ctx["result"] = ctx["mcp"]._tool_manager.call_tool("visualize_dag", {"name": name})  # noqa: SLF001
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then(parsers.parse("processed_data contains exactly {n:d} rows"))
def check_row_count(ctx: dict, n: int) -> None:
    result = ctx["output"]["processed_data"]
    assert len(result) == n


@then("no row in processed_data has active equal to false")
def check_no_inactive(ctx: dict) -> None:
    result = ctx["output"]["processed_data"]
    assert all(result["active"])


@then("every row in processed_data has a row_id column")
def check_row_id_column(ctx: dict) -> None:
    assert "row_id" in ctx["output"]["processed_data"].columns


@then(parsers.parse('row_ids are {ids}'))
def check_row_ids(ctx: dict, ids: str) -> None:
    expected = [s.strip().strip('"') for s in ids.split(",")]
    actual = list(ctx["output"]["processed_data"]["row_id"])
    assert actual == expected


@then(parsers.parse('the pipeline run status is {status!r}'))
def check_run_status(ctx: dict, status: str) -> None:
    assert ctx["run_status"] == status


@then(parsers.parse('it contains nodes {node_a!r} and {node_b!r}'))
def check_node_names(ctx: dict, node_a: str, node_b: str) -> None:
    names = {n.name for n in ctx["pipeline"].nodes}
    assert node_a in names
    assert node_b in names


@then(parsers.parse('{node!r} produces {dataset!r}'))
def check_node_produces(ctx: dict, node: str, dataset: str) -> None:
    n = next(n for n in ctx["pipeline"].nodes if n.name == node)
    assert dataset in n.outputs


@then(parsers.parse('{node!r} consumes {dataset!r}'))
def check_node_consumes(ctx: dict, node: str, dataset: str) -> None:
    n = next(n for n in ctx["pipeline"].nodes if n.name == node)
    assert dataset in n.inputs


@then(parsers.parse('the result contains {key!r} and {key2!r}'))
def check_result_contains_two(ctx: dict, key: str, key2: str) -> None:
    assert key in ctx["result"]
    assert key2 in ctx["result"]


@then(parsers.parse('the result contains {key!r}'))
def check_result_contains(ctx: dict, key: str) -> None:
    assert key in ctx["result"]


@then(parsers.parse('each entry has a {field!r} field'))
def check_each_has_field(ctx: dict, field: str) -> None:
    for v in ctx["result"].values():
        assert field in v


@then(parsers.parse('"nodes" includes {node!r}'))
def check_nodes_includes(ctx: dict, node: str) -> None:
    assert node in ctx["result"]["nodes"]


@then(parsers.parse('"inputs" includes {inp!r}'))
def check_inputs_includes(ctx: dict, inp: str) -> None:
    assert inp in ctx["result"]["inputs"]


@then(parsers.parse('"outputs" includes {out!r}'))
def check_outputs_includes(ctx: dict, out: str) -> None:
    assert out in ctx["result"]["outputs"]


@then(parsers.parse('the mermaid value starts with {prefix!r}'))
def check_mermaid_starts(ctx: dict, prefix: str) -> None:
    assert ctx["result"]["mermaid"].startswith(prefix)


@then(parsers.parse('the mermaid value contains {text!r}'))
def check_mermaid_contains(ctx: dict, text: str) -> None:
    assert text in ctx["result"]["mermaid"]
