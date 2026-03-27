"""
Ports (interfaces) for the Graph Service hexagonal architecture.
Only stdlib imports — no frameworks allowed here.
"""

from typing import Optional, Protocol, runtime_checkable


@runtime_checkable
class GraphStorePort(Protocol):
    def load(self, db_name: str) -> dict: ...
    def save(self, db_name: str, graph: dict, meta: dict) -> None: ...
    def exists(self, db_name: str) -> bool: ...
    def list_databases(self, query: str = "") -> list[str]: ...
    def get_meta(self, db_name: str) -> Optional[dict]: ...


@runtime_checkable
class GraphBuilderPort(Protocol):
    def build(self, source_path: str) -> dict: ...
