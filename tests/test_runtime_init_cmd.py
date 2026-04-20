"""Tests for cornerstone.runtime.init_cmd (Phase 5 — cornerstone init command)."""

import json


from cornerstone.runtime.init_cmd import init_project


# ---------------------------------------------------------------------------
# init_project — fresh project
# ---------------------------------------------------------------------------


def test_init_project_creates_cornerstone_marker(tmp_path):
    result = init_project(tmp_path)
    assert result == 0
    assert (tmp_path / ".cornerstone").exists()


def test_init_project_marker_is_valid_json(tmp_path):
    init_project(tmp_path)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert "starter" in data
    assert "cornerstone_version" in data
    assert "generated_at" in data


def test_init_project_fresh_marker_has_unknown_starter(tmp_path):
    init_project(tmp_path)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["starter"] == "unknown"


def test_init_project_generated_at_ends_with_z(tmp_path):
    init_project(tmp_path)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["generated_at"].endswith("Z")


def test_init_project_creates_default_agents_md(tmp_path):
    result = init_project(tmp_path)
    assert result == 0
    agents_md = tmp_path / "AGENTS.md"
    assert agents_md.exists()
    content = agents_md.read_text(encoding="utf-8")
    assert "# AGENTS.md — Cornerstone Project" in content
    assert "## 1. Project Mandate" in content


def test_init_project_preserves_existing_agents_md(tmp_path):
    agents_md = tmp_path / "AGENTS.md"
    agents_md.write_text("existing content", encoding="utf-8")
    result = init_project(tmp_path)
    assert result == 0
    assert agents_md.read_text(encoding="utf-8") == "existing content"


# ---------------------------------------------------------------------------
# init_project — existing marker preserves starter
# ---------------------------------------------------------------------------


def test_init_project_preserves_existing_starter(tmp_path):
    existing = {"starter": "mcp", "cornerstone_version": "0.1.0", "generated_at": "old"}
    (tmp_path / ".cornerstone").write_text(json.dumps(existing))
    init_project(tmp_path)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["starter"] == "mcp"


def test_init_project_updates_version(tmp_path):
    from cornerstone import __version__

    existing = {
        "starter": "base",
        "cornerstone_version": "0.0.1",
        "generated_at": "old",
    }
    (tmp_path / ".cornerstone").write_text(json.dumps(existing))
    init_project(tmp_path)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["cornerstone_version"] == __version__


# ---------------------------------------------------------------------------
# init_project — malformed existing marker is handled gracefully
# ---------------------------------------------------------------------------


def test_init_project_handles_corrupt_existing_marker(tmp_path):
    (tmp_path / ".cornerstone").write_text("not valid json {{{")
    result = init_project(tmp_path)
    assert result == 0
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["starter"] == "unknown"


# ---------------------------------------------------------------------------
# init_project — OSError on write
# ---------------------------------------------------------------------------


def test_init_project_write_failure(tmp_path, capsys):
    from unittest.mock import patch
    from cornerstone.runtime.init_cmd import init_project

    with patch("pathlib.Path.write_text", side_effect=OSError("no write")):
        rc = init_project(tmp_path)
    assert rc == 1
    assert "failed" in capsys.readouterr().out
