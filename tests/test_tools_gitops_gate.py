"""Tests for tools/gitops_gate.py (ADR-0047 — Agent-Level GitOps Gate)."""

import json
import os
from pathlib import Path


from tools.gitops_gate import BYPASS_TOKEN, LOG_FILE, run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _payload(command: str, extra: str = "") -> str:
    """Build a minimal Claude hook JSON payload for a Bash tool call."""
    data = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    raw = json.dumps(data)
    if extra:
        # Inject extra text (e.g. bypass token) into the raw string
        raw = raw[:-1] + f', "context": "{extra}"' + "}"
    return raw


def _decision(result: dict) -> str:
    return result["hookSpecificOutput"]["permissionDecision"]


def _reason(result: dict) -> str:
    """Return deny reason or advisory context — works for both warn and deny."""
    out = result["hookSpecificOutput"]
    return out.get("permissionDecisionReason", "") or out.get("additionalContext", "")


def _run_in(tmp_path: Path, command: str, extra: str = "") -> dict:
    """Run the gate with cwd set to tmp_path (which has a .cornerstone marker)."""
    (tmp_path / ".cornerstone").write_text("cornerstone_version: 0.32.0\n")
    original = os.getcwd()
    os.chdir(tmp_path)
    try:
        return run(_payload(command, extra))
    finally:
        os.chdir(original)


# ---------------------------------------------------------------------------
# Safe commands — always ALLOW
# ---------------------------------------------------------------------------


def test_git_status_allowed(tmp_path):
    result = _run_in(tmp_path, "git status --porcelain")
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


def test_git_log_allowed(tmp_path):
    result = _run_in(tmp_path, "git log --oneline -10")
    assert _decision(result) == "allow"


def test_git_checkout_branch_allowed(tmp_path):
    result = _run_in(tmp_path, "git checkout feature/my-feature")
    assert _decision(result) == "allow"


def test_cornerstone_flow_feature_finish_allowed(tmp_path):
    result = _run_in(
        tmp_path, ".venv/bin/python -m cornerstone.cli flow feature finish my-feature"
    )
    assert _decision(result) == "allow"


def test_gh_pr_create_allowed(tmp_path):
    result = _run_in(tmp_path, "gh pr create --title 'My PR' --body 'description'")
    assert _decision(result) == "allow"


def test_git_push_feature_branch_allowed(tmp_path):
    result = _run_in(tmp_path, "git push origin feature/my-feature")
    assert _decision(result) == "allow"


# ---------------------------------------------------------------------------
# GITOPS-001 — direct push to protected branch
# ---------------------------------------------------------------------------


def test_gitops_001_push_master_blocked(tmp_path):
    result = _run_in(tmp_path, "git push origin master")
    assert _decision(result) == "deny"
    assert "GITOPS-001" in _reason(result)


def test_gitops_001_push_main_blocked(tmp_path):
    result = _run_in(tmp_path, "git push origin main")
    assert _decision(result) == "deny"
    assert "GITOPS-001" in _reason(result)


def test_gitops_001_push_force_master_blocked(tmp_path):
    result = _run_in(tmp_path, "git push --force origin master")
    assert _decision(result) == "deny"
    assert "GITOPS-001" in _reason(result)


# ---------------------------------------------------------------------------
# GITOPS-002 — raw git merge
# ---------------------------------------------------------------------------


def test_gitops_002_git_merge_warns(tmp_path):
    result = _run_in(tmp_path, "git merge origin/staging")
    assert _decision(result) == "allow"
    assert "GITOPS-002" in _reason(result)


def test_gitops_002_git_merge_no_ff_warns(tmp_path):
    result = _run_in(tmp_path, "git merge --no-ff feature/my-branch")
    assert _decision(result) == "allow"
    assert "GITOPS-002" in _reason(result)


# ---------------------------------------------------------------------------
# GITOPS-003 — gh pr merge --admin
# ---------------------------------------------------------------------------


def test_gitops_003_gh_pr_merge_admin_warns(tmp_path):
    result = _run_in(tmp_path, "gh pr merge 42 --admin --squash")
    assert _decision(result) == "allow"
    assert "GITOPS-003" in _reason(result)


def test_gitops_003_gh_pr_merge_without_admin_allowed(tmp_path):
    result = _run_in(tmp_path, "gh pr merge 42 --squash")
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


# ---------------------------------------------------------------------------
# GITOPS-004 — mutation of branch protection
# ---------------------------------------------------------------------------


def test_gitops_004_protection_put_warns(tmp_path):
    result = _run_in(
        tmp_path, "gh api repos/org/repo/branches/master/protection -X PUT -f body='{}'"
    )
    assert _decision(result) == "allow"
    assert "GITOPS-004" in _reason(result)


def test_gitops_004_protection_delete_warns(tmp_path):
    result = _run_in(
        tmp_path, "gh api repos/org/repo/branches/main/protection -X DELETE"
    )
    assert _decision(result) == "allow"
    assert "GITOPS-004" in _reason(result)


def test_gitops_004_protection_read_allowed(tmp_path):
    result = _run_in(tmp_path, "gh api repos/org/repo/branches/master/protection")
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


# ---------------------------------------------------------------------------
# GITOPS-005 — raw git tag
# ---------------------------------------------------------------------------


def test_gitops_005_git_tag_warns(tmp_path):
    result = _run_in(tmp_path, "git tag v1.2.3")
    assert _decision(result) == "allow"
    assert "GITOPS-005" in _reason(result)


def test_gitops_005_git_tag_annotated_warns(tmp_path):
    result = _run_in(tmp_path, "git tag -a v1.2.3 -m 'Release 1.2.3'")
    assert _decision(result) == "allow"
    assert "GITOPS-005" in _reason(result)


def test_gitops_005_git_tag_list_warns(tmp_path):
    # Even listing tags triggers the rule — conservative by design
    result = _run_in(tmp_path, "git tag --list")
    assert _decision(result) == "allow"
    assert "GITOPS-005" in _reason(result)


# ---------------------------------------------------------------------------
# Bypass token — [skip-gitops]
# ---------------------------------------------------------------------------


def test_bypass_token_suppresses_gitops_001(tmp_path):
    result = _run_in(tmp_path, "git push origin master", extra=BYPASS_TOKEN)
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


def test_bypass_token_suppresses_gitops_002(tmp_path):
    result = _run_in(tmp_path, "git merge origin/staging", extra=BYPASS_TOKEN)
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


def test_bypass_token_suppresses_gitops_005(tmp_path):
    result = _run_in(tmp_path, "git tag v1.0.0", extra=BYPASS_TOKEN)
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


# ---------------------------------------------------------------------------
# Non-Cornerstone repo — gate is a no-op
# ---------------------------------------------------------------------------


def test_non_cornerstone_repo_allows_anything(tmp_path):
    # No .cornerstone marker — gate should be a no-op
    original = os.getcwd()
    os.chdir(tmp_path)
    try:
        result = run(_payload("git push origin master"))
    finally:
        os.chdir(original)
    assert _decision(result) == "allow"
    assert "GITOPS" not in _reason(result)


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------


def test_deny_event_appended_to_log(tmp_path):
    _run_in(tmp_path, "git push origin master")
    log = (tmp_path / LOG_FILE).read_text()
    assert "DENY" in log
    assert "GITOPS-001" in log


def test_bypass_event_appended_to_log(tmp_path):
    _run_in(tmp_path, "git push origin master", extra=BYPASS_TOKEN)
    log = (tmp_path / LOG_FILE).read_text()
    assert "BYPASS" in log
    assert "GITOPS-001" in log


def test_safe_command_does_not_log(tmp_path):
    _run_in(tmp_path, "git status")
    log_path = tmp_path / LOG_FILE
    assert not log_path.exists()


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_empty_command_allowed(tmp_path):
    result = _run_in(tmp_path, "")
    assert _decision(result) == "allow"


def test_invalid_json_payload_allowed(tmp_path):
    (tmp_path / ".cornerstone").write_text("cornerstone_version: 0.32.0\n")
    original = os.getcwd()
    os.chdir(tmp_path)
    try:
        result = run("not-valid-json")
    finally:
        os.chdir(original)
    assert _decision(result) == "allow"


def test_empty_payload_allowed(tmp_path):
    (tmp_path / ".cornerstone").write_text("cornerstone_version: 0.32.0\n")
    original = os.getcwd()
    os.chdir(tmp_path)
    try:
        result = run("")
    finally:
        os.chdir(original)
    assert _decision(result) == "allow"
