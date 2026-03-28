"""Tests for cornerstone.runtime.adr (Phase 5 absorption from tools/check_adr_gate.py)."""

from cornerstone.runtime.adr import (
    _is_excluded,
    _is_guarded,
    _is_new_adr,
    _normalise,
    _split_file_list,
    run_gate,
)


# ---------------------------------------------------------------------------
# _normalise
# ---------------------------------------------------------------------------


def test_normalise_strips_leading_dot_slash():
    assert _normalise("./services/foo.py") == "services/foo.py"


def test_normalise_rejects_absolute_path():
    assert _normalise("/etc/passwd") == ""


def test_normalise_rejects_traversal():
    assert _normalise("../secret.py") == ""


def test_normalise_windows_backslashes():
    assert _normalise(".\\services\\foo.py") == "services/foo.py"


# ---------------------------------------------------------------------------
# _split_file_list
# ---------------------------------------------------------------------------


def test_split_file_list_handles_newlines():
    result = _split_file_list("services/a.py\nservices/b.py")
    assert "services/a.py" in result
    assert "services/b.py" in result


def test_split_file_list_handles_spaces():
    result = _split_file_list("services/a.py services/b.py")
    assert len(result) == 2


def test_split_file_list_empty_string():
    assert _split_file_list("") == []


# ---------------------------------------------------------------------------
# _is_guarded / _is_excluded / _is_new_adr
# ---------------------------------------------------------------------------


def test_is_guarded_for_service_file():
    assert _is_guarded("services/foo/bar.py") is True


def test_is_guarded_false_for_test_file():
    assert _is_guarded("tests/test_foo.py") is False


def test_is_excluded_for_check_adr_gate():
    assert _is_excluded("tools/check_adr_gate.py") is True


def test_is_guarded_excluded_file_returns_false():
    # tools/check_adr_gate.py matches guarded pattern but is excluded
    assert _is_guarded("tools/check_adr_gate.py") is False


def test_is_new_adr_true():
    assert _is_new_adr("docs/adr/ADR-0001-some-decision.md") is True


def test_is_new_adr_false_for_regular_file():
    assert _is_new_adr("services/foo.py") is False


# ---------------------------------------------------------------------------
# run_gate — pass cases
# ---------------------------------------------------------------------------


def test_run_gate_passes_when_no_guarded_files(capsys):
    result = run_gate(
        changed_files=["tests/test_foo.py"],
        new_files=[],
        commit_message="test: add test",
        skip_flag=False,
    )
    assert result == 0
    assert "PASS" in capsys.readouterr().out


def test_run_gate_passes_with_new_adr(capsys):
    result = run_gate(
        changed_files=["services/my_service/module.py"],
        new_files=["docs/adr/ADR-0042-new-decision.md"],
        commit_message="feat: add feature",
        skip_flag=False,
    )
    assert result == 0


def test_run_gate_bypasses_with_skip_flag(capsys):
    result = run_gate(
        changed_files=["services/my_service/module.py"],
        new_files=[],
        commit_message="fix: trivial fix",
        skip_flag=True,
    )
    assert result == 0
    assert "WARN" in capsys.readouterr().out


def test_run_gate_bypasses_with_skip_token_in_message(capsys):
    result = run_gate(
        changed_files=["services/my_service/module.py"],
        new_files=[],
        commit_message="fix: trivial fix [skip-adr]",
        skip_flag=False,
    )
    assert result == 0


# ---------------------------------------------------------------------------
# run_gate — fail case
# ---------------------------------------------------------------------------


def test_run_gate_fails_when_guarded_changed_no_adr(capsys):
    result = run_gate(
        changed_files=["services/my_service/module.py"],
        new_files=[],
        commit_message="feat: add feature",
        skip_flag=False,
    )
    assert result == 1
    assert "FAILED" in capsys.readouterr().out
