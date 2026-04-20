"""
{{cookiecutter.project_name}} — Store outbound adapter.
Implements StorePort; swap for a database adapter when needed.
"""
import json
from pathlib import Path
from typing import Optional


class JsonFileStore:
    def __init__(self, store_path: str) -> None:
        self._root = Path(store_path)

    def load(self, key: str) -> dict:
        path = self._root / key / "data.json"
        if not path.exists():
            raise FileNotFoundError(f"No data found for {key!r}. Expected: {path}")
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def save(self, key: str, data: dict) -> None:
        entry_dir = self._root / key
        entry_dir.mkdir(parents=True, exist_ok=True)
        (entry_dir / "data.json").write_text(json.dumps(data, indent=2))

    def exists(self, key: str) -> bool:
        return (self._root / key / "data.json").exists()

    def list_keys(self, query: str = "") -> list[str]:
        if not self._root.exists():
            return []
        keys = []
        for d in self._root.iterdir():
            if d.is_dir() and (d / "data.json").exists():
                if query.lower() in d.name.lower():
                    keys.append(d.name)
        return sorted(keys)

    def get_meta(self, key: str) -> Optional[dict]:
        path = self._root / key / "meta.json"
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)
