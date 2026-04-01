"""Tests for cornerstone/runtime/mcp.py — 9 Runtime MCP tools."""

from __future__ import annotations

import pytest
from unittest.mock import patch

from cornerstone.runtime.mcp import (
    get_project_context,
    get_conventions,
    list_adrs,
    get_adr,
    search_adrs,
    list_skills,
    get_skill,
    list_subagents,
    list_tools,
    agent_booster,
    store_memory,
    retrieve_memory,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _setup_project(tmp_path):
    """Write .cornerstone marker so find_project_root() resolves correctly."""
    (tmp_path / ".cornerstone").write_text('{"starter": "base"}')
    return tmp_path


def _make_adr(directory, number, title, status="Accepted", date="2026-01-01"):
    """Create a minimal ADR markdown file; return its Path."""
    path = directory / f"ADR-{number:04d}-{title.lower().replace(' ', '-')}.md"
    path.write_text(
        f"# ADR-{number:04d}: {title}\n\n"
        f"**Date:** {date}\n"
        f"**Status:** {status}\n\n"
        "Content here.\n"
    )
    return path


# ---------------------------------------------------------------------------
# get_project_context
# ---------------------------------------------------------------------------


def test_get_project_context_returns_agents_md_content(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    expected = "# AGENTS\n\nThis is the project agent manifest.\n"
    (root / "AGENTS.md").write_text(expected)

    result = get_project_context()

    assert result == expected


def test_get_project_context_returns_error_when_missing(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    # Do NOT create AGENTS.md

    result = get_project_context()

    assert isinstance(result, dict)
    assert "error" in result


# ---------------------------------------------------------------------------
# get_conventions
# ---------------------------------------------------------------------------


def test_get_conventions_is_not_empty(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)

    result = get_conventions()

    assert isinstance(result, dict)
    assert "adr_first" in result


# ---------------------------------------------------------------------------
# list_adrs
# ---------------------------------------------------------------------------


def test_list_adrs_returns_sorted_list(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    _make_adr(adr_dir, 2, "Bar Feature")
    _make_adr(adr_dir, 1, "Foo Feature")

    result = list_adrs()

    assert len(result) == 2
    assert result[0]["number"] == "0001"
    assert result[1]["number"] == "0002"


def test_list_adrs_returns_empty_when_no_adr_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    # docs/adr/ is NOT created

    result = list_adrs()

    assert result == []


def test_list_adrs_parses_title_status_date(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    _make_adr(adr_dir, 1, "My Decision", status="Draft", date="2025-06-15")

    result = list_adrs()

    assert len(result) == 1
    entry = result[0]
    assert entry["title"] == "ADR-0001: My Decision"
    assert entry["status"] == "Draft"
    assert entry["date"] == "2025-06-15"


# ---------------------------------------------------------------------------
# get_adr
# ---------------------------------------------------------------------------


def test_get_adr_returns_content(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    adr_path = _make_adr(adr_dir, 1, "Test Decision")

    result = get_adr(1)

    assert result == adr_path.read_text(encoding="utf-8")


def test_get_adr_raises_for_missing_number(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)

    with pytest.raises(FileNotFoundError):
        get_adr(9999)


# ---------------------------------------------------------------------------
# search_adrs
# ---------------------------------------------------------------------------


def test_search_adrs_finds_by_content(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    path = adr_dir / "ADR-0001-search-test.md"
    path.write_text(
        "# ADR-0001: Search Test\n\n"
        "**Date:** 2026-01-01\n"
        "**Status:** Accepted\n\n"
        "We decided to use hexagonal_architecture_unique_keyword here.\n"
    )

    result = search_adrs("hexagonal_architecture_unique_keyword")

    assert len(result) == 1
    assert result[0]["number"] == "0001"


def test_search_adrs_returns_empty_for_no_match(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    _make_adr(adr_dir, 1, "Something Unrelated")

    result = search_adrs("zzz_this_term_does_not_exist_zzz")

    assert result == []


# ---------------------------------------------------------------------------
# list_skills
# ---------------------------------------------------------------------------


def test_list_skills_returns_list(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    skill_dir = root / ".agents" / "skills" / "architect"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "# Architect Skill\n\nDesigns hexagonal systems.\n"
    )

    result = list_skills()

    assert len(result) == 1
    assert result[0]["name"] == "architect"


def test_list_skills_includes_routing_metadata(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    skill_dir = root / ".agents" / "skills" / "architect"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("# Architect\n\nDesigns systems.\n")

    result = list_skills()

    assert result[0]["success_rate"] == 0.95
    assert result[0]["routing_score"] == 95.0


def test_list_skills_lower_score_for_reimplementation(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    skill_dir = root / ".agents" / "skills" / "re-implementation"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "# Re-implementation\n\nRefactors legacy code.\n"
    )

    result = list_skills()

    assert result[0]["success_rate"] == 0.82


def test_list_skills_returns_empty_when_no_skills_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    # .agents/skills/ is NOT created

    result = list_skills()

    assert result == []


# ---------------------------------------------------------------------------
# get_skill
# ---------------------------------------------------------------------------


def test_get_skill_returns_content(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    skill_dir = root / ".agents" / "skills" / "architect"
    skill_dir.mkdir(parents=True)
    content = "# Architect Skill\n\nDesigns systems with ports and adapters.\n"
    (skill_dir / "SKILL.md").write_text(content)

    result = get_skill("architect")

    assert result == content


def test_get_skill_returns_error_when_missing(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)

    result = get_skill("nonexistent_skill")

    assert isinstance(result, dict)
    assert "error" in result


# ---------------------------------------------------------------------------
# list_subagents
# ---------------------------------------------------------------------------


def test_list_subagents_returns_empty_when_no_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    # .agents/subagents/ is NOT created

    result = list_subagents()

    assert result == []


def test_list_subagents_reads_manifest_yml(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    subagent_dir = root / ".agents" / "subagents" / "arch"
    subagent_dir.mkdir(parents=True)
    (subagent_dir / "manifest.yml").write_text(
        "name: arch\n"
        "role: Architectural reviewer\n"
        "trigger: when new ADR is proposed\n"
    )

    result = list_subagents()

    assert len(result) == 1
    entry = result[0]
    assert entry["name"] == "arch"
    assert entry["role"] == "Architectural reviewer"
    assert entry["trigger"] == "when new ADR is proposed"


# ---------------------------------------------------------------------------
# list_tools
# ---------------------------------------------------------------------------


def test_list_tools_returns_py_files(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    tools_dir = root / "tools"
    tools_dir.mkdir()
    (tools_dir / "myscript.py").write_text("# My purpose\n\nprint('hello')\n")

    result = list_tools()

    assert len(result) == 1
    assert result[0]["name"] == "myscript"
    assert result[0]["purpose"] == "My purpose"


def test_list_tools_returns_empty_when_no_tools_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    # tools/ is NOT created

    result = list_tools()

    assert result == []


def test_list_tools_with_scaffold_arg(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    scaffold_dir = root / "tools" / "base"
    scaffold_dir.mkdir(parents=True)
    (scaffold_dir / "helper.py").write_text("# Helps with base scaffold tasks\n")

    result = list_tools(scaffold="base")

    assert len(result) == 1
    assert result[0]["name"] == "helper"
    assert result[0]["purpose"] == "Helps with base scaffold tasks"


# ---------------------------------------------------------------------------
# agent_booster
# ---------------------------------------------------------------------------


def test_agent_booster_delegates_to_run_booster_task(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    (root / "test.py").write_text("x=1\n")

    with patch(
        "cornerstone.runtime.mcp.run_booster_task", return_value="formatted"
    ) as mock:
        result = agent_booster("format this file", "test.py")
        mock.assert_called_once()
        assert result == "formatted"


def test_agent_booster_rejects_path_traversal(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)

    result = agent_booster("format", "../../etc/passwd")
    assert "Error" in result


# ---------------------------------------------------------------------------
# store_memory & retrieve_memory
# ---------------------------------------------------------------------------


def test_store_memory_delegates_to_remember(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)

    with patch("cornerstone.runtime.mcp.remember") as mock:
        result = store_memory("important context")
        mock.assert_called_once_with("important context", None)
        assert "success" in result


def test_retrieve_memory_delegates_to_retrieve(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)

    with patch(
        "cornerstone.runtime.mcp.retrieve", return_value=["found context"]
    ) as mock:
        result = retrieve_memory("query term")
        mock.assert_called_once_with("query term", 5)
        assert result == ["found context"]
