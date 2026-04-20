"""Catalog query adapter — reads DataCatalog metadata without running the pipeline."""
from pathlib import Path

from kedro.framework.session import KedroSession
from kedro.framework.startup import bootstrap_project


class CatalogAdapter:
    """Thin wrapper for catalog inspection (not for data loading in nodes)."""

    def __init__(self, project_path: Path | None = None) -> None:
        self._project_path = project_path or Path.cwd()
        bootstrap_project(self._project_path)

    def list_datasets(self) -> list[str]:
        """Return all dataset names registered in the catalog."""
        with KedroSession.create(project_path=self._project_path) as session:
            return session.load_context().catalog.list()
