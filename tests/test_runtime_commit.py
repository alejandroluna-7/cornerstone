"""Tests for cornerstone.runtime.commit (Phase 5 absorption from tools/check_atomic_commit.py)."""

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
