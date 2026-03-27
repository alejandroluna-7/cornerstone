"""
Graph Service — composition root.
Wires the hexagonal stack and exposes the FastMCP app.
"""

import os

from graph_service.adapters.inbound.mcp import create_mcp_app
from graph_service.adapters.outbound.builder_runner import SubprocessGraphBuilder
from graph_service.adapters.outbound.store import JsonFileGraphStore
from graph_service.domain.service import GraphService

_store_path = os.environ.get("GRAPH_STORE_PATH", "./store/graphs")
_store = JsonFileGraphStore(_store_path)
_builder = SubprocessGraphBuilder()
_service = GraphService(store=_store, builder=_builder)

mcp = create_mcp_app(_service)

if __name__ == "__main__":
    mcp.run()
