"""Tests for cornerstone/runtime/mcp.py — Runtime MCP tools."""

from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock

from cornerstone.runtime.mcp import (
    _require_root,
    _docstring_first_line,
    _purpose_from_py,
    _read_skill_purpose,
    _parse_adr_meta,
    _adr_matches_query,
    _parse_subagent_manifest,
    _parse_subagent_agents_md,
    _sync_on_startup,
    serve_mcp,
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


# ---------------------------------------------------------------------------
# _require_root — ContextError when outside project
# ---------------------------------------------------------------------------


def test_require_root_raises_outside_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no .cornerstone marker
    from cornerstone.context import ContextError

    with pytest.raises(ContextError):
        _require_root()


# ---------------------------------------------------------------------------
# _docstring_first_line
# ---------------------------------------------------------------------------


def test_docstring_first_line_inline_closing_quotes():
    assert _docstring_first_line('"""Return the value."""') == "Return the value."


def test_docstring_first_line_no_closing_quotes():
    assert _docstring_first_line('"""Return the value.') == "Return the value."


def test_docstring_first_line_single_quotes():
    assert _docstring_first_line("'''Return the value.'''") == "Return the value."


# ---------------------------------------------------------------------------
# _purpose_from_py
# ---------------------------------------------------------------------------


def test_purpose_from_py_oserror(tmp_path):
    missing = tmp_path / "ghost.py"
    assert _purpose_from_py(missing) == ""


def test_purpose_from_py_blank_then_non_comment(tmp_path):
    f = tmp_path / "tool.py"
    f.write_text("\nx = 1\n")
    assert _purpose_from_py(f) == ""


def test_purpose_from_py_docstring(tmp_path):
    f = tmp_path / "tool.py"
    f.write_text('"""My tool purpose."""\n')
    assert _purpose_from_py(f) == "My tool purpose."


def test_purpose_from_py_single_quote_docstring(tmp_path):
    f = tmp_path / "tool.py"
    f.write_text("'''My tool purpose.'''\n")
    assert _purpose_from_py(f) == "My tool purpose."


# ---------------------------------------------------------------------------
# _read_skill_purpose
# ---------------------------------------------------------------------------


def test_read_skill_purpose_oserror(tmp_path):
    missing = tmp_path / "SKILL.md"
    assert _read_skill_purpose(missing) == ""


def test_read_skill_purpose_only_headings(tmp_path):
    f = tmp_path / "SKILL.md"
    f.write_text("# Heading\n## Subheading\n")
    assert _read_skill_purpose(f) == ""


# ---------------------------------------------------------------------------
# _parse_adr_meta
# ---------------------------------------------------------------------------


def test_parse_adr_meta_oserror(tmp_path):
    missing = tmp_path / "ADR-0001-foo.md"
    assert _parse_adr_meta(missing) == {}


# ---------------------------------------------------------------------------
# _adr_matches_query
# ---------------------------------------------------------------------------


def test_adr_matches_query_by_filename(tmp_path):
    path = tmp_path / "ADR-0001-authentication.md"
    path.write_text("# ADR\n")
    matched, excerpt = _adr_matches_query(path, "authentication")
    assert matched is True
    assert "authentication" in excerpt


def test_adr_matches_query_oserror(tmp_path):
    missing = tmp_path / "ADR-0001-missing.md"
    matched, excerpt = _adr_matches_query(missing, "anything")
    assert matched is False
    assert excerpt == ""


# ---------------------------------------------------------------------------
# _parse_subagent_manifest
# ---------------------------------------------------------------------------


def test_parse_subagent_manifest_oserror(tmp_path):
    subdir = tmp_path / "my-agent"
    subdir.mkdir()
    missing = subdir / "manifest.yml"
    result = _parse_subagent_manifest(missing)
    assert result["name"] == "my-agent"
    assert result["role"] == ""
    assert result["trigger"] == ""


# ---------------------------------------------------------------------------
# _parse_subagent_agents_md
# ---------------------------------------------------------------------------


def test_parse_subagent_agents_md_oserror(tmp_path):
    subdir = tmp_path / "my-agent"
    subdir.mkdir()
    missing = subdir / "AGENTS.md"
    result = _parse_subagent_agents_md(missing)
    assert result["name"] == "my-agent"
    assert result["role"] == ""


def test_parse_subagent_agents_md_extracts_role_and_trigger(tmp_path):
    subdir = tmp_path / "coder-agent"
    subdir.mkdir()
    agents_md = subdir / "AGENTS.md"
    agents_md.write_text("# Coder Agent\ntrigger: when implementation is needed\n")
    result = _parse_subagent_agents_md(agents_md)
    assert result["name"] == "coder-agent"
    assert result["role"] == "Coder Agent"
    assert "implementation" in result["trigger"]


# ---------------------------------------------------------------------------
# list_adrs — non-ADR .md files skipped
# ---------------------------------------------------------------------------


def test_list_adrs_skips_non_adr_files(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "index.md").write_text("# Index\n")
    _make_adr(adr_dir, 1, "valid adr")

    result = list_adrs()
    assert len(result) == 1


# ---------------------------------------------------------------------------
# search_adrs — no dir + non-ADR files skipped
# ---------------------------------------------------------------------------


def test_search_adrs_returns_empty_when_no_adr_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    result = search_adrs("anything")
    assert result == []


def test_search_adrs_skips_non_adr_files(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "index.md").write_text("# Index about auth\n")
    _make_adr(adr_dir, 1, "authentication system")

    result = search_adrs("auth")
    assert len(result) == 1


# ---------------------------------------------------------------------------
# list_subagents — non-dir items + AGENTS.md-based subagents
# ---------------------------------------------------------------------------


def test_list_subagents_skips_files_in_subagents_dir(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    subagents_dir = root / ".agents" / "subagents"
    subagents_dir.mkdir(parents=True)
    (subagents_dir / "README.md").write_text("not a subagent\n")

    result = list_subagents()
    assert result == []


def test_list_subagents_reads_agents_md(tmp_path, monkeypatch):
    root = _setup_project(tmp_path)
    monkeypatch.chdir(root)
    subagents_dir = root / ".agents" / "subagents" / "coder"
    subagents_dir.mkdir(parents=True)
    (subagents_dir / "AGENTS.md").write_text("# Coder\ntrigger: implement features\n")

    result = list_subagents()
    assert len(result) == 1
    assert result[0]["name"] == "coder"


# ---------------------------------------------------------------------------
# _sync_on_startup + serve_mcp
# ---------------------------------------------------------------------------


def test_sync_on_startup_swallows_import_error():
    with patch.dict("sys.modules", {"cornerstone.runtime.sync": None}):
        _sync_on_startup()  # must not raise


def test_sync_on_startup_calls_sync_agents():
    mock_module = MagicMock()
    with patch.dict("sys.modules", {"cornerstone.runtime.sync": mock_module}):
        _sync_on_startup()
        mock_module.sync_agents.assert_called_once_with(verbose=False)


def test_serve_mcp_calls_sync_and_run():
    with (
        patch("cornerstone.runtime.mcp._sync_on_startup") as mock_sync,
        patch("cornerstone.runtime.mcp.mcp") as mock_mcp,
    ):
        serve_mcp()
        mock_sync.assert_called_once()
        mock_mcp.run.assert_called_once()
