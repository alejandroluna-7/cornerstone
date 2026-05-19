"""Tests for cornerstone.runtime.init_cmd (Phase 5 — cornerstone init command)."""

import json
import subprocess
from unittest.mock import patch, MagicMock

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
    with patch("pathlib.Path.write_text", side_effect=OSError("no write")):
        rc = init_project(tmp_path)
    assert rc == 1
    assert "failed" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# _ensure_adrs_branch (ADR-0092)
# ---------------------------------------------------------------------------


def _git_init(path):
    subprocess.run(["git", "init", str(path)], capture_output=True, check=True)
    subprocess.run(
        ["git", "-C", str(path), "config", "user.email", "t@t.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(path), "config", "user.name", "T"],
        check=True,
        capture_output=True,
    )


def test_ensure_adrs_branch_creates_branch(tmp_path):
    from cornerstone.domain.init_cmd import _ensure_adrs_branch

    _git_init(tmp_path)
    _ensure_adrs_branch(tmp_path)

    res = subprocess.run(
        ["git", "-C", str(tmp_path), "show-ref", "--verify", "refs/heads/adrs"],
        capture_output=True,
    )
    assert res.returncode == 0


def test_ensure_adrs_branch_is_idempotent(tmp_path):
    from cornerstone.domain.init_cmd import _ensure_adrs_branch

    _git_init(tmp_path)
    _ensure_adrs_branch(tmp_path)
    _ensure_adrs_branch(tmp_path)  # second call must not fail or add a commit

    res = subprocess.run(
        ["git", "-C", str(tmp_path), "rev-list", "--count", "adrs"],
        capture_output=True,
        text=True,
    )
    assert res.stdout.strip() == "1"


def test_ensure_adrs_branch_no_git_repo(tmp_path):
    from cornerstone.domain.init_cmd import _ensure_adrs_branch

    # tmp_path is not a git repo — must not raise
    _ensure_adrs_branch(tmp_path)


def test_ensure_adrs_branch_git_error_fails_open(tmp_path, capsys):
    from cornerstone.domain.init_cmd import _ensure_adrs_branch

    _git_init(tmp_path)

    with patch("cornerstone.domain.init_cmd._run_git") as mock_git:
        # rev-parse succeeds (we're in a repo)
        ok = MagicMock(returncode=0, stdout="", stderr="")
        fail = MagicMock(returncode=1, stdout="", stderr="mktree failed")

        def side_effect(args, cwd):
            if args[0] == "rev-parse":
                return ok
            if args[0] == "show-ref" and "adrs" in args:
                return MagicMock(returncode=1)  # branch doesn't exist
            if args[0] == "show-ref" and "remotes" in " ".join(args):
                return MagicMock(returncode=1)  # no remote either
            return fail

        mock_git.side_effect = side_effect
        _ensure_adrs_branch(tmp_path)  # must not raise

    out = capsys.readouterr().out
    assert "warning" in out


def test_ensure_adrs_branch_fetches_from_remote(tmp_path, capsys):
    from cornerstone.domain.init_cmd import _ensure_adrs_branch

    _git_init(tmp_path)

    with patch("cornerstone.domain.init_cmd._run_git") as mock_git:
        ok = MagicMock(returncode=0, stdout="", stderr="")

        def side_effect(args, cwd):
            if args[0] == "rev-parse":
                return ok
            if args[0] == "show-ref" and "refs/heads/adrs" in args:
                return MagicMock(returncode=1)  # no local branch
            if args[0] == "show-ref" and "refs/remotes/origin/adrs" in args:
                return ok  # remote exists
            if args[0] == "fetch":
                return ok
            return ok

        mock_git.side_effect = side_effect
        _ensure_adrs_branch(tmp_path)

    # fetch was called — no RuntimeError, no warning about skip
    out = capsys.readouterr().out
    assert "warning: adrs branch setup skipped" not in out
