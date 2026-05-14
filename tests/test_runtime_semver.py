"""Tests for cornerstone.runtime.semver (ADR-0050)."""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from cornerstone.runtime.semver import (
    _get_base_version,
    _get_head_version,
    main,
    run_gate,
)


# ---------------------------------------------------------------------------
# _get_base_version
# ---------------------------------------------------------------------------


def test_get_base_version_found():
    toml_with_version = 'name = "cornerstone"\nversion = "1.2.3"\n'
    with patch(
        "cornerstone.runtime.semver.subprocess.check_output",
        return_value=toml_with_version,
    ):
        assert _get_base_version("abc123") == "1.2.3"


def test_get_base_version_not_in_toml(capsys):
    with patch(
        "cornerstone.runtime.semver.subprocess.check_output",
        return_value="[project]\nname = 'foo'\n",
    ):
        assert _get_base_version("abc123") is None
    assert "Could not find version" in capsys.readouterr().out


def test_get_base_version_called_process_error(capsys):
    with patch(
        "cornerstone.runtime.semver.subprocess.check_output",
        side_effect=subprocess.CalledProcessError(1, "git"),
    ):
        assert _get_base_version("abc123") is None
    assert "not found in base branch" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# _get_head_version
# ---------------------------------------------------------------------------


def test_get_head_version_found(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text('version = "2.3.4"\n')
    monkeypatch.chdir(tmp_path)
    assert _get_head_version() == "2.3.4"


def test_get_head_version_not_in_toml(tmp_path, monkeypatch, capsys):
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'foo'\n")
    monkeypatch.chdir(tmp_path)
    assert _get_head_version() is None
    assert "Could not find version" in capsys.readouterr().out


def test_get_head_version_missing_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert _get_head_version() is None
    assert "not found in current directory" in capsys.readouterr().out


def test_get_head_version_read_error(tmp_path, monkeypatch, capsys):
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"\n')
    monkeypatch.chdir(tmp_path)
    with patch.object(Path, "read_text", side_effect=OSError("permission denied")):
        result = _get_head_version()
    assert result is None
    assert "Could not find version" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# run_gate — env var shortcuts
# ---------------------------------------------------------------------------


def test_no_env_vars_skips(monkeypatch, capsys):
    monkeypatch.delenv("BASE_SHA", raising=False)
    monkeypatch.delenv("HEAD_SHA", raising=False)
    assert run_gate() == 0
    assert "not set" in capsys.readouterr().out


def test_only_base_sha_skips(monkeypatch):
    monkeypatch.setenv("BASE_SHA", "abc123")
    monkeypatch.delenv("HEAD_SHA", raising=False)
    assert run_gate() == 0


def test_only_head_sha_skips(monkeypatch):
    monkeypatch.delenv("BASE_SHA", raising=False)
    monkeypatch.setenv("HEAD_SHA", "def456")
    assert run_gate() == 0


# ---------------------------------------------------------------------------
# run_gate — skip token
# ---------------------------------------------------------------------------


def test_skip_token_bypasses(monkeypatch, capsys):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with patch(
        "cornerstone.runtime.semver.subprocess.check_output",
        return_value="feat: something\n[skip-semver]\n",
    ):
        assert run_gate() == 0
    assert "Bypassing" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# run_gate — git log failure (continues without bypass)
# ---------------------------------------------------------------------------


def test_git_log_failure_warns_and_continues(monkeypatch, capsys):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            side_effect=subprocess.CalledProcessError(128, "git"),
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value="1.0.0"),
        patch("cornerstone.runtime.semver._get_head_version", return_value="2.0.0"),
    ):
        rc = run_gate()
    assert rc == 0
    assert "WARN" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# run_gate — version comparison
# ---------------------------------------------------------------------------


def test_same_version_fails(monkeypatch, capsys):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            return_value="no-skip-token",
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value="1.0.0"),
        patch("cornerstone.runtime.semver._get_head_version", return_value="1.0.0"),
    ):
        assert run_gate() == 1
    assert "FAIL" in capsys.readouterr().out


def test_bumped_version_passes(monkeypatch, capsys):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            return_value="no-skip-token",
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value="1.0.0"),
        patch("cornerstone.runtime.semver._get_head_version", return_value="1.1.0"),
    ):
        assert run_gate() == 0
    assert "PASS" in capsys.readouterr().out


def test_base_version_none_skips(monkeypatch):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            return_value="no-skip-token",
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value=None),
    ):
        assert run_gate() == 0


def test_head_version_none_skips(monkeypatch):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            return_value="no-skip-token",
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value="1.0.0"),
        patch("cornerstone.runtime.semver._get_head_version", return_value=None),
    ):
        assert run_gate() == 0


# ---------------------------------------------------------------------------
# main() — sys.exit wrapper
# ---------------------------------------------------------------------------


def test_main_exits_0_no_env(monkeypatch):
    monkeypatch.delenv("BASE_SHA", raising=False)
    monkeypatch.delenv("HEAD_SHA", raising=False)
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 0


def test_main_exits_1_same_version(monkeypatch):
    monkeypatch.setenv("BASE_SHA", "base123")
    monkeypatch.setenv("HEAD_SHA", "head456")
    with (
        patch(
            "cornerstone.runtime.semver.subprocess.check_output",
            return_value="no-token",
        ),
        patch("cornerstone.runtime.semver._get_base_version", return_value="1.0.0"),
        patch("cornerstone.runtime.semver._get_head_version", return_value="1.0.0"),
    ):
        with pytest.raises(SystemExit) as exc:
            main([])
    assert exc.value.code == 1
