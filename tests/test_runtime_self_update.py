"""Tests for cornerstone.runtime.self_update."""

from unittest.mock import patch

from cornerstone.runtime.self_update import run_upgrade, _apply_update


def test_apply_update_yes_flag():
    with patch("subprocess.run") as mock_run:
        rc = _apply_update("staging", "1.0.0", yes=True)
        assert rc == 0
        mock_run.assert_called_once()
        assert "pip" in mock_run.call_args[0][0]


def test_apply_update_prompt_yes():
    with patch("subprocess.run") as mock_run, patch("builtins.input", return_value="y"):
        rc = _apply_update("staging", "1.0.0", yes=False)
        assert rc == 0
        mock_run.assert_called_once()


def test_apply_update_prompt_no():
    with patch("subprocess.run") as mock_run, patch("builtins.input", return_value="n"):
        rc = _apply_update("staging", "1.0.0", yes=False)
        assert rc == 0
        mock_run.assert_not_called()


def test_apply_update_eof_error(capsys):
    with patch("builtins.input", side_effect=EOFError):
        rc = _apply_update("staging", "1.0.0", yes=False)
        assert rc == 1
        out = capsys.readouterr().out
        assert "Non-interactive environment detected" in out


@patch("cornerstone.runtime.self_update._fetch_remote_version")
@patch("cornerstone.runtime.self_update._print_changelog")
@patch("cornerstone.runtime.self_update._apply_update")
def test_run_upgrade_passes_yes(mock_apply, mock_changelog, mock_fetch):
    mock_fetch.return_value = "99.9.9"  # Higher than any real version
    run_upgrade(branch="staging", yes=True)
    mock_apply.assert_called_once_with("staging", "99.9.9", yes=True)


@patch("cornerstone.runtime.self_update._fetch_remote_version")
def test_run_upgrade_check_only(mock_fetch, capsys):
    mock_fetch.return_value = "99.9.9"
    rc = run_upgrade(branch="staging", check_only=True)
    assert rc == 0
    out = capsys.readouterr().out
    assert "A new CLI version (99.9.9) is available" in out
