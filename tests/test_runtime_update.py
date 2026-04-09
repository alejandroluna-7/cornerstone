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


# ---------------------------------------------------------------------------
# _read_marker — missing/malformed
# ---------------------------------------------------------------------------


def test_run_update_missing_marker(tmp_path, capsys):
    from cornerstone.runtime.update import run_update

    rc = run_update(tmp_path)
    assert rc == 1
    assert "ERROR" in capsys.readouterr().out


def test_run_update_incomplete_marker(tmp_path, capsys):
    import json
    from cornerstone.runtime.update import run_update

    (tmp_path / ".cornerstone").write_text(json.dumps({"starter": "base"}))
    rc = run_update(tmp_path)
    assert rc == 1


# ---------------------------------------------------------------------------
# _process_file — infra file updated in dry_run mode
# ---------------------------------------------------------------------------


def test_process_file_infra_dry_run(tmp_path):
    from pathlib import Path
    from cornerstone.runtime.update import _process_file

    src = tmp_path / "src"
    tgt = tmp_path / "tgt"
    # Mirror the directory structure that _process_file expects
    (src / ".github" / "workflows").mkdir(parents=True)
    (tgt / ".github" / "workflows").mkdir(parents=True)
    (src / ".github" / "workflows" / "ci.yml").write_text("new content")
    (tgt / ".github" / "workflows" / "ci.yml").write_text("old content")
    rel = Path(".github/workflows/ci.yml")
    result = _process_file(src / rel, tgt, rel, dry_run=True)
    assert result == "updated"
    # In dry_run, file should NOT be overwritten
    assert (tgt / rel).read_text() == "old content"


def test_process_file_infra_not_dry_run(tmp_path):
    from pathlib import Path
    from cornerstone.runtime.update import _process_file

    src = tmp_path / "src"
    tgt = tmp_path / "tgt"
    (src / ".github" / "workflows").mkdir(parents=True)
    (tgt / ".github" / "workflows").mkdir(parents=True)
    (src / ".github" / "workflows" / "ci.yml").write_text("new content")
    (tgt / ".github" / "workflows" / "ci.yml").write_text("old content")
    rel = Path(".github/workflows/ci.yml")
    result = _process_file(src / rel, tgt, rel, dry_run=False)
    assert result == "updated"
    assert (tgt / rel).read_text() == "new content"


def test_process_file_non_infra_same_content_returns_none(tmp_path):
    from pathlib import Path
    from cornerstone.runtime.update import _process_file

    src = tmp_path / "src"
    tgt = tmp_path / "tgt"
    src.mkdir()
    tgt.mkdir()
    (src / "README.md").write_text("same")
    (tgt / "README.md").write_text("same")
    result = _process_file(src / "README.md", tgt, Path("README.md"), dry_run=False)
    assert result is None


# ---------------------------------------------------------------------------
# _print_results — dry_run listing
# ---------------------------------------------------------------------------


def test_print_results_dry_run_shows_files(tmp_path, capsys):
    from pathlib import Path
    from cornerstone.runtime.update import _print_results

    new_files = [Path("new_file.txt")]
    updated = [Path(".github/workflows/ci.yml")]
    _print_results(new_files, updated, dry_run=True)
    out = capsys.readouterr().out
    assert "new_file.txt" in out
    assert "ci.yml" in out


def test_print_results_up_to_date(tmp_path, capsys):
    from cornerstone.runtime.update import _print_results

    _print_results([], [], dry_run=False)
    assert "up-to-date" in capsys.readouterr().out
