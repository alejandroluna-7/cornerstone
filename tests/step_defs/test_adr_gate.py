"""BDD step definitions for tests/features/adr_gate.feature."""

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.runtime.adr import run_gate

scenarios("../features/adr_gate.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx():
    """Mutable context shared across steps in a scenario."""
    return {
        "changed_files": [],
        "new_files": [],
        "commit_message": "feat: some change",
        "skip_flag": False,
        "exit_code": None,
        "output": "",
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given("no guarded files were changed")
def no_guarded_files(ctx):
    ctx["changed_files"] = ["tests/test_foo.py", "README.md"]


@given('a guarded library file "services/auth/module.py" was changed')
def guarded_file_changed(ctx):
    ctx["changed_files"] = ["services/auth/module.py"]


@given('a new ADR "docs/adr/ADR-0042-new-decision.md" is included in the commit')
def new_adr_included(ctx):
    ctx["new_files"] = ["docs/adr/ADR-0042-new-decision.md"]


@given("no new ADR file is included in the commit")
def no_new_adr(ctx):
    ctx["new_files"] = []


@given("the --skip-adr flag is set")
def skip_adr_flag(ctx):
    ctx["skip_flag"] = True


@given('the commit message contains "[skip-adr]"')
def skip_adr_in_message(ctx):
    ctx["commit_message"] = "fix: trivial fix [skip-adr]"


@given('only "tools/check_adr_gate.py" was changed')
def excluded_file_only(ctx):
    ctx["changed_files"] = ["tools/check_adr_gate.py"]


@given('a changed file path contains ".." traversal sequences')
def traversal_path(ctx):
    ctx["changed_files"] = ["../secret.py", "../../etc/passwd"]


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("I run the ADR gate")
def run_adr_gate(ctx, capsys):
    ctx["exit_code"] = run_gate(
        changed_files=ctx["changed_files"],
        new_files=ctx["new_files"],
        commit_message=ctx["commit_message"],
        skip_flag=ctx["skip_flag"],
    )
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


@then('the output should contain "No library source files were changed"')
def output_no_guarded(ctx):
    assert "No library source files were changed" in ctx["output"]


@then('the output should contain "accompanied by a new ADR"')
def output_adr_present(ctx):
    assert "accompanied by a new ADR" in ctx["output"]


@then('the output should contain "ADR-GATE FAILED"')
def output_gate_failed(ctx):
    assert "ADR-GATE FAILED" in ctx["output"]


@then('the output should contain "WARN"')
def output_warn(ctx):
    assert "WARN" in ctx["output"]
