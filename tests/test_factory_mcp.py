"""Tests for cornerstone.factory.mcp — MCP tool functions called directly
(no server startup required).
"""

from __future__ import annotations

import pytest

from cornerstone.factory.mcp import (
    get_starter_schema_tool,
    list_starters,
    scaffold_project_tool,
)


# ---------------------------------------------------------------------------
# list_starters tool
# ---------------------------------------------------------------------------


def test_list_starters_tool_returns_list():
    result = list_starters()
    assert isinstance(result, list)
    assert len(result) >= 3


# ---------------------------------------------------------------------------
# get_starter_schema_tool
# ---------------------------------------------------------------------------


def test_get_starter_schema_tool_returns_dict():
    schema = get_starter_schema_tool("base")
    assert isinstance(schema, dict)
    assert "project_name" in schema


def test_get_starter_schema_tool_unknown_starter():
    with pytest.raises((ValueError, FileNotFoundError)):
        get_starter_schema_tool("bogus")


# ---------------------------------------------------------------------------
# scaffold_project_tool — integration test
# ---------------------------------------------------------------------------


def test_scaffold_project_tool_generates_project(tmp_path):
    result = scaffold_project_tool("base", "my-proj", str(tmp_path))
    assert isinstance(result, dict)
    assert result["status"] == "ok"


# ---------------------------------------------------------------------------
# serve_mcp — covered via mock
# ---------------------------------------------------------------------------


def test_serve_mcp_calls_mcp_run():
    from unittest.mock import patch
    from cornerstone.factory.mcp import serve_mcp

    with patch("cornerstone.factory.mcp.mcp.run") as mock_run:
        serve_mcp()
    mock_run.assert_called_once()
