"""Tests for tools/adr_gate.py — deterministic ADR gate (context-window-safe)."""

import json
from unittest.mock import patch, MagicMock


from tools.adr_gate import (
    _needs_adr,
    _has_pending_adr,
    _parse_payload,
    run,
    _precommit_check,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _payload(file_path: str, extra: str = "") -> str:
    """Build a minimal Claude hook JSON payload for an Edit/Write tool call."""
    data = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "tool_input": {"file_path": file_path},
    }
    raw = json.dumps(data)
    if extra:
        raw = raw[:-1] + f', "context": "{extra}"' + "}"
    return raw


def _decision(result: dict) -> str:
    return result["hookSpecificOutput"]["permissionDecision"]


def _reason(result: dict) -> str:
    return result["hookSpecificOutput"].get("permissionDecisionReason", "")


# ---------------------------------------------------------------------------
# _needs_adr — file path classification
# ---------------------------------------------------------------------------


class TestNeedsAdr:
    def test_python_file_needs_adr(self):
        assert _needs_adr("src/mypackage/service.py") is True

    def test_shell_script_needs_adr(self):
        assert _needs_adr("tools/deploy.sh") is True

    def test_yaml_needs_adr(self):
        assert _needs_adr(".github/workflows/ci.yml") is True

    def test_yaml_alt_extension(self):
        assert _needs_adr("config/settings.yaml") is True

    def test_md_needs_adr(self):
        assert _needs_adr("README.md") is True
        assert _needs_adr("AGENTS.md") is True

    def test_adr_file_itself_exempt(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CORNERSTONE_ADR_PATH", "docs/adr")
        import importlib
        import tools.adr_gate as ag

        importlib.reload(ag)
        assert ag._needs_adr("docs/adr/ADR-0054-my-decision.md") is False

    def test_test_file_exempt(self):
        assert _needs_adr("tests/test_service.py") is False

    def test_nested_test_file_exempt(self):
        assert _needs_adr("src/tests/test_utils.py") is False

    def test_cookiecutter_template_exempt(self):
        assert _needs_adr("{{cookiecutter.project_slug}}/src/main.py") is False

    def test_json_not_required(self):
        assert _needs_adr("config/data.json") is False

    def test_empty_path(self):
        assert _needs_adr("") is False

    def test_txt_not_required(self):
        assert _needs_adr("notes.txt") is False


# ---------------------------------------------------------------------------
# _parse_payload — JSON parsing
# ---------------------------------------------------------------------------


class TestParsePayload:
    def test_extracts_file_path(self):
        file_path, bypass = _parse_payload(_payload("src/app.py"))
        assert file_path == "src/app.py"
        assert bypass is False

    def test_detects_bypass_token(self):
        _, bypass = _parse_payload(_payload("src/app.py", extra="[skip-adr]"))
        assert bypass is True

    def test_detects_bypass_alt(self):
        raw = _payload("src/app.py")[:-1] + ', "flag": "--skip-adr"}'
        _, bypass = _parse_payload(raw)
        assert bypass is True

    def test_empty_payload(self):
        file_path, bypass = _parse_payload("")
        assert file_path == ""
        assert bypass is False

    def test_malformed_json(self):
        file_path, bypass = _parse_payload("{not valid json}")
        assert file_path == ""
        assert bypass is False

    def test_missing_file_path_key(self):
        raw = json.dumps({"tool_input": {"command": "ls"}})
        file_path, _ = _parse_payload(raw)
        assert file_path == ""


# ---------------------------------------------------------------------------
# _has_pending_adr — git status check
# ---------------------------------------------------------------------------


class TestHasPendingAdr:
    def test_new_untracked_adr(self, monkeypatch):
        monkeypatch.setenv("CORNERSTONE_ADR_PATH", "docs/adr")
        mock_result = type(
            "R",
            (),
            {
                "stdout": "?? docs/adr/ADR-0054-new-decision.md\n",
                "returncode": 0,
            },
        )()
        with patch("subprocess.run", return_value=mock_result):
            assert _has_pending_adr() is True

    def test_staged_adr(self, monkeypatch):
        monkeypatch.setenv("CORNERSTONE_ADR_PATH", "docs/adr")
        mock_result = type(
            "R",
            (),
            {
                "stdout": "A  docs/adr/ADR-0054-new-decision.md\n",
                "returncode": 0,
            },
        )()
        with patch("subprocess.run", return_value=mock_result):
            assert _has_pending_adr() is True

    def test_no_pending_adr(self, monkeypatch):
        monkeypatch.setenv("CORNERSTONE_ADR_PATH", "docs/adr")
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            assert _has_pending_adr() is False

    def test_git_failure_is_fail_open(self):
        with patch("subprocess.run", side_effect=FileNotFoundError("git not found")):
            # Fail-open: if git is unavailable, don't block
            assert _has_pending_adr() is True


# ---------------------------------------------------------------------------
# run() — end-to-end decision
# ---------------------------------------------------------------------------


class TestRun:
    # ── ALLOW cases ─────────────────────────────────────────────────────────

    def test_allow_non_required_file(self):
        result = run(_payload("README.txt"))
        assert _decision(result) == "allow"

    def test_deny_md_file_no_adr(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("AGENTS.md"))
        assert _decision(result) == "deny"

    def test_allow_adr_md_file_no_adr(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(
                _payload("docs/adr/ADR-0099-remove-md-exemption-from-adr-mandate.md")
            )
        assert _decision(result) == "allow"

    def test_allow_test_file(self):
        result = run(_payload("tests/test_service.py"))
        assert _decision(result) == "allow"

    def test_allow_empty_payload(self):
        result = run("")
        assert _decision(result) == "allow"

    def test_allow_when_adr_pending(self):
        mock_result = type(
            "R",
            (),
            {
                "stdout": "?? docs/adr/ADR-0054-fix.md\n",
                "returncode": 0,
            },
        )()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py"))
        assert _decision(result) == "allow"

    def test_allow_bypass_token(self):
        """[skip-adr] in payload bypasses the gate even if no ADR is pending."""
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py", extra="[skip-adr]"))
        assert _decision(result) == "allow"

    def test_allow_cookiecutter_template(self):
        result = run(_payload("{{cookiecutter.project_slug}}/src/main.py"))
        assert _decision(result) == "allow"

    # ── DENY cases ──────────────────────────────────────────────────────────

    def test_deny_python_file_no_adr(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py"))
        assert _decision(result) == "deny"

    def test_deny_yaml_no_adr(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload(".github/workflows/ci.yml"))
        assert _decision(result) == "deny"

    def test_deny_message_contains_adr_path(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py"))
        assert "docs/adr" in _reason(result)

    def test_deny_message_references_architect_skill(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py"))
        assert "architect" in _reason(result).lower()

    def test_deny_message_contains_skip_hint(self):
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            result = run(_payload("src/service.py"))
        assert "[skip-adr]" in _reason(result)

    # ── Bypass logging ───────────────────────────────────────────────────────

    def test_bypass_is_logged(self, tmp_path, monkeypatch):
        log_file = tmp_path / ".adr-gate-bypasses.log"
        mock_result = type("R", (), {"stdout": "", "returncode": 0})()
        with patch("subprocess.run", return_value=mock_result):
            with patch("tools.adr_gate._LOG_FILE", log_file):
                run(_payload("src/service.py", extra="[skip-adr]"))
        assert log_file.exists()
        assert "[skip-adr]" in log_file.read_text()


# ---------------------------------------------------------------------------
# _precommit_check (ADR-0094 — bypass parity with PreToolUse hook)
# ---------------------------------------------------------------------------


class TestPrecommitCheck:
    def _mock_run(
        self,
        staged="src/service.py",
        porcelain="M  src/service.py",
        diff="",
        adr_status="",
    ):
        def side_effect(cmd, **kwargs):
            r = MagicMock()
            r.returncode = 0
            if "--name-only" in cmd:
                r.stdout = staged
            elif "--porcelain" in cmd and "docs/adr" in " ".join(cmd):
                r.stdout = adr_status
            elif cmd == ["git", "diff", "--cached"]:
                r.stdout = diff
            elif "symbolic-ref" in cmd:
                r.stdout = "feature/test"
            else:
                r.stdout = ""
            return r

        return side_effect

    def test_allow_when_no_adr_required_files_staged(self):
        with patch(
            "tools.adr_gate.subprocess.run",
            side_effect=self._mock_run(staged="README.txt"),
        ):
            assert _precommit_check() == 0

    def test_allow_when_pending_adr_staged(self):
        with patch(
            "tools.adr_gate.subprocess.run",
            side_effect=self._mock_run(adr_status="?? docs/adr/ADR-0099.md"),
        ):
            assert _precommit_check() == 0

    def test_deny_when_py_staged_no_adr(self):
        with patch("tools.adr_gate.subprocess.run", side_effect=self._mock_run()):
            assert _precommit_check() == 1

    def test_allow_bypass_token_in_staged_diff(self):
        diff_with_token = "+# [skip-adr] trivial priority swap\ndef foo(): pass"
        with patch(
            "tools.adr_gate.subprocess.run",
            side_effect=self._mock_run(diff=diff_with_token),
        ):
            assert _precommit_check() == 0

    def test_allow_bypass_alt_token_in_staged_diff(self):
        diff_with_alt = "+# --skip-adr formatting fix\ndef foo(): pass"
        with patch(
            "tools.adr_gate.subprocess.run",
            side_effect=self._mock_run(diff=diff_with_alt),
        ):
            assert _precommit_check() == 0

    def test_bypass_is_logged(self, tmp_path):
        diff_with_token = "+# [skip-adr] fixes #355"
        with patch(
            "tools.adr_gate.subprocess.run",
            side_effect=self._mock_run(diff=diff_with_token),
        ):
            with patch("tools.adr_gate._LOG_FILE", tmp_path / ".adr-gate-bypasses.log"):
                _precommit_check()
        assert (tmp_path / ".adr-gate-bypasses.log").exists()

    def test_allow_on_hotfix_branch(self):
        def side_effect(cmd, **kwargs):
            r = MagicMock()
            r.returncode = 0
            r.stdout = "hotfix/fix-123" if "symbolic-ref" in cmd else "src/service.py"
            return r

        with patch("tools.adr_gate.subprocess.run", side_effect=side_effect):
            assert _precommit_check() == 0
