"""Tests for cornerstone/runtime/flow.py — full coverage."""

from __future__ import annotations

import argparse
from unittest.mock import MagicMock, patch

import pytest

from cornerstone.runtime.flow import (
    _branch_exists,
    _bump_version,
    _check_clean_working_tree,
    _ensure_base_branch,
    _get_latest_tag,
    _handle_tag,
    _parse_version,
    _run_cmd,
    feature_finish,
    feature_publish,
    feature_start,
    flow_init,
    hotfix_finish,
    hotfix_publish,
    hotfix_start,
    main,
    release_finish,
    release_publish,
    release_start,
)


# ---------------------------------------------------------------------------
# _run_cmd
# ---------------------------------------------------------------------------


def _make_result(stdout="", returncode=0):
    r = MagicMock()
    r.stdout = stdout
    r.returncode = returncode
    return r


def test_run_cmd_success():
    with patch("subprocess.run", return_value=_make_result()) as mock_run:
        result = _run_cmd(["git", "status"])
    mock_run.assert_called_once()
    assert result is not None


def test_run_cmd_called_process_error_exits(capsys):
    import subprocess

    exc = subprocess.CalledProcessError(1, ["git"], output="out", stderr="err")
    exc.stdout = "stdout text"
    exc.stderr = "stderr text"
    with patch("subprocess.run", side_effect=exc):
        with pytest.raises(SystemExit) as exc_info:
            _run_cmd(["git", "fail"])
    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Error running" in captured.err


def test_run_cmd_no_stdout_stderr_on_error(capsys):
    import subprocess

    exc = subprocess.CalledProcessError(2, ["git"])
    exc.stdout = None
    exc.stderr = None
    with patch("subprocess.run", side_effect=exc):
        with pytest.raises(SystemExit):
            _run_cmd(["git", "fail"])


# ---------------------------------------------------------------------------
# _check_clean_working_tree
# ---------------------------------------------------------------------------


def test_check_clean_working_tree_clean():
    with patch(
        "cornerstone.runtime.flow._run_cmd", return_value=_make_result(stdout="")
    ):
        _check_clean_working_tree()  # should not raise


def test_check_clean_working_tree_dirty_exits(capsys):
    with patch(
        "cornerstone.runtime.flow._run_cmd",
        return_value=_make_result(stdout=" M file.py"),
    ):
        with pytest.raises(SystemExit) as exc_info:
            _check_clean_working_tree()
    assert exc_info.value.code == 1
    assert "uncommitted" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# _branch_exists
# ---------------------------------------------------------------------------


def test_branch_exists_true():
    with patch(
        "cornerstone.runtime.flow._run_cmd",
        return_value=_make_result(stdout="  staging\n"),
    ):
        assert _branch_exists("staging") is True


def test_branch_exists_false():
    with patch(
        "cornerstone.runtime.flow._run_cmd", return_value=_make_result(stdout="")
    ):
        assert _branch_exists("staging") is False


# ---------------------------------------------------------------------------
# _ensure_base_branch
# ---------------------------------------------------------------------------


def test_ensure_base_branch_exists():
    with patch("cornerstone.runtime.flow._branch_exists", return_value=True):
        _ensure_base_branch("staging")  # should not raise


def test_ensure_base_branch_missing_exits(capsys):
    with patch("cornerstone.runtime.flow._branch_exists", return_value=False):
        with pytest.raises(SystemExit) as exc_info:
            _ensure_base_branch("staging")
    assert exc_info.value.code == 1
    assert "staging" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# _get_latest_tag
# ---------------------------------------------------------------------------


def test_get_latest_tag_returns_first_semver():
    with patch(
        "cornerstone.runtime.flow._run_cmd",
        return_value=_make_result(stdout="v1.2.3\nv1.0.0\n"),
    ):
        assert _get_latest_tag() == "v1.2.3"


def test_get_latest_tag_no_tags():
    with patch(
        "cornerstone.runtime.flow._run_cmd", return_value=_make_result(stdout="")
    ):
        assert _get_latest_tag() is None


def test_get_latest_tag_filters_non_semver():
    with patch(
        "cornerstone.runtime.flow._run_cmd",
        return_value=_make_result(stdout="not-a-tag\nv2.0.0\n"),
    ):
        assert _get_latest_tag() == "v2.0.0"


# ---------------------------------------------------------------------------
# _parse_version
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "v,expected",
    [
        ("v1.2.3", (1, 2, 3)),
        ("1.2.3", (1, 2, 3)),
        ("0.0.1", (0, 0, 1)),
        ("v10.20.30", (10, 20, 30)),
    ],
)
def test_parse_version(v, expected):
    assert _parse_version(v) == expected


def test_parse_version_single_part():
    assert _parse_version("1") == (1, 0, 0)


def test_parse_version_two_parts():
    assert _parse_version("1.2") == (1, 2, 0)


def test_parse_version_invalid_fallback():
    assert _parse_version("vX.Y.Z") == (0, 0, 1)


# ---------------------------------------------------------------------------
# _bump_version
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "version,level,expected",
    [
        ("v1.2.3", "major", "v2.0.0"),
        ("v1.2.3", "minor", "v1.3.0"),
        ("v1.2.3", "patch", "v1.2.4"),
        (None, "major", "v1.0.0"),
        (None, "minor", "v0.1.0"),
        (None, "patch", "v0.0.1"),
        (None, "unknown", "v0.0.1"),
    ],
)
def test_bump_version(version, level, expected):
    assert _bump_version(version, level) == expected


# ---------------------------------------------------------------------------
# feature_start / finish / publish
# ---------------------------------------------------------------------------


def test_feature_start(capsys):
    with (
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        feature_start("my-feature")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "checkout", "staging"] in calls
    assert ["git", "checkout", "-b", "feature/my-feature"] in calls
    assert "my-feature" in capsys.readouterr().out


def test_feature_finish(capsys):
    with (
        patch("cornerstone.runtime.flow._check_clean_working_tree"),
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        feature_finish("my-feature")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "merge", "--no-ff", "feature/my-feature"] in calls
    assert ["git", "branch", "-d", "feature/my-feature"] in calls
    out = capsys.readouterr().out
    assert "merged" in out


def test_feature_publish(capsys):
    with patch("cornerstone.runtime.flow._run_cmd") as mock_run:
        feature_publish("my-feature")
    mock_run.assert_called_once_with(
        ["git", "push", "-u", "origin", "feature/my-feature"]
    )
    assert "published" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# release_start / finish / publish
# ---------------------------------------------------------------------------


def test_release_start(capsys):
    with (
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        release_start("1.3.0")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "checkout", "-b", "release/1.3.0"] in calls


def test_release_finish(capsys):
    with (
        patch("cornerstone.runtime.flow._check_clean_working_tree"),
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        release_finish("v1.3.0")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "checkout", "main"] in calls
    assert ["git", "tag", "-a", "v1.3.0", "-m", "Release v1.3.0"] in calls
    assert ["git", "checkout", "staging"] in calls
    assert ["git", "branch", "-d", "release/v1.3.0"] in calls


def test_release_publish(capsys):
    with patch("cornerstone.runtime.flow._run_cmd") as mock_run:
        release_publish("v1.3.0")
    mock_run.assert_called_once_with(["git", "push", "-u", "origin", "release/v1.3.0"])
    assert "published" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# hotfix_start / finish / publish
# ---------------------------------------------------------------------------


def test_hotfix_start(capsys):
    with (
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        hotfix_start("v1.2.4")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "checkout", "main"] in calls
    assert ["git", "checkout", "-b", "hotfix/v1.2.4"] in calls


def test_hotfix_finish(capsys):
    with (
        patch("cornerstone.runtime.flow._check_clean_working_tree"),
        patch("cornerstone.runtime.flow._ensure_base_branch"),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        hotfix_finish("v1.2.4")
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "tag", "-a", "v1.2.4", "-m", "Hotfix v1.2.4"] in calls
    assert ["git", "branch", "-d", "hotfix/v1.2.4"] in calls


def test_hotfix_publish(capsys):
    with patch("cornerstone.runtime.flow._run_cmd") as mock_run:
        hotfix_publish("v1.2.4")
    mock_run.assert_called_once_with(["git", "push", "-u", "origin", "hotfix/v1.2.4"])


# ---------------------------------------------------------------------------
# flow_init
# ---------------------------------------------------------------------------


def test_flow_init_creates_missing_branches(capsys):
    with (
        patch("cornerstone.runtime.flow._branch_exists", return_value=False),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        flow_init()
    calls = [c.args[0] for c in mock_run.call_args_list]
    assert ["git", "branch", "main"] in calls
    assert ["git", "branch", "staging"] in calls
    assert "initialized" in capsys.readouterr().out


def test_flow_init_skips_existing_branches(capsys):
    with (
        patch("cornerstone.runtime.flow._branch_exists", return_value=True),
        patch("cornerstone.runtime.flow._run_cmd") as mock_run,
    ):
        flow_init()
    mock_run.assert_not_called()


# ---------------------------------------------------------------------------
# _handle_tag
# ---------------------------------------------------------------------------


def test_handle_tag_latest_found(capsys):
    args = argparse.Namespace(flow_action="latest")
    with patch("cornerstone.runtime.flow._get_latest_tag", return_value="v1.0.0"):
        result = _handle_tag(args)
    assert result == 0
    assert "v1.0.0" in capsys.readouterr().out


def test_handle_tag_latest_not_found(capsys):
    args = argparse.Namespace(flow_action="latest")
    with patch("cornerstone.runtime.flow._get_latest_tag", return_value=None):
        result = _handle_tag(args)
    assert result == 1
    assert "No semantic" in capsys.readouterr().err


def test_handle_tag_bump(capsys):
    args = argparse.Namespace(flow_action="bump", level="minor")
    with patch("cornerstone.runtime.flow._get_latest_tag", return_value="v1.0.0"):
        result = _handle_tag(args)
    assert result == 0
    assert "v1.1.0" in capsys.readouterr().out


def test_handle_tag_other_action(capsys):
    args = argparse.Namespace(flow_action=None)
    with patch("cornerstone.runtime.flow._get_latest_tag", return_value="v1.0.0"):
        result = _handle_tag(args)
    assert result == 0


# ---------------------------------------------------------------------------
# main dispatcher
# ---------------------------------------------------------------------------


def _make_args(**kwargs):
    defaults = dict(flow_command=None, flow_action=None, name=None, bump=None)
    defaults.update(kwargs)
    return argparse.Namespace(**defaults)


def test_main_init():
    args = _make_args(flow_command="init")
    with patch("cornerstone.runtime.flow.flow_init") as mock_init:
        result = main(args)
    mock_init.assert_called_once()
    assert result == 0


def test_main_tag_delegates():
    args = _make_args(flow_command="tag", flow_action="latest")
    with patch("cornerstone.runtime.flow._handle_tag", return_value=0) as mock_tag:
        result = main(args)
    mock_tag.assert_called_once()
    assert result == 0


def test_main_feature_start():
    args = _make_args(flow_command="feature", flow_action="start", name="cool")
    with patch("cornerstone.runtime.flow.feature_start") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("cool")
    assert result == 0


def test_main_feature_finish():
    args = _make_args(flow_command="feature", flow_action="finish", name="cool")
    with patch("cornerstone.runtime.flow.feature_finish") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("cool")
    assert result == 0


def test_main_feature_publish():
    args = _make_args(flow_command="feature", flow_action="publish", name="cool")
    with patch("cornerstone.runtime.flow.feature_publish") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("cool")
    assert result == 0


def test_main_release_start_with_name():
    args = _make_args(flow_command="release", flow_action="start", name="v2.0.0")
    with patch("cornerstone.runtime.flow.release_start") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("v2.0.0")
    assert result == 0


def test_main_release_start_with_bump():
    args = _make_args(
        flow_command="release", flow_action="start", name=None, bump="minor"
    )
    with (
        patch("cornerstone.runtime.flow._get_latest_tag", return_value="v1.0.0"),
        patch("cornerstone.runtime.flow.release_start") as mock_fn,
    ):
        result = main(args)
    mock_fn.assert_called_once_with("v1.1.0")
    assert result == 0


def test_main_hotfix_start_with_bump():
    args = _make_args(
        flow_command="hotfix", flow_action="start", name=None, bump="patch"
    )
    with (
        patch("cornerstone.runtime.flow._get_latest_tag", return_value="v1.2.3"),
        patch("cornerstone.runtime.flow.hotfix_start") as mock_fn,
    ):
        result = main(args)
    mock_fn.assert_called_once_with("v1.2.4")
    assert result == 0


def test_main_no_name_returns_error(capsys):
    args = _make_args(flow_command="feature", flow_action="start", name=None)
    result = main(args)
    assert result == 1
    assert "name/version" in capsys.readouterr().err


def test_main_unknown_command_returns_error(capsys):
    args = _make_args(flow_command="unknown", flow_action="start", name="x")
    result = main(args)
    assert result == 1
    assert "Unknown" in capsys.readouterr().err


def test_main_release_finish():
    args = _make_args(flow_command="release", flow_action="finish", name="v1.0.0")
    with patch("cornerstone.runtime.flow.release_finish") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("v1.0.0")
    assert result == 0


def test_main_hotfix_publish():
    args = _make_args(flow_command="hotfix", flow_action="publish", name="v1.2.4")
    with patch("cornerstone.runtime.flow.hotfix_publish") as mock_fn:
        result = main(args)
    mock_fn.assert_called_once_with("v1.2.4")
    assert result == 0
