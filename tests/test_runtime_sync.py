"""Tests for cornerstone/runtime/sync.py — full coverage."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch


from cornerstone.runtime.sync import (
    _apply_gate_decisions,
    _apply_sparse_checkout,
    _clone_into,
    _clone_or_update,
    _copy_layer,
    _copy_skills,
    _fetch_into,
    _gate_and_apply,
    _gate_one_skill,
    _infer_integrations,
    _is_cache_current,
    _local_head,
    _read_marker,
    _remote_head,
    _resolve_layers,
    _snapshot_skills,
    _sparse_paths,
    _trigger_speciation,
    _write_last_sync,
    sync_agents,
    sync_local,
)


# ---------------------------------------------------------------------------
# _read_marker
# ---------------------------------------------------------------------------


def test_read_marker_missing(tmp_path):
    assert _read_marker(tmp_path) == {}


def test_read_marker_valid(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"capabilities": ["core"]}')
    assert _read_marker(tmp_path) == {"capabilities": ["core"]}


def test_read_marker_invalid_json(tmp_path):
    (tmp_path / ".cornerstone").write_text("not json")
    assert _read_marker(tmp_path) == {}


# ---------------------------------------------------------------------------
# _infer_integrations
# ---------------------------------------------------------------------------


def test_infer_integrations_match(tmp_path):
    (tmp_path / "integrations" / "core+bdd").mkdir(parents=True)
    result = _infer_integrations(["core", "bdd"], tmp_path)
    assert "core+bdd" in result


def test_infer_integrations_no_match(tmp_path):
    (tmp_path / "integrations" / "core+bdd").mkdir(parents=True)
    result = _infer_integrations(["core"], tmp_path)
    assert result == []


def test_infer_integrations_no_dir(tmp_path):
    result = _infer_integrations(["core"], tmp_path)
    assert result == []


def test_infer_integrations_skips_files(tmp_path):
    intg = tmp_path / "integrations"
    intg.mkdir()
    (intg / "README.md").write_text("not a dir")
    result = _infer_integrations(["core"], tmp_path)
    assert result == []


# ---------------------------------------------------------------------------
# _sparse_paths
# ---------------------------------------------------------------------------


def test_sparse_paths_basic():
    paths = _sparse_paths(["core", "bdd"], ["core+bdd"])
    assert "common/" in paths
    assert "capabilities/core/" in paths
    assert "capabilities/bdd/" in paths
    assert "integrations/core+bdd/" in paths


# ---------------------------------------------------------------------------
# _remote_head
# ---------------------------------------------------------------------------


def test_remote_head_success():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "abc123  refs/heads/master\n"
    with patch("subprocess.run", return_value=mock_result):
        sha = _remote_head("http://example.com/repo.git", "master")
    assert sha == "abc123"


def test_remote_head_timeout():
    import subprocess

    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("git", 8)):
        assert _remote_head("http://x.com/y.git", "master") is None


def test_remote_head_os_error():
    with patch("subprocess.run", side_effect=OSError):
        assert _remote_head("http://x.com/y.git", "master") is None


def test_remote_head_nonzero():
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = ""
    with patch("subprocess.run", return_value=mock_result):
        assert _remote_head("http://x.com/y.git", "master") is None


def test_remote_head_empty_stdout():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = ""
    with patch("subprocess.run", return_value=mock_result):
        assert _remote_head("http://x.com/y.git", "master") is None


# ---------------------------------------------------------------------------
# _local_head
# ---------------------------------------------------------------------------


def test_local_head_success(tmp_path):
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "def456\n"
    with patch("subprocess.run", return_value=mock_result):
        assert _local_head(tmp_path) == "def456"


def test_local_head_fail(tmp_path):
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = ""
    with patch("subprocess.run", return_value=mock_result):
        assert _local_head(tmp_path) is None


# ---------------------------------------------------------------------------
# _is_cache_current
# ---------------------------------------------------------------------------


def test_is_cache_current_no_git_dir(tmp_path):
    assert _is_cache_current("http://x.com/y.git", "master", tmp_path) is False


def test_is_cache_current_network_unavailable(tmp_path):
    (tmp_path / ".git").mkdir()
    with (
        patch("cornerstone.runtime.sync._remote_head", return_value=None),
        patch("cornerstone.runtime.sync._local_head", return_value="abc"),
    ):
        assert _is_cache_current("http://x.com/y.git", "master", tmp_path) is True


def test_is_cache_current_same_sha(tmp_path):
    (tmp_path / ".git").mkdir()
    with (
        patch("cornerstone.runtime.sync._remote_head", return_value="abc"),
        patch("cornerstone.runtime.sync._local_head", return_value="abc"),
    ):
        assert _is_cache_current("http://x.com/y.git", "master", tmp_path) is True


def test_is_cache_current_different_sha(tmp_path):
    (tmp_path / ".git").mkdir()
    with (
        patch("cornerstone.runtime.sync._remote_head", return_value="new"),
        patch("cornerstone.runtime.sync._local_head", return_value="old"),
    ):
        assert _is_cache_current("http://x.com/y.git", "master", tmp_path) is False


# ---------------------------------------------------------------------------
# _fetch_into
# ---------------------------------------------------------------------------


def test_fetch_into_success(tmp_path):
    ok_result = MagicMock()
    ok_result.returncode = 0
    with patch("subprocess.run", return_value=ok_result):
        assert _fetch_into("http://x.com/y.git", "master", tmp_path) is True


def test_fetch_into_failure(tmp_path):
    fail_result = MagicMock()
    fail_result.returncode = 1
    with patch("subprocess.run", return_value=fail_result):
        assert _fetch_into("http://x.com/y.git", "master", tmp_path) is False


# ---------------------------------------------------------------------------
# _clone_into
# ---------------------------------------------------------------------------


def test_clone_into_success(tmp_path):
    ok_result = MagicMock()
    ok_result.returncode = 0
    with patch("subprocess.run", return_value=ok_result):
        assert _clone_into("http://x.com/y.git", "master", tmp_path / "cache") is True


def test_clone_into_retry_without_branch(tmp_path):
    fail_result = MagicMock()
    fail_result.returncode = 1
    ok_result = MagicMock()
    ok_result.returncode = 0
    with patch("subprocess.run", side_effect=[fail_result, ok_result]):
        assert _clone_into("http://x.com/y.git", "master", tmp_path / "cache") is True


def test_clone_into_both_fail(tmp_path):
    fail_result = MagicMock()
    fail_result.returncode = 1
    with patch("subprocess.run", return_value=fail_result):
        assert _clone_into("http://x.com/y.git", "master", tmp_path / "cache") is False


# ---------------------------------------------------------------------------
# _clone_or_update
# ---------------------------------------------------------------------------


def test_clone_or_update_fast_path(tmp_path):
    with patch("cornerstone.runtime.sync._is_cache_current", return_value=True):
        assert _clone_or_update("http://x.com/y.git", "master", tmp_path) is True


def test_clone_or_update_fetch_existing(tmp_path):
    (tmp_path / ".git").mkdir()
    with (
        patch("cornerstone.runtime.sync._is_cache_current", return_value=False),
        patch("cornerstone.runtime.sync._fetch_into", return_value=True),
    ):
        assert _clone_or_update("http://x.com/y.git", "master", tmp_path) is True


def test_clone_or_update_clone_fresh(tmp_path):
    cache = tmp_path / "cache"
    with (
        patch("cornerstone.runtime.sync._is_cache_current", return_value=False),
        patch("cornerstone.runtime.sync._clone_into", return_value=True),
    ):
        assert _clone_or_update("http://x.com/y.git", "master", cache) is True


# ---------------------------------------------------------------------------
# _apply_sparse_checkout
# ---------------------------------------------------------------------------


def test_apply_sparse_checkout_success(tmp_path):
    ok = MagicMock()
    ok.returncode = 0
    with patch("subprocess.run", return_value=ok):
        assert (
            _apply_sparse_checkout(tmp_path, ["common/", "capabilities/core/"]) is True
        )


def test_apply_sparse_checkout_failure(tmp_path):
    fail = MagicMock()
    fail.returncode = 1
    with patch("subprocess.run", return_value=fail):
        assert _apply_sparse_checkout(tmp_path, ["common/"]) is False


# ---------------------------------------------------------------------------
# _copy_skills
# ---------------------------------------------------------------------------


def _make_skill(parent: Path, name: str) -> None:
    skill_dir = parent / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(f"# {name}")


def test_copy_skills_basic(tmp_path):
    cache = tmp_path / "cache"
    (cache / "common").mkdir(parents=True)
    _make_skill(cache / "common", "my-skill")
    # Also add an AGENTS fragment
    (cache / "common" / "AGENTS.core.md").write_text("core agent")

    skills_dir = tmp_path / ".agents" / "skills"
    count = _copy_skills(cache, skills_dir)
    assert count == 1
    assert (skills_dir / "my-skill" / "SKILL.md").exists()
    assert (tmp_path / ".agents" / "AGENTS.core.md").exists()


def test_copy_skills_overwrites_existing(tmp_path):
    cache = tmp_path / "cache"
    (cache / "common").mkdir(parents=True)
    _make_skill(cache / "common", "old-skill")
    skills_dir = tmp_path / ".agents" / "skills"
    skills_dir.mkdir(parents=True)
    (skills_dir / "old-skill").mkdir()
    (skills_dir / "old-skill" / "SKILL.md").write_text("old content")

    count = _copy_skills(cache, skills_dir)
    assert count == 1
    assert (skills_dir / "old-skill" / "SKILL.md").read_text() == "# old-skill"


# ---------------------------------------------------------------------------
# _snapshot_skills
# ---------------------------------------------------------------------------


def test_snapshot_skills_empty(tmp_path):
    assert _snapshot_skills(tmp_path / "nonexistent") == {}


def test_snapshot_skills_finds_files(tmp_path):
    skills_dir = tmp_path / ".agents" / "skills"
    _make_skill(skills_dir, "test-skill")
    snap = _snapshot_skills(skills_dir)
    assert len(snap) == 1
    assert "test-skill/SKILL.md" in snap


# ---------------------------------------------------------------------------
# _write_last_sync
# ---------------------------------------------------------------------------


def test_write_last_sync(tmp_path):
    _write_last_sync(tmp_path)
    assert (tmp_path / ".agents" / ".last_sync").exists()


# ---------------------------------------------------------------------------
# _resolve_layers
# ---------------------------------------------------------------------------


def test_resolve_layers_includes_existing(tmp_path):
    (tmp_path / "common").mkdir()
    (tmp_path / "capabilities" / "core").mkdir(parents=True)
    layers = _resolve_layers(tmp_path, ["core", "nonexistent"], [])
    assert tmp_path / "common" in layers
    assert tmp_path / "capabilities" / "core" in layers


def test_resolve_layers_includes_integrations(tmp_path):
    (tmp_path / "integrations" / "core+bdd").mkdir(parents=True)
    layers = _resolve_layers(tmp_path, [], ["core+bdd"])
    assert tmp_path / "integrations" / "core+bdd" in layers


# ---------------------------------------------------------------------------
# _copy_layer
# ---------------------------------------------------------------------------


def test_copy_layer_empty(tmp_path):
    assert _copy_layer(tmp_path / "nonexistent", tmp_path / "skills") == 0


def test_copy_layer_copies_skills(tmp_path):
    layer = tmp_path / "layer"
    _make_skill(layer, "skill-a")
    skills_dir = tmp_path / "skills"
    count = _copy_layer(layer, skills_dir)
    assert count == 1
    assert (skills_dir / "skill-a" / "SKILL.md").exists()


# ---------------------------------------------------------------------------
# sync_agents — success and failure paths
# ---------------------------------------------------------------------------


def test_sync_agents_clone_failure(tmp_path, capsys):
    with patch("cornerstone.runtime.sync._clone_or_update", return_value=False):
        rc = sync_agents(project_root=tmp_path, repo_url="http://x.com/y.git")
    assert rc == 1
    assert "ERROR" in capsys.readouterr().out


def test_sync_agents_success(tmp_path):
    with (
        patch("cornerstone.runtime.sync._clone_or_update", return_value=True),
        patch("cornerstone.runtime.sync._infer_integrations", return_value=[]),
        patch("cornerstone.runtime.sync._apply_sparse_checkout", return_value=True),
        patch("cornerstone.runtime.sync._snapshot_skills", return_value={}),
        patch("cornerstone.runtime.sync._copy_skills", return_value=2),
        patch("cornerstone.runtime.sync._apply_gate_decisions"),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_agents(project_root=tmp_path)
    assert rc == 0


def test_sync_agents_with_integrations_verbose(tmp_path, capsys):
    with (
        patch("cornerstone.runtime.sync._clone_or_update", return_value=True),
        patch(
            "cornerstone.runtime.sync._infer_integrations", return_value=["core+bdd"]
        ),
        patch("cornerstone.runtime.sync._apply_sparse_checkout", return_value=True),
        patch("cornerstone.runtime.sync._snapshot_skills", return_value={}),
        patch("cornerstone.runtime.sync._copy_skills", return_value=1),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_agents(project_root=tmp_path, verbose=True)
    assert rc == 0
    assert "integrations" in capsys.readouterr().out


def test_sync_agents_runs_gate_when_snapshot_exists(tmp_path):
    old_snap = {"core/SKILL.md": "old content"}
    with (
        patch("cornerstone.runtime.sync._clone_or_update", return_value=True),
        patch("cornerstone.runtime.sync._infer_integrations", return_value=[]),
        patch("cornerstone.runtime.sync._apply_sparse_checkout", return_value=True),
        patch("cornerstone.runtime.sync._snapshot_skills", return_value=old_snap),
        patch("cornerstone.runtime.sync._copy_skills", return_value=1),
        patch("cornerstone.runtime.sync._apply_gate_decisions") as mock_gate,
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        sync_agents(project_root=tmp_path)
    mock_gate.assert_called_once()


def test_sync_agents_reads_cornerstone_marker(tmp_path):
    (tmp_path / ".cornerstone").write_text(
        json.dumps(
            {
                "capabilities": ["core"],
                "agents_repo": "http://x.com/y.git",
                "agents_ref": "main",
            }
        )
    )
    with (
        patch("cornerstone.runtime.sync._clone_or_update", return_value=True),
        patch("cornerstone.runtime.sync._infer_integrations", return_value=[]),
        patch("cornerstone.runtime.sync._apply_sparse_checkout"),
        patch("cornerstone.runtime.sync._snapshot_skills", return_value={}),
        patch("cornerstone.runtime.sync._copy_skills", return_value=0),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_agents(project_root=tmp_path)
    assert rc == 0


# ---------------------------------------------------------------------------
# sync_local
# ---------------------------------------------------------------------------


def test_sync_local_success(tmp_path):
    agents_repo = tmp_path / "agents_repo"
    (agents_repo / "capabilities" / "core").mkdir(parents=True)
    _make_skill(agents_repo / "capabilities" / "core", "my-skill")

    project = tmp_path / "project"
    project.mkdir()

    with (
        patch("cornerstone.runtime.sync._apply_gate_decisions"),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_local(agents_repo, ["core"], project_root=project)
    assert rc == 0
    assert (project / ".agents" / "skills" / "my-skill" / "SKILL.md").exists()


def test_sync_local_runs_gate_on_existing_skills(tmp_path):
    agents_repo = tmp_path / "agents_repo"
    agents_repo.mkdir()

    project = tmp_path / "project"
    skills_dir = project / ".agents" / "skills"
    _make_skill(skills_dir, "old-skill")

    with (
        patch("cornerstone.runtime.sync._apply_gate_decisions") as mock_gate,
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        sync_local(agents_repo, ["core"], project_root=project)
    mock_gate.assert_called_once()


def test_sync_local_verbose_output(tmp_path, capsys):
    agents_repo = tmp_path / "agents_repo"
    agents_repo.mkdir()
    (agents_repo / "integrations" / "a+b").mkdir(parents=True)

    project = tmp_path / "project"
    project.mkdir()

    with (
        patch("cornerstone.runtime.sync._infer_integrations", return_value=["a+b"]),
        patch("cornerstone.runtime.sync._apply_gate_decisions"),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        sync_local(agents_repo, ["a", "b"], project_root=project, verbose=True)
    out = capsys.readouterr().out
    assert "integrations" in out


# ---------------------------------------------------------------------------
# _gate_and_apply
# ---------------------------------------------------------------------------


def test_gate_and_apply_skip_when_unchanged(tmp_path):
    skills_dir = tmp_path / "skills"
    _make_skill(skills_dir, "my-skill")
    old_snap = {"my-skill/SKILL.md": "# my-skill"}
    # content is same → gate should not be invoked
    with patch("cornerstone.runtime.sync._gate_one_skill") as mock_gate:
        _gate_and_apply(
            "my-skill/SKILL.md", "# my-skill", skills_dir, old_snap, verbose=False
        )
    mock_gate.assert_not_called()


def test_gate_and_apply_reject_restores(tmp_path):
    from cornerstone.runtime.eval_gate import REJECT

    skills_dir = tmp_path / "skills"
    _make_skill(skills_dir, "my-skill")
    skill_file = skills_dir / "my-skill" / "SKILL.md"
    skill_file.write_text("# new content")
    old_snap = {"my-skill/SKILL.md": "# old content"}

    with patch("cornerstone.runtime.sync._gate_one_skill", return_value=REJECT):
        _gate_and_apply(
            "my-skill/SKILL.md", "# old content", skills_dir, old_snap, verbose=False
        )
    assert skill_file.read_text() == "# old content"


def test_gate_and_apply_speciate_triggers(tmp_path):
    from cornerstone.runtime.eval_gate import SPECIATE

    skills_dir = tmp_path / "skills"
    _make_skill(skills_dir, "my-skill")
    (skills_dir / "my-skill" / "SKILL.md").write_text("# new")
    old_snap = {"my-skill/SKILL.md": "# old"}

    with (
        patch("cornerstone.runtime.sync._gate_one_skill", return_value=SPECIATE),
        patch("cornerstone.runtime.sync._trigger_speciation") as mock_spec,
    ):
        _gate_and_apply(
            "my-skill/SKILL.md", "# old", skills_dir, old_snap, verbose=False
        )
    mock_spec.assert_called_once()


def test_gate_and_apply_missing_skill_file(tmp_path):
    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()
    old_snap = {"missing/SKILL.md": "# old"}
    # skill_file doesn't exist → early return
    _gate_and_apply("missing/SKILL.md", "# old", skills_dir, old_snap, verbose=False)


# ---------------------------------------------------------------------------
# _gate_one_skill — various paths
# ---------------------------------------------------------------------------


def test_gate_one_skill_skip_when_same_content(tmp_path):
    skills_dir = tmp_path / "skills"
    old_snap = {"skill/SKILL.md": "# same"}
    result = _gate_one_skill(
        "skill/SKILL.md", "# same", old_snap, skills_dir, verbose=False
    )
    assert result == "skip"


def test_gate_one_skill_skip_when_not_in_snapshot(tmp_path):
    skills_dir = tmp_path / "skills"
    result = _gate_one_skill(
        "new-skill/SKILL.md", "# new", {}, skills_dir, verbose=False
    )
    assert result == "skip"


def test_gate_one_skill_accept(tmp_path):
    from cornerstone.runtime.eval_gate import ACCEPT

    skills_dir = tmp_path / "skills"
    old_snap = {"skill/SKILL.md": "# old"}
    with patch("cornerstone.runtime.eval_gate.run_eval_gate", return_value=ACCEPT):
        result = _gate_one_skill(
            "skill/SKILL.md", "# new", old_snap, skills_dir, verbose=False
        )
    assert result == ACCEPT


def test_gate_one_skill_exception_accepts(tmp_path):
    from cornerstone.runtime.eval_gate import ACCEPT

    skills_dir = tmp_path / "skills"
    old_snap = {"skill/SKILL.md": "# old"}
    with patch(
        "cornerstone.runtime.eval_gate.run_eval_gate", side_effect=RuntimeError("fail")
    ):
        result = _gate_one_skill(
            "skill/SKILL.md", "# new", old_snap, skills_dir, verbose=True
        )
    assert result == ACCEPT


# ---------------------------------------------------------------------------
# _trigger_speciation
# ---------------------------------------------------------------------------


def test_trigger_speciation_runs_subprocess(tmp_path, capsys):
    with patch("subprocess.run") as mock_run:
        _trigger_speciation(tmp_path / "skill", "skill/SKILL.md", verbose=True)
    mock_run.assert_called_once()
    assert "speciating" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# _apply_gate_decisions
# ---------------------------------------------------------------------------


def test_apply_gate_decisions_calls_gate_for_each(tmp_path):
    skills_dir = tmp_path / "skills"
    old_snapshot = {"a/SKILL.md": "# a", "b/SKILL.md": "# b"}
    with patch("cornerstone.runtime.sync._gate_and_apply") as mock_gate:
        _apply_gate_decisions(skills_dir, old_snapshot, verbose=False)
    assert mock_gate.call_count == 2


# ---------------------------------------------------------------------------
# _copy_skills — existing skill gets overwritten, AGENTS fragment copied
# ---------------------------------------------------------------------------


def test_copy_skills_copies_agents_fragment(tmp_path):
    cache = tmp_path / "cache"
    (cache / "common").mkdir(parents=True)
    # Add AGENTS fragment
    (cache / "common" / "AGENTS.mymod.md").write_text("# my mod")
    skills_dir = tmp_path / ".agents" / "skills"
    count = _copy_skills(cache, skills_dir)
    assert count == 0
    assert (tmp_path / ".agents" / "AGENTS.mymod.md").exists()


# ---------------------------------------------------------------------------
# _copy_layer — overwrites existing skill
# ---------------------------------------------------------------------------


def test_copy_layer_overwrites_existing(tmp_path):
    layer = tmp_path / "layer"
    _make_skill(layer, "skill-b")
    skills_dir = tmp_path / "skills"
    (skills_dir / "skill-b").mkdir(parents=True)
    (skills_dir / "skill-b" / "SKILL.md").write_text("old")
    _copy_layer(layer, skills_dir)
    assert (skills_dir / "skill-b" / "SKILL.md").read_text() == "# skill-b"


def test_inject_kdb_mcp_success(tmp_path):
    from cornerstone.runtime.sync import _inject_kdb_mcp
    import json

    mcp_file = tmp_path / ".mcp.json"
    mcp_file.write_text(json.dumps({"mcpServers": {}}))

    _inject_kdb_mcp(tmp_path)

    data = json.loads(mcp_file.read_text())
    assert "cornerstone-kdb" in data["mcpServers"]
    assert data["mcpServers"]["cornerstone-kdb"]["command"] == "cornerstone-kdb"


def test_inject_kdb_mcp_idempotency(tmp_path):
    from cornerstone.runtime.sync import _inject_kdb_mcp
    import json

    mcp_file = tmp_path / ".mcp.json"
    mcp_file.write_text(
        json.dumps(
            {"mcpServers": {"cornerstone-kdb": {"command": "custom", "args": ["args"]}}}
        )
    )

    _inject_kdb_mcp(tmp_path)

    data = json.loads(mcp_file.read_text())
    assert data["mcpServers"]["cornerstone-kdb"]["command"] == "custom"


def test_inject_kdb_mcp_malformed(tmp_path, capsys):
    from cornerstone.runtime.sync import _inject_kdb_mcp
    import json

    mcp_file = tmp_path / ".mcp.json"

    # Test top-level not dict
    mcp_file.write_text(json.dumps([]))
    _inject_kdb_mcp(tmp_path, verbose=True)
    out, _ = capsys.readouterr()
    assert "top-level JSON must be an object" in out

    # Test mcpServers not dict
    mcp_file.write_text(json.dumps({"mcpServers": []}))
    _inject_kdb_mcp(tmp_path, verbose=True)
    out, _ = capsys.readouterr()
    assert "'mcpServers' must be an object" in out
