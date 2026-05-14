"""Tests for cornerstone.runtime.gitflow (ADR-0050)."""

import pytest

from cornerstone.runtime.gitflow import main, run_gate


# ---------------------------------------------------------------------------
# Non-PR events — gate is a no-op
# ---------------------------------------------------------------------------


def test_non_pr_event_push_skips(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "push")
    assert run_gate() == 0
    assert "skipping" in capsys.readouterr().out.lower()


def test_missing_event_name_skips(monkeypatch):
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    assert run_gate() == 0


def test_non_pr_event_schedule_skips(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    assert run_gate() == 0


# ---------------------------------------------------------------------------
# PR event — missing GITHUB_HEAD_REF warns and passes
# ---------------------------------------------------------------------------


def test_pr_event_no_head_ref_warns(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.delenv("GITHUB_HEAD_REF", raising=False)
    monkeypatch.delenv("GITHUB_BASE_REF", raising=False)
    assert run_gate() == 0
    assert "WARN" in capsys.readouterr().out


def test_pr_event_empty_head_ref_warns(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_HEAD_REF", "")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    assert run_gate() == 0
    assert "WARN" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# PR to main — valid heads (staging, release/*, hotfix/*)
# ---------------------------------------------------------------------------


def test_main_accepts_staging(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "staging")
    assert run_gate() == 0


def test_main_accepts_release(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "release/1.2.0")
    assert run_gate() == 0


def test_main_accepts_hotfix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "hotfix/critical-patch")
    assert run_gate() == 0


# ---------------------------------------------------------------------------
# PR to main — invalid heads
# ---------------------------------------------------------------------------


def test_main_rejects_feature(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "feature/some-feature")
    assert run_gate() == 1
    assert "FAIL" in capsys.readouterr().out


def test_main_rejects_chore(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "chore/cleanup")
    assert run_gate() == 1


def test_main_rejects_fix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "fix/some-bug")
    assert run_gate() == 1


def test_main_rejects_docs(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "docs/update")
    assert run_gate() == 1


# ---------------------------------------------------------------------------
# PR to master — same rules as main (ADR-0074)
# ---------------------------------------------------------------------------


def test_master_accepts_staging(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "staging")
    assert run_gate() == 0


def test_master_accepts_release(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "release/1.2.0")
    assert run_gate() == 0


def test_master_accepts_hotfix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "hotfix/critical-patch")
    assert run_gate() == 0


def test_master_rejects_feature(monkeypatch, capsys):
    """Regression: PR #324 shape — feature → master must fail (ADR-0074)."""
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "feature/community-v1-beta")
    assert run_gate() == 1
    out = capsys.readouterr().out
    assert "FAIL" in out
    assert "master" in out
    assert "ADR-0074" in out


def test_master_rejects_chore(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "chore/cleanup")
    assert run_gate() == 1


def test_master_rejects_fix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "fix/some-bug")
    assert run_gate() == 1


def test_master_rejects_docs(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "master")
    monkeypatch.setenv("GITHUB_HEAD_REF", "docs/update")
    assert run_gate() == 1


# ---------------------------------------------------------------------------
# PR to staging — valid heads (feature/*, hotfix/*, release/*, chore/*, docs/*, fix/*)
# ---------------------------------------------------------------------------


def test_staging_accepts_feature(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "feature/new-thing")
    assert run_gate() == 0


def test_staging_accepts_hotfix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "hotfix/urgent")
    assert run_gate() == 0


def test_staging_accepts_release(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "release/2.0.0")
    assert run_gate() == 0


def test_staging_accepts_chore(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "chore/update-deps")
    assert run_gate() == 0


def test_staging_accepts_docs(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "docs/update-readme")
    assert run_gate() == 0


def test_staging_accepts_fix(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "fix/bug-123")
    assert run_gate() == 0


# ---------------------------------------------------------------------------
# PR to staging — invalid heads
# ---------------------------------------------------------------------------


def test_staging_rejects_random_branch(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "wip/some-work")
    assert run_gate() == 1
    assert "FAIL" in capsys.readouterr().out


def test_staging_rejects_bare_name(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "staging")
    monkeypatch.setenv("GITHUB_HEAD_REF", "mybranch")
    assert run_gate() == 1


# ---------------------------------------------------------------------------
# PR to other base — no special rule, always passes
# ---------------------------------------------------------------------------


def test_other_base_passes(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "develop")
    monkeypatch.setenv("GITHUB_HEAD_REF", "anything/here")
    assert run_gate() == 0


# ---------------------------------------------------------------------------
# main() — sys.exit wrapper
# ---------------------------------------------------------------------------


def test_main_pass_exits_0(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "push")
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 0


def test_main_fail_exits_1(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("GITHUB_HEAD_REF", "feature/bad")
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 1
