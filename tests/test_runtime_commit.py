"""Tests for cornerstone.runtime.commit (Phase 5 absorption from tools/check_atomic_commit.py)."""

from unittest.mock import patch

from cornerstone.runtime.commit import _read_message, run_gate


# ---------------------------------------------------------------------------
# _read_message
# ---------------------------------------------------------------------------


def test_read_message_strips_git_comment_lines(tmp_path):
    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text("feat: add feature\n# On branch main\n# Changes:\n")
    result = _read_message(str(msg_file))
    assert result == "feat: add feature"


def test_read_message_preserves_body(tmp_path):
    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text("feat: add feature\n\nBody text here.\n")
    result = _read_message(str(msg_file))
    assert "Body text here." in result


# ---------------------------------------------------------------------------
# run_gate — pass cases
# ---------------------------------------------------------------------------


def test_run_gate_passes_valid_conventional_commit(capsys):
    result = run_gate("feat(auth): add JWT refresh endpoint")
    assert result == 0
    assert "PASS" in capsys.readouterr().out


def test_run_gate_passes_fix_type(capsys):
    result = run_gate("fix: correct off-by-one error")
    assert result == 0


def test_run_gate_passes_with_scope(capsys):
    result = run_gate("docs(adr): add ADR-0042")
    assert result == 0


def test_run_gate_bypasses_with_skip_token(capsys):
    result = run_gate("chore: multi-concern commit [skip-atomic]")
    assert result == 0
    assert "WARN" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# run_gate — fail cases
# ---------------------------------------------------------------------------


def test_run_gate_fails_invalid_format(capsys):
    result = run_gate("Added new feature without conventional commit format")
    assert result == 1
    assert "FAIL" in capsys.readouterr().out


def test_run_gate_fails_unknown_type(capsys):
    result = run_gate("hack: bypass security check")
    assert result == 1


def test_run_gate_fails_bundled_concern(capsys):
    message = "feat: add feature\n\nfix: also resolved bug\n"
    result = run_gate(message)
    assert result == 1
    assert "FAIL" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# run_gate — skill type (ADR-0021)
# ---------------------------------------------------------------------------


def test_run_gate_passes_skill_type(capsys):
    result = run_gate("skill(commit): add atomic commit skill")
    assert result == 0


# ---------------------------------------------------------------------------
# _record_bypass — audit log
# ---------------------------------------------------------------------------


def test_record_bypass_writes_log(tmp_path, monkeypatch):
    from cornerstone.runtime.commit import _record_bypass, BYPASS_LOG

    monkeypatch.chdir(tmp_path)
    _record_bypass("feat: test commit [skip-atomic]", "[skip-atomic]")
    log = tmp_path / BYPASS_LOG
    assert log.exists()
    content = log.read_text()
    assert "skip-atomic" in content


def test_record_bypass_handles_oserror(monkeypatch, tmp_path):
    from cornerstone.runtime.commit import _record_bypass

    monkeypatch.chdir(tmp_path)
    # Make bypass log dir read-only to trigger OSError
    with patch("builtins.open", side_effect=OSError("no write")):
        _record_bypass("feat: test", "[skip-atomic]")  # should not raise


# ---------------------------------------------------------------------------
# run_gate — 'and' warning
# ---------------------------------------------------------------------------


def test_run_gate_warns_on_action_and_action(capsys):
    result = run_gate("feat: add login and update session handler")
    assert result == 0  # still passes
    out = capsys.readouterr().out
    assert "WARN" in out or "PASS" in out


# ---------------------------------------------------------------------------
# main() — various argv paths
# ---------------------------------------------------------------------------


def test_main_with_message_flag(capsys):
    from cornerstone.runtime.commit import main
    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(["--message", "feat: add feature"])
    assert exc_info.value.code == 0


def test_main_with_commit_msg_file(tmp_path, capsys):
    from cornerstone.runtime.commit import main
    import pytest

    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text("feat: add feature\n")
    with pytest.raises(SystemExit) as exc_info:
        main([str(msg_file)])
    assert exc_info.value.code == 0


def test_main_reads_stdin(capsys):
    from cornerstone.runtime.commit import main
    import io
    import pytest

    with (
        patch("sys.stdin", io.StringIO("fix: patch bug")),
        patch("sys.stdin.isatty", return_value=False),
    ):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code == 0


def test_main_no_input_exits_nonzero():
    from cornerstone.runtime.commit import main
    import pytest

    with patch("sys.stdin.isatty", return_value=True):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code != 0
