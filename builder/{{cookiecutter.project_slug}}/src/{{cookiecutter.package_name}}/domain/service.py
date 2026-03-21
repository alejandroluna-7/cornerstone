"""
{{cookiecutter.project_name}} — Domain Service
Archetype: {{cookiecutter.archetype}}

Pure Python, zero framework imports.
Implement domain methods here; adapters/inbound/mcp.py calls these.
"""
from typing import Any


class DomainService:
    def __init__(self, store: Any) -> None:
        self._store = store

    def example_method(self, **kwargs) -> dict:
        """Example domain method stub — replace with real business logic."""
        raise NotImplementedError("example_method not yet implemented")
