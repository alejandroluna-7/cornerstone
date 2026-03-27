"""
{{cookiecutter.project_name}} — MCP inbound adapter.
Thin @mcp.tool() wrappers; one line per tool body.
create_mcp_app(service) is the only public API.
"""
from fastmcp import FastMCP

from {{cookiecutter.package_name}}.domain.service import DomainService


def create_mcp_app(service: DomainService) -> FastMCP:
    mcp = FastMCP("{{cookiecutter.project_name}}")

    @mcp.tool()
    def example_tool(input: str) -> dict:
        """
        Example stub — replace with tools generated from your verified .feature files.
        Implement the corresponding method in domain/service.py.
        """
        raise NotImplementedError("example_tool not yet implemented")

    # ── Add tools below (generated from input/features/*.feature) ─────────────

    return mcp
