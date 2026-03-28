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
    assert names == {"base", "mcp", "api", "cli"}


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
