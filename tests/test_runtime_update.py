"""Tests for cornerstone.runtime.update."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from cornerstone.runtime.update import run_update


@pytest.fixture
def existing_project(tmp_path):
    project = tmp_path / "my-service"
    project.mkdir()
    marker = {
        "starter": "base",
        "cookiecutter_vars": {
            "project_name": "My Service",
            "project_slug": "my-service",
            "package_name": "my_package",
            "python_version": "3.11",
        },
    }
    (project / ".cornerstone").write_text(json.dumps(marker), encoding="utf-8")
    (project / "README.md").write_text("Old README", encoding="utf-8")
    return project


def test_update_adds_new_file(existing_project):
    # Mock template generation
    def mock_cookiecutter(*args, **kwargs):
        # run_update creates a TempDir and expects cookiecutter to write there.
        # kwargs['output_dir'] is that temp dir.
        out_dir = Path(kwargs["output_dir"])
        (out_dir / "NEW_FILE.txt").write_text("New Content", encoding="utf-8")
        # run_update expects cookiecutter to return the path to the project folder
        # but in our simple mock we just return the out_dir itself.
        return str(out_dir)

    with (
        patch("cookiecutter.main.cookiecutter", side_effect=mock_cookiecutter),
        patch(
            "cornerstone.runtime.update.get_starter_path",
            return_value=Path("/tmp/cornerstone-starter-mock/base"),
        ),
    ):
        rc = run_update(existing_project)
        assert rc == 0
        target_path = existing_project / "NEW_FILE.txt"
        assert target_path.exists()
        assert target_path.read_text() == "New Content"


def test_update_preserves_user_code(existing_project):
    def mock_cookiecutter(*args, **kwargs):
        out_dir = Path(kwargs["output_dir"])
        (out_dir / "README.md").write_text("Template README", encoding="utf-8")
        return str(out_dir)

    with (
        patch("cookiecutter.main.cookiecutter", side_effect=mock_cookiecutter),
        patch(
            "cornerstone.runtime.update.get_starter_path",
            return_value=Path("/tmp/cornerstone-starter-mock/base"),
        ),
    ):
        rc = run_update(existing_project)
        assert rc == 0
        # README should NOT be overwritten because it's not in INFRA_PATHS
        assert (existing_project / "README.md").read_text() == "Old README"
