"""Tests for cornerstone.runtime.doctor."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from cornerstone.runtime.doctor import _check_adoption_stage, run_doctor


@pytest.fixture
def mock_project(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\nname='test'", encoding="utf-8")
    return tmp_path


def test_doctor_finds_missing_marker(mock_project):
    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=True),
        patch("cornerstone.runtime.doctor._check_rtk", return_value=True),
    ):
        # .cornerstone doesn't exist
        rc = run_doctor(mock_project)
        assert rc == 1


def test_doctor_fix_marker(mock_project):
    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=True),
        patch("cornerstone.runtime.doctor._check_env", return_value=True),
        patch("cornerstone.runtime.doctor._check_dependencies", return_value=True),
        patch("cornerstone.runtime.doctor._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.doctor._check_hooks", return_value=True),
        patch("cornerstone.runtime.doctor._check_rtk", return_value=True),
        patch("cornerstone.runtime.init_cmd.init_project") as mock_init,
    ):
        run_doctor(mock_project, fix=True)
        assert mock_init.called


def test_doctor_prompts_for_api_key(mock_project):
    env_file = mock_project / ".env"
    env_file.write_text("SOME_VAR=1", encoding="utf-8")

    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=True),
        patch("cornerstone.runtime.doctor._check_marker", return_value=True),
        patch("cornerstone.runtime.doctor._check_dependencies", return_value=True),
        patch("cornerstone.runtime.doctor._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.doctor._check_hooks", return_value=True),
        patch("cornerstone.runtime.doctor._check_rtk", return_value=True),
        patch("builtins.input", return_value="secret_key"),
    ):
        # REQUIRED_ENV_KEYS includes AGENTIC_TELEMETRY_URL
        run_doctor(mock_project, fix=True)

        content = env_file.read_text(encoding="utf-8")
        assert "AGENTIC_TELEMETRY_URL=secret_key" in content


def test_check_adoption_stage_warn_mode(tmp_path):
    """A probationary project returns False and surfaces warn-mode gates."""
    marker = tmp_path / ".cornerstone"
    marker.write_text(json.dumps({"adoption_stage": "phase-4"}), encoding="utf-8")
    result = _check_adoption_stage(tmp_path)
    assert result is False


def test_check_adoption_stage_graduated(tmp_path):
    """A fully graduated project returns True with no WARN gates."""
    marker = tmp_path / ".cornerstone"
    marker.write_text(json.dumps({"adoption_stage": "graduated"}), encoding="utf-8")
    result = _check_adoption_stage(tmp_path)
    assert result is True


def test_check_adoption_stage_not_adopted(tmp_path):
    """A project with no adoption_stage field returns True quietly."""
    marker = tmp_path / ".cornerstone"
    marker.write_text(json.dumps({"project": "test"}), encoding="utf-8")
    result = _check_adoption_stage(tmp_path)
    assert result is True


def test_check_rtk_warns_when_not_configured(tmp_path):
    from cornerstone.runtime.doctor import _check_rtk

    # RTK absence is advisory — never blocks (Rust may not be installed)
    assert _check_rtk(tmp_path, fix=False) is True


def test_check_rtk_warns_when_enabled_but_missing(tmp_path):
    import json
    from cornerstone.runtime.doctor import _check_rtk

    (tmp_path / ".cornerstone").write_text(
        json.dumps({"rtk": {"enabled": True, "install_dest": str(tmp_path / "rtk")}})
    )
    with patch("shutil.which", return_value=None):
        # Binary missing after explicit enable is also advisory
        assert _check_rtk(tmp_path, fix=False) is True
