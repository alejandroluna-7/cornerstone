"""Kedro pipeline registry — auto-discovers all create_pipeline() functions."""
from kedro.framework.project import find_pipelines
from kedro.pipeline import Pipeline


def register_pipelines() -> dict[str, Pipeline]:
    """Return a mapping of pipeline names to Pipeline objects."""
    pipelines = find_pipelines()
    pipelines["__default__"] = sum(pipelines.values())
    return pipelines
