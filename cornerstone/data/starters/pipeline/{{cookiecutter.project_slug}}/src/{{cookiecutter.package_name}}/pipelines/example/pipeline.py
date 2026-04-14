"""Example pipeline DAG — connects nodes via DataCatalog names.

ADR-First: write an ADR before modifying this pipeline's structure.
BDD-First: write a .feature scenario before adding a new node.
"""
from kedro.pipeline import Pipeline, node, pipeline

from {{cookiecutter.package_name}}.pipelines.example.nodes import add_row_id, filter_active


def create_pipeline(**kwargs: object) -> Pipeline:
    """Returns the example pipeline.

    Catalog inputs required:
        raw_data            (pandas.DataFrame)
        params:active_column (str)
        params:id_prefix     (str)

    Catalog outputs produced:
        processed_data      (pandas.DataFrame)
    """
    return pipeline([
        node(
            func=filter_active,
            inputs=["raw_data", "params:active_column"],
            outputs="filtered_data",
            name="filter_active_node",
            tags=["preprocessing"],
        ),
        node(
            func=add_row_id,
            inputs=["filtered_data", "params:id_prefix"],
            outputs="processed_data",
            name="add_row_id_node",
            tags=["preprocessing"],
        ),
    ])
