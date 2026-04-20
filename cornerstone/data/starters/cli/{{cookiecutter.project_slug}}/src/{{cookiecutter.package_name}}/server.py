"""
{{cookiecutter.project_name}} — composition root.
Wires the hexagonal stack and exposes the FastMCP app.
"""
import os

from {{cookiecutter.package_name}}.adapters.inbound.mcp import create_mcp_app
from {{cookiecutter.package_name}}.adapters.outbound.store import JsonFileStore
from {{cookiecutter.package_name}}.domain.service import DomainService

_store_path = os.environ.get("STORE_PATH", "./store/data")
_store = JsonFileStore(_store_path)
_service = DomainService(store=_store)

mcp = create_mcp_app(_service)

if __name__ == "__main__":  # pragma: no cover
    mcp.run()  # pragma: no cover
