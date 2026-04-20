import os
import json
import runpy
import pytest
from unittest.mock import patch, MagicMock

from {{cookiecutter.package_name}}.adapters.outbound.store import JsonFileStore
from {{cookiecutter.package_name}}.domain.service import DomainService
from {{cookiecutter.package_name}}.ports.interfaces import StorePort

def test_json_file_store(tmp_path):
    store_nonexistent = JsonFileStore(str(tmp_path / "nonexistent"))
    assert store_nonexistent.list_keys() == []

    store = JsonFileStore(str(tmp_path))
    assert store.list_keys() == []

    store.save("test_key", {"val": 1})
    assert store.exists("test_key")

    # Create a dummy file and an empty directory to cover list_keys branches
    (tmp_path / "dummy_file.txt").write_text("dummy")
    (tmp_path / "empty_dir").mkdir()

    data = store.load("test_key")
    assert data == {"val": 1}

    assert store.list_keys() == ["test_key"]
    assert store.list_keys("nomatch") == []
    assert store.list_keys("test") == ["test_key"]

    assert store.get_meta("test_key") is None

    meta_path = tmp_path / "test_key" / "meta.json"
    meta_path.write_text(json.dumps({"m": 2}))
    assert store.get_meta("test_key") == {"m": 2}

    with pytest.raises(FileNotFoundError):
        store.load("missing")

def test_domain_service():
    store = MagicMock()
    service = DomainService(store=store)
    with pytest.raises(NotImplementedError):
        service.example_method()

def test_interfaces():
    class DummyStore:
        def load(self, key: str) -> dict: return {}
        def save(self, key: str, data: dict) -> None: pass
        def exists(self, key: str) -> bool: return True
        def list_keys(self, query: str = "") -> list[str]: return []
        def get_meta(self, key: str) -> dict | None: return None
    assert isinstance(DummyStore(), StorePort)

def test_server():
    import {{cookiecutter.package_name}}.server

def test_cli():
    from {{cookiecutter.package_name}}.cli import main

    with patch("sys.argv", ["cli"]):
        assert main() == 1

    with patch("sys.argv", ["cli", "status"]):
        assert main() == 0

    with patch("sys.argv", ["cli", "--help"]):
        with pytest.raises(SystemExit):
            main()

    with patch("sys.argv", ["cli", "mcp"]):
        with patch("{{cookiecutter.package_name}}.cli.create_mcp_app") as mock_create:
            mock_app = MagicMock()
            mock_create.return_value = mock_app
            assert main() == 0
            mock_app.run.assert_called_once()
