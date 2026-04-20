"""Tests for cornerstone.factory.new — list_starters_data, get_starter_schema,
get_starters_yml_path, and scaffold_project (integration).
"""

from __future__ import annotations

import pytest

from cornerstone.factory.new import (
    get_starter_schema,
    get_starters_yml_path,
    list_starters_data,
    scaffold_project,
)


# ---------------------------------------------------------------------------
# list_starters_data
# ---------------------------------------------------------------------------


def test_list_starters_returns_all_three():
    starters = list_starters_data()
    assert isinstance(starters, list)
    assert len(starters) >= 3
    names = {s["name"] for s in starters}
    assert {"base", "mcp", "api", "cli"}.issubset(names)


def test_list_starters_each_has_name_and_description():
    starters = list_starters_data()
    for item in starters:
        assert "name" in item
        assert "description" in item


# ---------------------------------------------------------------------------
# get_starters_yml_path
# ---------------------------------------------------------------------------


def test_get_starters_yml_path_exists():
    path = get_starters_yml_path()
    assert path.exists()
    assert path.is_file()


# ---------------------------------------------------------------------------
# get_starter_schema
# ---------------------------------------------------------------------------


def test_get_starter_schema_returns_dict_for_base():
    schema = get_starter_schema("base")
    assert isinstance(schema, dict)
    assert "project_name" in schema


def test_get_starter_schema_returns_dict_for_mcp():
    schema = get_starter_schema("mcp")
    assert isinstance(schema, dict)
    assert "project_name" in schema


def test_get_starter_schema_returns_dict_for_api():
    schema = get_starter_schema("api")
    assert isinstance(schema, dict)
    assert "project_name" in schema


def test_get_starter_schema_raises_for_unknown():
    with pytest.raises((ValueError, FileNotFoundError)):
        get_starter_schema("nonexistent")


# ---------------------------------------------------------------------------
# scaffold_project — integration test
# ---------------------------------------------------------------------------


def test_scaffold_project_generates_base_starter(tmp_path):
    result = scaffold_project("base", "test-proj", str(tmp_path))
    assert isinstance(result, dict)
    assert result["status"] == "ok"

    generated_dir = tmp_path / result["path"].split("/")[-1]
    assert generated_dir.exists()
    assert (generated_dir / ".cornerstone").exists()


# ---------------------------------------------------------------------------
# list_starters_data — exception path
# ---------------------------------------------------------------------------


def test_list_starters_exception_returns_empty():
    from unittest.mock import patch

    with patch(
        "cornerstone.factory.new.get_starters_yml_path",
        side_effect=RuntimeError("fail"),
    ):
        result = list_starters_data()
    assert result == []


# ---------------------------------------------------------------------------
# get_starter_schema — FileNotFoundError when no cookiecutter.json
# ---------------------------------------------------------------------------


def test_get_starter_schema_missing_json(tmp_path):
    from unittest.mock import patch

    # Patch get_starter_path to return a directory without cookiecutter.json
    tmp_path.mkdir(exist_ok=True)
    with patch("cornerstone.factory.new.get_starter_path", return_value=tmp_path):
        with pytest.raises(FileNotFoundError, match="cookiecutter.json"):
            get_starter_schema("base")


# ---------------------------------------------------------------------------
# scaffold_project — starter not found / template dir missing
# ---------------------------------------------------------------------------


def test_scaffold_project_unknown_starter():
    with pytest.raises(ValueError, match="Unknown starter"):
        scaffold_project("nonexistent-starter", "myproj")


def test_scaffold_project_template_dir_missing(tmp_path):
    from unittest.mock import patch

    # Return a path that doesn't exist
    missing = tmp_path / "nonexistent"
    with patch("cornerstone.factory.new.get_starter_path", return_value=missing):
        with pytest.raises(FileNotFoundError, match="not found"):
            scaffold_project("base", "myproj")
