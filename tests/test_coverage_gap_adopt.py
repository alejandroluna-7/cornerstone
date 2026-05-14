from unittest.mock import patch, MagicMock
from cornerstone.runtime.adopt import adopt_project


def test_adopt_project_plan_only(tmp_path, capsys):
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"')
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="master")
        rc = adopt_project(tmp_path, plan_only=True)
        assert rc == 0


def test_adopt_project_aborted(tmp_path, caplog):
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"')
    with patch("subprocess.run") as mock_run, patch("builtins.input", return_value="n"):
        mock_run.return_value = MagicMock(returncode=0, stdout="master")
        rc = adopt_project(tmp_path, plan_only=False, yes=False)
        assert rc == 2
        assert "Adoption aborted" in caplog.text
