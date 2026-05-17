from unittest.mock import patch, MagicMock
from cornerstone.runtime.adopt import adopt_project, _create_adopt_branch, _run_phase5


def test_adopt_project_plan_only(tmp_path, capsys):
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"')
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="master")
        rc = adopt_project(tmp_path, plan_only=True)
        assert rc == 0


def test_adopt_project_aborted(tmp_path, caplog):
    caplog.set_level("INFO")
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"')
    with patch("subprocess.run") as mock_run, patch("builtins.input", return_value="n"):
        mock_run.return_value = MagicMock(returncode=0, stdout="master")
        rc = adopt_project(tmp_path, plan_only=False, yes=False)
        assert rc == 2
        assert "Adoption aborted" in caplog.text


def test_create_adopt_branch_exists(tmp_path):
    with patch("subprocess.run") as mock_run:
        # First fail (already exists), second succeed (checkout)
        mock_run.side_effect = [MagicMock(returncode=1), MagicMock(returncode=0)]
        assert _create_adopt_branch(tmp_path, "branch") is True


def test_create_adopt_branch_git_missing(tmp_path):
    with patch("subprocess.run", side_effect=FileNotFoundError):
        assert _create_adopt_branch(tmp_path, "branch") is False


@patch("cornerstone.runtime.init_cmd.init_project", return_value=1)
def test_run_phase5_init_fail(mock_init, tmp_path):
    assert _run_phase5(tmp_path, {}) == 1
