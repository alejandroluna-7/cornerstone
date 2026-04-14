"""Abstract ports — the boundary between the MCP adapter and Kedro."""
from abc import ABC, abstractmethod


class IPipelineRunner(ABC):
    """Port for executing and inspecting Kedro pipelines."""

    @abstractmethod
    def list_pipelines(self) -> dict[str, object]:
        """Return all registered pipeline names with node counts."""
        ...

    @abstractmethod
    def describe_pipeline(self, name: str) -> dict[str, object]:
        """Return nodes, inputs, and outputs for a named pipeline."""
        ...

    @abstractmethod
    def run_pipeline(self, name: str, params: dict[str, object]) -> dict[str, object]:
        """Execute a named pipeline with optional parameter overrides.

        Returns:
            {"run_id": str, "status": "ok" | "error", "error": str | None}
        """
        ...

    @abstractmethod
    def get_catalog_entry(self, dataset_name: str) -> dict[str, object]:
        """Return type, filepath, and metadata for a catalog entry."""
        ...

    @abstractmethod
    def visualize_dag(self, name: str) -> dict[str, object]:
        """Return a Mermaid diagram string for the named pipeline's DAG."""
        ...
