import pytest
import subprocess
from unittest.mock import patch, MagicMock
from cornerstone.runtime.flow import (
    _current_branch,
    _validate_name,
    _resolve_name,
    _run_cmd,
    _check_clean_working_tree,
)


def test_current_branch_failure():
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=1)
        assert _current_branch() is None
        mock_run.return_value = MagicMock(returncode=0, stdout="")
        assert _current_branch() is None


def test_validate_name_failures():
    # Empty
    with pytest.raises(SystemExit) as e:
        _validate_name("", "feature")
    assert e.value.code == 2
    # Whitespace
    with pytest.raises(SystemExit) as e:
        _validate_name("a b", "feature")
    assert e.value.code == 2
    # Invalid chars
    with pytest.raises(SystemExit) as e:
        _validate_name("a..b", "feature")
    assert e.value.code == 2
    with pytest.raises(SystemExit) as e:
        _validate_name("-a", "feature")
    assert e.value.code == 2


def test_resolve_name_failures(capsys):
    # No branch
    with (
        patch("cornerstone.runtime.flow._current_branch", return_value=None),
        pytest.raises(SystemExit) as e,
    ):
        _resolve_name("feature", None)
    assert e.value.code == 2
    # Wrong prefix
    with (
        patch("cornerstone.runtime.flow._current_branch", return_value="master"),
        pytest.raises(SystemExit) as e,
    ):
        _resolve_name("feature", None)
    assert e.value.code == 2


def test_run_cmd_failure(capsys):
    # Use 'output' and 'stderr' for CalledProcessError
    with (
        patch(
            "subprocess.run",
            side_effect=subprocess.CalledProcessError(
                1, ["cmd"], output="out", stderr="err"
            ),
        ),
        pytest.raises(SystemExit) as e,
    ):
        _run_cmd(["cmd"])
    assert e.value.code == 1
    assert "out" in capsys.readouterr().err


def test_check_clean_working_tree_dirty(capsys):
    with (
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
        pytest.raises(SystemExit) as e,
    ):
        mock_run.return_value = MagicMock(stdout="M file.py")
        _check_clean_working_tree()
    assert e.value.code == 1
    assert "Working tree has uncommitted changes" in capsys.readouterr().err
