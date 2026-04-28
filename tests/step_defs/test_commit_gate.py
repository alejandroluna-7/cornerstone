"""BDD step definitions for tests/features/commit_gate.feature."""

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.runtime.commit import run_gate

scenarios("../features/commit_gate.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx():
    """Mutable context shared across steps in a scenario."""
    return {
        "message": "",
        "exit_code": None,
        "output": "",
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given('a commit message "feat(auth): add JWT refresh endpoint"')
def msg_feat_auth(ctx):
    ctx["message"] = "feat(auth): add JWT refresh endpoint"


@given('a commit message "fix: correct off-by-one error in pagination"')
def msg_fix(ctx):
    ctx["message"] = "fix: correct off-by-one error in pagination"


@given('a commit message "Added new feature without format"')
def msg_no_format(ctx):
    ctx["message"] = "Added new feature without format"


@given('a commit message "hack: bypass security check"')
def msg_unknown_type(ctx):
    ctx["message"] = "hack: bypass security check"


@given('a commit message "feat: add feature\\n\\nfix: also resolved bug\\n"')
def msg_bundled(ctx):
    ctx["message"] = "feat: add feature\n\nfix: also resolved bug\n"


@given('a commit message "chore: multi-concern scaffold [skip-atomic]"')
def msg_skip(ctx):
    ctx["message"] = "chore: multi-concern scaffold [skip-atomic]"


@given('a commit message "skill(commit): add atomic commit skill"')
def msg_skill(ctx):
    ctx["message"] = "skill(commit): add atomic commit skill"


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("I run the commit gate")
def run_commit_gate(ctx, capsys):
    ctx["exit_code"] = run_gate(ctx["message"])
    ctx["output"] = capsys.readouterr().out


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("the gate should pass")
def gate_passes(ctx):
    assert ctx["exit_code"] == 0, (
        f"Expected pass (0), got {ctx['exit_code']}.\nOutput:\n{ctx['output']}"
    )


@then("the gate should fail")
def gate_fails(ctx):
    assert ctx["exit_code"] == 1, (
        f"Expected fail (1), got {ctx['exit_code']}.\nOutput:\n{ctx['output']}"
    )


@then('the output should contain "PASS"')
def output_pass(ctx):
    assert "PASS" in ctx["output"]


@then('the output should contain "FAIL"')
def output_fail(ctx):
    assert "FAIL" in ctx["output"]


@then('the output should contain "WARN"')
def output_warn(ctx):
    assert "WARN" in ctx["output"]
