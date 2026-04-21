"""Tests for cornerstone.runtime.rtk (Issue #68)."""

import subprocess
from unittest.mock import patch, MagicMock
from cornerstone.runtime.rtk import run_rtk_init


def test_run_rtk_init_success():
    with patch("subprocess.run") as mock_run:
        # First call for version check, second for init
        mock_run.return_value = MagicMock(returncode=0)
        
        rc = run_rtk_init(is_global=False)
        
        assert rc == 0
        assert mock_run.call_count == 2
        # Check second call (init)
        args, _ = mock_run.call_args_list[1]
        assert args[0] == ["rtk", "init"]


def test_run_rtk_init_global_success():
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        
        rc = run_rtk_init(is_global=True)
        
        assert rc == 0
        args, _ = mock_run.call_args_list[1]
        assert args[0] == ["rtk", "init", "-g"]


def test_run_rtk_init_not_installed():
    with patch("subprocess.run", side_effect=FileNotFoundError()):
        rc = run_rtk_init()
        assert rc == 1


def test_run_rtk_init_fail():
    with patch("subprocess.run") as mock_run:
        # Mock version check success, but init failure
        mock_run.side_effect = [MagicMock(returncode=0), subprocess.CalledProcessError(1, ["rtk", "init"])]
        
        rc = run_rtk_init()
        assert rc == 1


def test_run_rtk_init_unexpected_error():
    with patch("subprocess.run") as mock_run:
        # Mock version check success, but init unexpected error
        mock_run.side_effect = [MagicMock(returncode=0), Exception("Unexpected")]
        
        rc = run_rtk_init()
        assert rc == 1
