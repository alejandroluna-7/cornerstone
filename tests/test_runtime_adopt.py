"""Tests for cornerstone.runtime.adopt (ADR-0055)."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from cornerstone.runtime.adopt import (
    ADOPTION_STAGES,
    adopt_project,
    gates_in_warn_mode,
    get_adoption_stage,
    is_in_warn_mode,
    set_adoption_stage,
)


# ---------------------------------------------------------------------------
# set_adoption_stage / get_adoption_stage
# ---------------------------------------------------------------------------


def test_set_adoption_stage_writes_marker(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "base"}')
    set_adoption_stage(tmp_path, "phase-4")
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["adoption_stage"] == "phase-4"


def test_set_adoption_stage_creates_marker_if_missing(tmp_path):
    set_adoption_stage(tmp_path, "pre-adoption")
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["adoption_stage"] == "pre-adoption"


def test_set_adoption_stage_preserves_other_fields(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "cli", "other": 42}')
    set_adoption_stage(tmp_path, "phase-5")
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["starter"] == "cli"
    assert data["other"] == 42
    assert data["adoption_stage"] == "phase-5"


def test_set_adoption_stage_rejects_unknown(tmp_path):
    with pytest.raises(ValueError, match="Unknown adoption stage"):
        set_adoption_stage(tmp_path, "not-a-stage")


def test_get_adoption_stage_none_when_missing(tmp_path):
    assert get_adoption_stage(tmp_path) is None


def test_get_adoption_stage_none_when_no_marker(tmp_path):
    assert get_adoption_stage(tmp_path) is None


def test_get_adoption_stage_returns_stage(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "phase-5"}')
    assert get_adoption_stage(tmp_path) == "phase-5"


def test_get_adoption_stage_handles_corrupt_marker(tmp_path):
    (tmp_path / ".cornerstone").write_text("not json {{{")
    assert get_adoption_stage(tmp_path) is None


# ---------------------------------------------------------------------------
# gates_in_warn_mode / is_in_warn_mode
# ---------------------------------------------------------------------------


def test_gates_in_warn_mode_pre_adoption(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "pre-adoption"}')
    gates = gates_in_warn_mode(tmp_path)
    assert "adr-gate" in gates
    assert "coverage-gate" in gates


def test_gates_in_warn_mode_phase4(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "phase-4"}')
    gates = gates_in_warn_mode(tmp_path)
    assert "adr-gate" in gates
    assert "commit-gate" not in gates


def test_gates_in_warn_mode_phase5(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "phase-5"}')
    gates = gates_in_warn_mode(tmp_path)
    assert "coverage-gate" in gates
    assert "adr-gate" not in gates


def test_gates_in_warn_mode_empty_when_graduated(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "graduated"}')
    assert gates_in_warn_mode(tmp_path) == []


def test_gates_in_warn_mode_empty_when_no_marker(tmp_path):
    assert gates_in_warn_mode(tmp_path) == []


def test_is_in_warn_mode_true(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "phase-4"}')
    assert is_in_warn_mode(tmp_path) is True


def test_is_in_warn_mode_false_graduated(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "graduated"}')
    assert is_in_warn_mode(tmp_path) is False


# ---------------------------------------------------------------------------
# adopt_project — error cases
# ---------------------------------------------------------------------------


def test_adopt_project_nonexistent_path(tmp_path, capsys):
    rc = adopt_project(tmp_path / "no-such-dir")
    assert rc == 1
    assert "does not exist" in capsys.readouterr().err


def test_adopt_project_file_not_dir(tmp_path, capsys):
    f = tmp_path / "file.txt"
    f.write_text("x")
    rc = adopt_project(f)
    assert rc == 1
    assert "not a directory" in capsys.readouterr().err


def test_adopt_project_graduated_is_noop(tmp_path, capsys):
    (tmp_path / ".cornerstone").write_text('{"adoption_stage": "graduated"}')
    rc = adopt_project(tmp_path)
    assert rc == 0


# ---------------------------------------------------------------------------
# adopt_project — plan-only mode (no interaction, no git)
# ---------------------------------------------------------------------------


def test_adopt_project_plan_only_returns_zero(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    rc = adopt_project(tmp_path, plan_only=True)
    assert rc == 0


def test_adopt_project_plan_only_does_not_write_marker(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    adopt_project(tmp_path, plan_only=True)
    assert not (tmp_path / ".cornerstone").exists()


# ---------------------------------------------------------------------------
# adopt_project — --yes mode (non-interactive Phase 3 + Phase 5)
# ---------------------------------------------------------------------------


def test_adopt_project_yes_writes_cornerstone(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        rc = adopt_project(tmp_path, yes=True)
    assert rc == 0
    assert (tmp_path / ".cornerstone").exists()


def test_adopt_project_yes_sets_phase5_stage(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        adopt_project(tmp_path, yes=True)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["adoption_stage"] == "phase-5"


def test_adopt_project_yes_sets_recommended_starter(tmp_path):
    (tmp_path / "main.py").write_text("import typer\n" * 5)
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        adopt_project(tmp_path, yes=True)
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["starter"] in ("cli", "base", "api", "mcp", "pipeline", "agents")


# ---------------------------------------------------------------------------
# adopt_project — user aborts at Phase 3
# ---------------------------------------------------------------------------


def test_adopt_project_user_aborts(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    with patch("builtins.input", return_value="n"):
        rc = adopt_project(tmp_path)
    assert rc == 2


def test_adopt_project_user_aborts_does_not_write_phase5_marker(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n" * 5)
    with patch("builtins.input", return_value="n"):
        adopt_project(tmp_path)
    if (tmp_path / ".cornerstone").exists():
        data = json.loads((tmp_path / ".cornerstone").read_text())
        assert data.get("adoption_stage") != "phase-5"


# ---------------------------------------------------------------------------
# adopt_project — integration with brownfield fixture (plan-only)
# ---------------------------------------------------------------------------


def test_adopt_project_brownfield_fixture_plan_only():
    fixture = Path(__file__).parent / "fixtures" / "brownfield_app"
    rc = adopt_project(fixture, plan_only=True)
    assert rc == 0


# ---------------------------------------------------------------------------
# ADOPTION_STAGES constant
# ---------------------------------------------------------------------------


def test_adoption_stages_ordered():
    assert ADOPTION_STAGES[0] == "pre-adoption"
    assert ADOPTION_STAGES[-1] == "graduated"


# ---------------------------------------------------------------------------
# Archaeology Caching
# ---------------------------------------------------------------------------


def test_get_tree_hash_is_stable(tmp_path):
    from cornerstone.runtime.adopt import _get_tree_hash
    f = tmp_path / "test.py"
    f.write_text("print('hello')")
    
    h1 = _get_tree_hash(tmp_path)
    h2 = _get_tree_hash(tmp_path)
    assert h1 == h2


def test_get_tree_hash_changes_on_file_content(tmp_path):
    from cornerstone.runtime.adopt import _get_tree_hash
    f = tmp_path / "test.py"
    f.write_text("v1")
    h1 = _get_tree_hash(tmp_path)
    
    f.write_text("v2")
    h2 = _get_tree_hash(tmp_path)
    assert h1 != h2


def test_adopt_project_uses_cache(tmp_path, capsys):
    from cornerstone.runtime.adopt import adopt_project, _get_tree_hash
    (tmp_path / "main.py").write_text("x = 1")
    
    # First run: use yes=True so Phase 5 runs and marker is updated
    with patch("cornerstone.runtime.init_cmd.init_project", return_value=0), \
         patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        adopt_project(tmp_path, yes=True)
    
    # Clear capsys
    capsys.readouterr()
    
    # Second run (should use cache)
    with patch("builtins.input", return_value="n"):
        adopt_project(tmp_path)
    
    out = capsys.readouterr().out
    assert "Tree hash matches cache" in out
