import pytest
from unittest.mock import patch
from pathlib import Path
import subprocess
from cornerstone.runtime.eval import run_evaluation, _get_swarm_command


@patch("cornerstone.runtime.eval.subprocess.run")
@patch("cornerstone.runtime.eval._scaffold_via_cookiecutter")
@patch("cornerstone.runtime.eval.shutil.copytree")
def test_run_evaluation_dry_run(mock_copy, mock_scaffold, mock_run, tmp_path):
    mock_run.return_value.returncode = 0

    def fake_copy(src, dst):
        Path(dst).mkdir(parents=True, exist_ok=True)
        (Path(dst) / "objective.md").write_text("test")

    mock_copy.side_effect = fake_copy

    # Create fake objective.md
    repo_root = Path(__file__).resolve().parent.parent
    legacy = repo_root / "fake_legacy"
    legacy.mkdir(parents=True, exist_ok=True)
    (legacy / "objective.md").write_text("test")

    run_evaluation("fake_legacy", dry_run=True, model="claude")


@patch("cornerstone.runtime.eval.subprocess.run")
@patch("cornerstone.runtime.eval._scaffold_via_cookiecutter")
@patch("cornerstone.runtime.eval.shutil.copytree")
def test_run_evaluation_real(mock_copy, mock_scaffold, mock_run, tmp_path):
    mock_run.return_value.returncode = 0

    def fake_copy(src, dst):
        Path(dst).mkdir(parents=True, exist_ok=True)
        (Path(dst) / "objective.md").write_text("test")

    mock_copy.side_effect = fake_copy

    repo_root = Path(__file__).resolve().parent.parent
    legacy = repo_root / "fake_legacy"
    legacy.mkdir(parents=True, exist_ok=True)
    (legacy / "objective.md").write_text("test")

    with patch("cornerstone.runtime.eval._grade_swarm_output") as mock_grade:
        run_evaluation("fake_legacy", dry_run=False, model="gemini")
        mock_grade.assert_called()


def test_get_swarm_command(tmp_path):
    obj = tmp_path / "obj.md"
    obj.write_text("test obj")
    cli, cmd = _get_swarm_command("claude", obj)
    assert "claude" in cmd
    assert "test obj" in cmd

    cli, cmd = _get_swarm_command("gemini", obj)
    assert "gemini" in cmd
    assert "test obj" in cmd


@patch("cornerstone.runtime.eval.subprocess.run")
def test_grade_swarm_output(mock_run, tmp_path):
    from cornerstone.runtime.eval import _grade_swarm_output

    mock_run.return_value.returncode = 0
    mock_run.return_value.stdout = "file1.py\nfile2.py"
    with patch("cornerstone.runtime.eval.subprocess.Popen") as mock_popen:
        mock_popen.return_value.__enter__.return_value.stdout = b"diff"
        _grade_swarm_output(tmp_path, "claude", 10.0)


@patch("cornerstone.runtime.eval.subprocess.run")
def test_grade_swarm_output_error(mock_run, tmp_path):
    from cornerstone.runtime.eval import _grade_swarm_output

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    _grade_swarm_output(tmp_path, "claude", 10.0)


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_project(mock_run):
    from cornerstone.runtime.eval import _scaffold_project

    _scaffold_project("tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_project_error(mock_run):
    from cornerstone.runtime.eval import _scaffold_project

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    with pytest.raises(SystemExit):
        _scaffold_project("tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_via_cookiecutter(mock_run):
    from cornerstone.runtime.eval import _scaffold_via_cookiecutter

    _scaffold_via_cookiecutter(Path("."), "tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_via_cookiecutter_error(mock_run):
    from cornerstone.runtime.eval import _scaffold_via_cookiecutter

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    with pytest.raises(SystemExit):
        _scaffold_via_cookiecutter(Path("."), "tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_init_git_repo(mock_run):
    from cornerstone.runtime.eval import _init_git_repo

    _init_git_repo(Path("."))


@patch("cornerstone.runtime.eval.subprocess.run")
def test_init_git_repo_error(mock_run):
    from cornerstone.runtime.eval import _init_git_repo

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    with pytest.raises(SystemExit):
        _init_git_repo(Path("."))
