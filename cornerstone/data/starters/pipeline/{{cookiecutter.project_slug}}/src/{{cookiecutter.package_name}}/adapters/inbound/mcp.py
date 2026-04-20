"""MCP inbound adapter — thin FastMCP wrappers over IPipelineRunner.

Rule: one line per tool body. All logic lives in the port implementation.
Tools are generated from tests/features/ scenarios — do not add tools without a .feature first.
"""
from fastmcp import FastMCP

from {{cookiecutter.package_name}}.ports.interfaces import IPipelineRunner


def create_mcp_app(runner: IPipelineRunner) -> FastMCP:
    """Wire FastMCP tools to the pipeline runner port."""
    mcp = FastMCP("{{cookiecutter.project_name}}")

    @mcp.tool()
    def list_pipelines() -> dict:
        """List all registered Kedro pipelines with their node counts."""
        return runner.list_pipelines()

    @mcp.tool()
    def describe_pipeline(name: str) -> dict:
        """Return nodes, inputs, and outputs for a named pipeline."""
        return runner.describe_pipeline(name)

    @mcp.tool()
    def run_pipeline(name: str, params: dict | None = None) -> dict:
        """Execute a named Kedro pipeline with optional parameter overrides.

        Args:
            name: Pipeline name (use list_pipelines to discover names).
            params: Optional parameter overrides (e.g. {"chunk_size": 3000}).

        Returns:
            {"run_id": str, "status": "ok" | "error", "error": str | None}
        """
        return runner.run_pipeline(name, params or {})

    @mcp.tool()
    def get_catalog_entry(dataset_name: str) -> dict:
        """Return type, filepath, and metadata for a catalog entry."""
        return runner.get_catalog_entry(dataset_name)

    @mcp.tool()
    def visualize_dag(name: str) -> dict:
        """Return a Mermaid diagram of the named pipeline's DAG."""
        return runner.visualize_dag(name)

    return mcp
