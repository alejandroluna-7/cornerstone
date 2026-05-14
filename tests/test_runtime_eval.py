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

    def fake_copy(src, dst, **kwargs):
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

    def fake_copy(src, dst, **kwargs):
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
    with pytest.raises(RuntimeError):
        _scaffold_project("tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_via_cookiecutter(mock_run):
    from cornerstone.runtime.eval import _scaffold_via_cookiecutter

    _scaffold_via_cookiecutter(Path("."), "tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_via_cookiecutter_error(mock_run):
    from cornerstone.runtime.eval import _scaffold_via_cookiecutter

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    with pytest.raises(RuntimeError):
        _scaffold_via_cookiecutter(Path("."), "tmp")


@patch("cornerstone.runtime.eval.subprocess.run")
def test_init_git_repo(mock_run):
    from cornerstone.runtime.eval import _init_git_repo

    _init_git_repo(Path("."))


@patch("cornerstone.runtime.eval.subprocess.run")
def test_init_git_repo_error(mock_run):
    from cornerstone.runtime.eval import _init_git_repo

    mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
    with pytest.raises(RuntimeError):
        _init_git_repo(Path("."))


# ---------------------------------------------------------------------------
# run_evaluation — non-existent legacy path
# ---------------------------------------------------------------------------


def test_run_evaluation_path_not_found(tmp_path, capsys):
    from cornerstone.runtime.eval import run_evaluation
    import pytest

    with pytest.raises(RuntimeError):
        run_evaluation("nonexistent/path", dry_run=True, model="claude")


# ---------------------------------------------------------------------------
# run_evaluation — swarm errors (FileNotFoundError)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval._scaffold_via_cookiecutter")
@patch("cornerstone.runtime.eval._init_git_repo")
@patch("shutil.copytree")
def test_run_evaluation_swarm_file_not_found(
    mock_copy, mock_git, mock_scaffold, tmp_path, capsys
):
    from cornerstone.runtime.eval import run_evaluation
    import pytest

    legacy = tmp_path / "fake_legacy"
    legacy.mkdir()
    (legacy / "objective.md").write_text("do something")

    with (
        patch("subprocess.run", side_effect=FileNotFoundError),
        patch(
            "cornerstone.runtime.eval._get_swarm_command",
            return_value=("cli", ["nonexistent_cmd"]),
        ),
        patch("pathlib.Path.rglob", return_value=[]),
    ):
        with pytest.raises(RuntimeError):
            run_evaluation(
                str(legacy.relative_to(tmp_path.parent.parent)),
                dry_run=False,
                model="claude",
            )


@patch("cornerstone.runtime.eval._scaffold_via_cookiecutter")
@patch("cornerstone.runtime.eval._init_git_repo")
@patch("shutil.copytree")
def test_run_evaluation_swarm_nonzero_exit(
    mock_copy, mock_git, mock_scaffold, tmp_path, capsys
):
    from cornerstone.runtime.eval import run_evaluation
    from unittest.mock import MagicMock

    # fake_legacy/ exists at the repo root — use it as the relative path
    mock_result = MagicMock()
    mock_result.returncode = 1

    with (
        patch("subprocess.run", return_value=mock_result),
        patch("cornerstone.runtime.eval._grade_swarm_output"),
        patch(
            "cornerstone.runtime.eval._get_swarm_command",
            return_value=("cli cmd", ["cmd"]),
        ),
        patch("pathlib.Path.rglob", return_value=[]),
    ):
        run_evaluation("fake_legacy", dry_run=False, model="claude")
    out = capsys.readouterr().out
    assert "IGNITION" in out or "error" in out.lower() or "Swarm" in out


# ---------------------------------------------------------------------------
# _scaffold_via_cookiecutter — fallback to repo_root when starter missing (line 35)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval.subprocess.run")
def test_scaffold_via_cookiecutter_fallback_to_repo_root(mock_run, tmp_path):
    from cornerstone.runtime.eval import _scaffold_via_cookiecutter

    # tmp_path has no cornerstone/data/starters/ tree, so starter_path won't exist
    _scaffold_via_cookiecutter(
        tmp_path, str(tmp_path / "out"), starter="nonexistent-xyz"
    )

    call_args = mock_run.call_args[0][0]
    # Fallback: cookiecutter should be called with repo_root (tmp_path) as template
    assert str(tmp_path) in call_args


# ---------------------------------------------------------------------------
# _run_evaluation_all (lines 134-147)
# ---------------------------------------------------------------------------


def test_run_evaluation_all_pass_and_fail(capsys):
    from cornerstone.runtime.eval import _run_evaluation_all

    def mock_eval(legacy_app_path, dry_run, model, starter="base"):
        if starter == "api":
            raise RuntimeError("simulated failure")

    with patch("cornerstone.runtime.eval.run_evaluation", side_effect=mock_eval):
        _run_evaluation_all("fake_legacy", dry_run=True, model="claude")

    out = capsys.readouterr().out
    assert "Summary" in out
    assert "✓" in out
    assert "✗" in out


# ---------------------------------------------------------------------------
# run_evaluation — starter="all" dispatches to _run_evaluation_all (lines 159-160)
# ---------------------------------------------------------------------------


def test_run_evaluation_starter_all_dispatches():
    from cornerstone.runtime.eval import run_evaluation

    with patch("cornerstone.runtime.eval._run_evaluation_all") as mock_all:
        run_evaluation("fake_legacy", dry_run=True, model="claude", starter="all")

    mock_all.assert_called_once_with("fake_legacy", True, "claude")


# ---------------------------------------------------------------------------
# run_evaluation — FileNotFoundError from subprocess (lines 203-204)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval._scaffold_via_cookiecutter")
@patch("cornerstone.runtime.eval._init_git_repo")
@patch("cornerstone.runtime.eval.shutil.copytree")
def test_run_evaluation_file_not_found_raises_runtime_error(
    mock_copy, mock_git, mock_scaffold, tmp_path
):
    from cornerstone.runtime.eval import run_evaluation

    def fake_copytree(src, dst, **kwargs):
        from pathlib import Path

        Path(dst).mkdir(parents=True, exist_ok=True)
        (Path(dst) / "objective.md").write_text("do something")

    mock_copy.side_effect = fake_copytree

    repo_root = Path(__file__).resolve().parent.parent
    legacy = repo_root / "fake_legacy"
    legacy.mkdir(exist_ok=True)
    (legacy / "objective.md").write_text("task")

    with (
        patch(
            "cornerstone.runtime.eval._get_swarm_command",
            return_value=("cli", ["nonexistent_binary_xyz"]),
        ),
        patch(
            "cornerstone.runtime.eval.subprocess.run",
            side_effect=FileNotFoundError,
        ),
        patch("pathlib.Path.rglob", return_value=[]),
    ):
        with pytest.raises(RuntimeError, match="not found on PATH"):
            run_evaluation("fake_legacy", dry_run=False, model="claude")
