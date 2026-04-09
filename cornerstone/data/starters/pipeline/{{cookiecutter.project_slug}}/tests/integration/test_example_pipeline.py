"""Integration tests for the example pipeline using MemoryDataset.

We test USAGE: does running the pipeline with given catalog inputs
produce the expected catalog outputs? No I/O. No mocks.
MemoryDataset IS the correct testing tool — it's how Kedro intends pipelines to be tested.
"""
import pandas as pd
import pytest
from kedro.io import DataCatalog, MemoryDataset
from kedro.runner import SequentialRunner

from {{cookiecutter.package_name}}.pipelines.example.pipeline import create_pipeline


@pytest.fixture
def raw_data() -> pd.DataFrame:
    return pd.DataFrame({
        "name": ["alpha", "beta", "gamma", "delta", "epsilon"],
        "active": [True, False, True, False, True],
        "value": [10, 20, 30, 40, 50],
    })


@pytest.fixture
def catalog(raw_data: pd.DataFrame) -> DataCatalog:
    return DataCatalog({
        "raw_data": MemoryDataset(raw_data),
        "params:active_column": MemoryDataset("active"),
        "params:id_prefix": MemoryDataset("rec"),
    })


@pytest.fixture
def pipeline() -> object:
    return create_pipeline()


@pytest.fixture
def runner() -> SequentialRunner:
    return SequentialRunner()


class TestExamplePipelineEndToEnd:
    @pytest.mark.integration
    def test_pipeline_produces_processed_data(
        self, pipeline: object, catalog: DataCatalog, runner: SequentialRunner
    ) -> None:
        """Running the pipeline produces the expected output dataset."""
        output = runner.run(pipeline, catalog)
        assert "processed_data" in output

    @pytest.mark.integration
    def test_pipeline_filters_inactive_rows(
        self, pipeline: object, catalog: DataCatalog, runner: SequentialRunner
    ) -> None:
        output = runner.run(pipeline, catalog)
        result: pd.DataFrame = output["processed_data"]
        assert len(result) == 3
        assert all(result["active"])

    @pytest.mark.integration
    def test_pipeline_assigns_row_ids(
        self, pipeline: object, catalog: DataCatalog, runner: SequentialRunner
    ) -> None:
        output = runner.run(pipeline, catalog)
        result: pd.DataFrame = output["processed_data"]
        assert "row_id" in result.columns
        assert list(result["row_id"]) == ["rec_0", "rec_1", "rec_2"]

    @pytest.mark.integration
    def test_pipeline_with_empty_input(
        self, pipeline: object, runner: SequentialRunner
    ) -> None:
        empty_catalog = DataCatalog({
            "raw_data": MemoryDataset(pd.DataFrame({"name": [], "active": [], "value": []})),
            "params:active_column": MemoryDataset("active"),
            "params:id_prefix": MemoryDataset("rec"),
        })
        output = runner.run(pipeline, empty_catalog)
        assert len(output["processed_data"]) == 0


class TestExamplePipelineDag:
    def test_pipeline_has_expected_nodes(self, pipeline: object) -> None:
        node_names = {n.name for n in pipeline.nodes}
        assert "filter_active_node" in node_names
        assert "add_row_id_node" in node_names

    def test_pipeline_has_correct_inputs(self, pipeline: object) -> None:
        assert "raw_data" in pipeline.all_inputs()

    def test_pipeline_has_correct_output(self, pipeline: object) -> None:
        assert "processed_data" in pipeline.all_outputs()

    def test_intermediate_dataset_connects_nodes(self, pipeline: object) -> None:
        assert "filtered_data" in pipeline.all_inputs()
        assert "filtered_data" in pipeline.all_outputs()
