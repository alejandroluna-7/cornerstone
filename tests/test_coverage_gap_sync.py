from unittest.mock import patch
from cornerstone.runtime.sync import (
    _mirror_client_dir,
    _snapshot_skills,
    _is_cache_current,
)


def test_snapshot_skills_no_dir(tmp_path):
    assert _snapshot_skills(tmp_path / "not-exists") == {}


def test_mirror_client_dir_symlink(tmp_path):
    skills = tmp_path / "skills"
    skills.mkdir()
    client = tmp_path / "client"
    # Create a symlink
    client.symlink_to(skills, target_is_directory=True)
    assert client.is_symlink()

    _mirror_client_dir(skills, client, tmp_path, verbose=True)
    assert client.is_symlink()


def test_mirror_client_dir_exists_dir(tmp_path):
    skills = tmp_path / "skills"
    skills.mkdir()
    client = tmp_path / "client"
    client.mkdir()

    _mirror_client_dir(skills, client, tmp_path, verbose=True)
    assert client.is_symlink()


@patch("os.symlink")
def test_mirror_client_dir_os_error_fallback(mock_symlink, tmp_path):
    mock_symlink.side_effect = OSError("denied")
    skills = tmp_path / "skills"
    skills.mkdir()
    (skills / "SKILL.md").write_text("foo")
    client = tmp_path / "client"

    _mirror_client_dir(skills, client, tmp_path, verbose=True)
    assert client.is_dir()
    assert not client.is_symlink()
    assert (client / "SKILL.md").exists()


def test_is_cache_current_fail(tmp_path):
    # Test result.returncode != 0
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 1
        assert _is_cache_current("url", "ref", tmp_path) is False
