"""
JsonFileGraphStore — outbound adapter implementing GraphStorePort.
Reads/writes graph.json and build_meta.json under GRAPH_STORE_PATH/<db_name>/.
"""

import json
from pathlib import Path
from typing import Optional


_GRAPH_FILENAME = "graph.json"
_META_FILENAME = "build_meta.json"


class JsonFileGraphStore:
    def __init__(self, store_path: str) -> None:
        self._root = Path(store_path)

    def load(self, db_name: str) -> dict:
        path = self._root / db_name / _GRAPH_FILENAME
        if not path.exists():
            raise FileNotFoundError(
                f"No graph found for '{db_name}'. "
                f"Run graph_builder against the source files first. "
                f"Expected: {path}"
            )
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def save(self, db_name: str, graph: dict, meta: dict) -> None:
        db_dir = self._root / db_name
        db_dir.mkdir(parents=True, exist_ok=True)
        (db_dir / _GRAPH_FILENAME).write_text(json.dumps(graph, indent=2))
        (db_dir / _META_FILENAME).write_text(json.dumps(meta, indent=2))

    def exists(self, db_name: str) -> bool:
        return (self._root / db_name / _GRAPH_FILENAME).exists()

    def list_databases(self, query: str = "") -> list[str]:
        if not self._root.exists():
            return []
        dbs = [
            d.name
            for d in self._root.iterdir()
            if d.is_dir() and (d / _GRAPH_FILENAME).exists() and query.lower() in d.name.lower()
        ]
        return sorted(dbs)

    def get_meta(self, db_name: str) -> Optional[dict]:
        path = self._root / db_name / _META_FILENAME
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)
