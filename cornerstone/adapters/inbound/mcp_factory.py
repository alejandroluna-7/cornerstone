"""Factory MCP server — three tools: list_starters, get_starter_schema, scaffold_project.

ADR-0026 §4: Factory MCP contract.
"""

from __future__ import annotations

from fastmcp import FastMCP

from cornerstone.domain.scaffold import (
    get_starter_schema,
    list_starters_data,
    scaffold_project,
)

mcp = FastMCP(
    "cornerstone-factory",
    instructions=(
        "Cornerstone scaffold factory. Call list_starters first to discover "
        "available archetypes, then get_starter_schema to inspect variables, "
        "then scaffold_project to generate. Always use list_starters first."
    ),
)


@mcp.tool()
def list_starters() -> list[dict]:
    """List all available Cornerstone starters."""
    return list_starters_data()


@mcp.tool()
def get_starter_schema_tool(starter: str) -> dict:
    """Return the cookiecutter.json schema for a named starter."""
    return get_starter_schema(starter)


@mcp.tool()
def scaffold_project_tool(starter: str, name: str, output_dir: str = ".") -> dict:
    """Generate a new project from the named starter template."""
    return scaffold_project(starter, name, output_dir)


def serve_mcp() -> None:
    """Start the Factory MCP server (blocking)."""
    mcp.run()
