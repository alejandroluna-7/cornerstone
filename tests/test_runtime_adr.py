"""Tests for cornerstone.runtime.adr (Phase 5 absorption from tools/check_adr_gate.py)."""

from unittest.mock import patch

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


# ---------------------------------------------------------------------------
# _record_bypass — audit log
# ---------------------------------------------------------------------------


def test_record_bypass_writes_log(tmp_path, monkeypatch):
    from cornerstone.runtime.adr import _record_bypass, BYPASS_LOG

    monkeypatch.chdir(tmp_path)
    _record_bypass(
        "--skip-adr flag", ["services/a.py", "services/b.py"], "fix: something"
    )
    log = tmp_path / BYPASS_LOG
    assert log.exists()
    assert "--skip-adr" in log.read_text()


def test_record_bypass_truncates_long_file_list(tmp_path, monkeypatch):
    from cornerstone.runtime.adr import _record_bypass, BYPASS_LOG

    monkeypatch.chdir(tmp_path)
    files = [f"services/file{i}.py" for i in range(10)]
    _record_bypass("--skip-adr flag", files, "fix: msg")
    log = tmp_path / BYPASS_LOG
    assert "+5 more" in log.read_text()


def test_record_bypass_handles_oserror(monkeypatch):
    from cornerstone.runtime.adr import _record_bypass

    with patch("builtins.open", side_effect=OSError("no write")):
        _record_bypass("reason", ["f.py"], "msg")  # should not raise


# ---------------------------------------------------------------------------
# main() — CLI entrypoint
# ---------------------------------------------------------------------------


def test_main_with_changed_files_arg(capsys):
    from cornerstone.runtime.adr import main
    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(["--changed-files", "tests/test_foo.py"])
    assert exc_info.value.code == 0


def test_main_reads_stdin(capsys):
    from cornerstone.runtime.adr import main
    import io
    import pytest

    with (
        patch("sys.stdin", io.StringIO("tests/test_foo.py")),
        patch("sys.stdin.isatty", return_value=False),
    ):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code == 0


def test_main_with_new_files_and_guarded(capsys):
    from cornerstone.runtime.adr import main
    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--changed-files",
                "services/foo.py",
                "--new-files",
                "docs/adr/ADR-0099-test.md",
                "--commit-message",
                "feat: something",
            ]
        )
    assert exc_info.value.code == 0


def test_main_with_skip_adr_flag(capsys):
    from cornerstone.runtime.adr import main
    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--changed-files",
                "services/foo.py",
                "--skip-adr",
            ]
        )
    assert exc_info.value.code == 0


def test_main_empty_invocation(capsys):
    from cornerstone.runtime.adr import main
    import pytest

    with patch("sys.stdin.isatty", return_value=True):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code == 0


def test_adr_gate_blocks_org_adr_in_changed_files(capsys):
    from cornerstone.runtime.adr import run_gate

    changed_files = ["docs/adr/org/ORG-ADR-0001.md"]
    result = run_gate(
        changed_files=changed_files, new_files=[], commit_message="", skip_flag=False
    )
    assert result == 1
    out, _ = capsys.readouterr()
    assert "Organization ADR Modification Detected" in out


def test_adr_gate_blocks_org_adr_in_new_files(capsys):
    from cornerstone.runtime.adr import run_gate

    new_files = ["docs/adr/org/ORG-ADR-0002.md"]
    result = run_gate(
        changed_files=[], new_files=new_files, commit_message="", skip_flag=False
    )
    assert result == 1
    out, _ = capsys.readouterr()
    assert "Organization ADR Modification Detected" in out


def test_adr_gate_org_adr_ignores_skip_flag(capsys):
    from cornerstone.runtime.adr import run_gate

    changed_files = ["docs/adr/org/ORG-ADR-0001.md"]
    result = run_gate(
        changed_files=changed_files,
        new_files=[],
        commit_message="[skip-adr]",
        skip_flag=True,
    )
    assert result == 1
    out, _ = capsys.readouterr()
    assert "Organization ADR Modification Detected" in out
