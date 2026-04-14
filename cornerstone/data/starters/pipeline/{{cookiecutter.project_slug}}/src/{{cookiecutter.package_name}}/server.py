"""Composition root — wires KedroSessionRunner → MCP inbound adapter."""
from pathlib import Path

from {{cookiecutter.package_name}}.adapters.inbound.mcp import create_mcp_app
from {{cookiecutter.package_name}}.adapters.outbound.runner import KedroSessionRunner

_runner = KedroSessionRunner(project_path=Path.cwd())
mcp = create_mcp_app(_runner)


def main() -> None:
    """Entry point for `{{cookiecutter.package_name}}-mcp` command."""
    mcp.run()


if __name__ == "__main__":
    main()
