"""Tests for tools/sonar_sync.py — close_resolved_issues."""

from unittest.mock import patch

from tools.sonar_sync import close_resolved_issues


def test_close_resolved_closes_stale_issues():
    existing = {"key-resolved": 472, "key-still-open": 500}
    open_sq_keys = {"key-still-open"}

    with patch("tools.sonar_sync.subprocess.run") as mock_run:
        closed = close_resolved_issues(existing, open_sq_keys, dry_run=False)

    assert closed == 1
    assert mock_run.call_count == 1
    call_args = mock_run.call_args[0][0]
    assert "472" in call_args
    assert "close" in call_args


def test_close_resolved_dry_run_does_not_call_subprocess():
    existing = {"key-a": 1, "key-b": 2}
    open_sq_keys = set()  # both are resolved

    with patch("tools.sonar_sync.subprocess.run") as mock_run:
        closed = close_resolved_issues(existing, open_sq_keys, dry_run=True)

    assert closed == 2
    mock_run.assert_not_called()


def test_close_resolved_nothing_to_close():
    existing = {"key-open": 100}
    open_sq_keys = {"key-open"}

    with patch("tools.sonar_sync.subprocess.run") as mock_run:
        closed = close_resolved_issues(existing, open_sq_keys, dry_run=False)

    assert closed == 0
    mock_run.assert_not_called()


def test_close_resolved_empty_existing():
    with patch("tools.sonar_sync.subprocess.run") as mock_run:
        closed = close_resolved_issues({}, {"key-x"}, dry_run=False)

    assert closed == 0
    mock_run.assert_not_called()


def test_close_resolved_all_stale():
    existing = {"old-1": 10, "old-2": 11, "old-3": 12}
    open_sq_keys = set()

    with patch("tools.sonar_sync.subprocess.run") as mock_run:
        closed = close_resolved_issues(existing, open_sq_keys, dry_run=False)

    assert closed == 3
    assert mock_run.call_count == 3
    closed_numbers = {
        c[0][0][c[0][0].index("close") + 1] for c in mock_run.call_args_list
    }
    assert closed_numbers == {"10", "11", "12"}
