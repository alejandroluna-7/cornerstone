"""Tests for cornerstone.runtime.doctor."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from cornerstone.runtime.doctor import run_doctor


@pytest.fixture
def mock_project(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\nname='test'", encoding="utf-8")
    return tmp_path


def test_doctor_finds_missing_marker(mock_project):
    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=True),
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
        patch("builtins.input", return_value="secret_key"),
    ):
        # REQUIRED_ENV_KEYS includes SQUIT_API_KEY
        run_doctor(mock_project, fix=True)

        content = env_file.read_text(encoding="utf-8")
        assert "SQUIT_API_KEY=secret_key" in content
