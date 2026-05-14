from unittest.mock import patch, MagicMock
from cornerstone.runtime.doctor import (
    _check_node_version,
    _check_env,
    _check_skills_sync,
)


@patch("shutil.which", return_value="/usr/bin/node")
@patch("subprocess.run")
def test_check_node_version_old(mock_run, mock_which):
    mock_run.return_value = MagicMock(returncode=0, stdout="v18.0.0")
    assert _check_node_version() is False


def test_check_env_fix(tmp_path):
    # Missing key
    with patch("os.environ", {}), patch("builtins.input", return_value="val"):
        # Returns True if fixed
        assert _check_env(tmp_path, fix=True) is True
        env_path = tmp_path / ".env"
        assert env_path.exists()
        # Only check keys that we know are in REQUIRED_ENV_KEYS
        text = env_path.read_text()
        assert "AGENTIC_TELEMETRY_URL=val" in text
        assert "SQUIT_API_KEY=val" in text


def test_check_skills_sync_fix(tmp_path):
    (tmp_path / ".agents").mkdir()
    with patch("cornerstone.runtime.sync.sync_agents", return_value=0):
        assert _check_skills_sync(tmp_path, fix=True) is True


...
