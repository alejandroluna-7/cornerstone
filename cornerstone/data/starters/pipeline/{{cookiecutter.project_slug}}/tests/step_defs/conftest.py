"""Shared BDD step fixtures for pipeline scenarios."""
import pandas as pd
import pytest
from kedro.io import DataCatalog, MemoryDataset
from kedro.runner import SequentialRunner

from {{cookiecutter.package_name}}.adapters.inbound.mcp import create_mcp_app
from {{cookiecutter.package_name}}.pipelines.example.pipeline import create_pipeline
from {{cookiecutter.package_name}}.ports.interfaces import IPipelineRunner


class FakePipelineRunner(IPipelineRunner):
    """In-memory runner used in BDD steps — no KedroSession, no file I/O."""

    def __init__(self) -> None:
        self._pipeline = create_pipeline()
        self._runner = SequentialRunner()

    def _make_catalog(self, raw: pd.DataFrame, active_col: str, prefix: str) -> DataCatalog:
        return DataCatalog({
            "raw_data": MemoryDataset(raw),
            "params:active_column": MemoryDataset(active_col),
            "params:id_prefix": MemoryDataset(prefix),
        })

    def list_pipelines(self) -> dict:
        return {
            "example": {"node_count": len(self._pipeline.nodes)},
            "__default__": {"node_count": len(self._pipeline.nodes)},
        }

    def describe_pipeline(self, name: str) -> dict:
        if name not in {"example", "__default__"}:
            return {"error": f"Pipeline '{name}' not found", "available": ["example", "__default__"]}
        return {
            "name": name,
            "nodes": [n.name for n in self._pipeline.nodes],
            "inputs": sorted(self._pipeline.inputs()),
            "outputs": sorted(self._pipeline.outputs()),
        }

    def run_pipeline(self, name: str, params: dict) -> dict:
        return {"run_id": "test-run", "status": "ok", "error": None}

    def get_catalog_entry(self, dataset_name: str) -> dict:
        known = ["raw_data", "filtered_data", "processed_data"]
        if dataset_name not in known:
            return {"error": f"Dataset '{dataset_name}' not found", "available": known}
        return {"name": dataset_name, "type": "MemoryDataset", "config": {}}

    def visualize_dag(self, name: str) -> dict:
        return {"pipeline": name, "mermaid": "graph LR\n    raw_data --> filter_active_node"}


@pytest.fixture
def fake_runner() -> FakePipelineRunner:
    return FakePipelineRunner()


@pytest.fixture
def mcp_app(fake_runner: FakePipelineRunner) -> object:
    return create_mcp_app(fake_runner)
