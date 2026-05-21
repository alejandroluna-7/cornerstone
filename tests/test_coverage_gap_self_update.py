import subprocess
from unittest.mock import patch, MagicMock
from cornerstone.runtime.self_update import (
    run_upgrade,
    _fetch_remote_version,
    _print_changelog,
    _parse_version,
)


def test_fetch_remote_version_success():
    mock_stdout = 'version = "1.2.3"\nother = "value"'
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(stdout=mock_stdout)
        version = _fetch_remote_version("master")
        assert version == "1.2.3"


def test_fetch_remote_version_no_version():
    mock_stdout = 'other = "value"'
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(stdout=mock_stdout)
        version = _fetch_remote_version("master")
        assert version is None


def test_print_changelog_success(capsys):
    mock_stdout = "## [1.2.4]\n- New feature\n## [1.2.3]\n- Old feature"
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout=mock_stdout)
        _print_changelog("master", (1, 2, 3))
        out = capsys.readouterr().out
        assert "## [1.2.4]" in out
        assert "- New feature" in out
        assert "## [1.2.3]" not in out


def test_print_changelog_fetch_error(capsys):
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=1)
        _print_changelog("master", (1, 2, 3))
        out = capsys.readouterr().out
        assert "Could not fetch CHANGELOG.md" in out


def test_print_changelog_parse_exception(capsys):
    mock_stdout = "## [1.2.4]\n- New feature"
    with (
        patch("subprocess.run") as mock_run,
        patch(
            "cornerstone.runtime.self_update._parse_version",
            side_effect=ValueError("parse error"),
        ),
    ):
        mock_run.return_value = MagicMock(returncode=0, stdout=mock_stdout)
        _print_changelog("master", (1, 2, 3))
        out = capsys.readouterr().out
        # Should not print because showing remains False
        assert "## [1.2.4]" not in out


def test_apply_update_aborted(capsys):
    from cornerstone.runtime.self_update import _apply_update

    with patch("builtins.input", return_value="n"):
        rc = _apply_update("master", "1.2.3")
        assert rc == 0
        out = capsys.readouterr().out
        assert "Update aborted" in out


def test_process_upgrade_check_up_to_date(capsys):
    from cornerstone.runtime.self_update import _process_upgrade_check

    with patch("cornerstone.runtime.self_update.__version__", "1.2.3"):
        rc = _process_upgrade_check("master", False, "1.2.3")
        assert rc == 0
        out = capsys.readouterr().out
        assert "You are already up to date" in out


def test_process_upgrade_check_new_version_check_only(capsys):
    from cornerstone.runtime.self_update import _process_upgrade_check

    with patch("cornerstone.runtime.self_update.__version__", "1.2.3"):
        rc = _process_upgrade_check("master", True, "1.2.4")
        assert rc == 0
        out = capsys.readouterr().out
        assert "A new CLI version (1.2.4) is available" in out


def test_run_upgrade_called_process_error(capsys):
    with patch(
        "cornerstone.runtime.self_update._fetch_remote_version",
        side_effect=subprocess.CalledProcessError(1, "cmd", stderr="error message"),
    ):
        rc = run_upgrade()
        assert rc == 1
        out = capsys.readouterr().out
        assert "Failed to check for updates" in out
        assert "error message" in out


def test_run_upgrade_keyboard_interrupt(capsys):
    with patch(
        "cornerstone.runtime.self_update._fetch_remote_version",
        side_effect=KeyboardInterrupt,
    ):
        rc = run_upgrade()
        assert rc == 1
        out = capsys.readouterr().out
        assert "Update aborted" in out


def test_run_upgrade_no_remote_version(capsys):
    with patch(
        "cornerstone.runtime.self_update._fetch_remote_version", return_value=None
    ):
        rc = run_upgrade()
        assert rc == 1
        out = capsys.readouterr().out
        assert "Could not parse remote version" in out


def test_parse_version_complex():
    assert _parse_version("v1.2.3-beta") == (1, 2, 3)
    assert _parse_version("...1.2...") == (1, 2)
