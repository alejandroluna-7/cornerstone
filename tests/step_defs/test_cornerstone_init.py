"""BDD step definitions for tests/features/cornerstone_init.feature."""

import json

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone import __version__
from cornerstone.runtime.init_cmd import init_project

scenarios("../features/cornerstone_init.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx(tmp_path):
    """Mutable context shared across steps in a scenario."""
    return {
        "project_dir": tmp_path,
        "exit_code": None,
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given("a directory with no .cornerstone file")
def no_marker(ctx):
    assert not (ctx["project_dir"] / ".cornerstone").exists()


@given('a directory with a .cornerstone file for starter "mcp"')
def marker_with_mcp(ctx):
    marker = {"starter": "mcp", "cornerstone_version": "0.5.0", "generated_at": "old"}
    (ctx["project_dir"] / ".cornerstone").write_text(json.dumps(marker))


@given('a directory with a .cornerstone file for an old version "0.0.1"')
def marker_with_old_version(ctx):
    marker = {"starter": "base", "cornerstone_version": "0.0.1", "generated_at": "old"}
    (ctx["project_dir"] / ".cornerstone").write_text(json.dumps(marker))


@given("a directory with a malformed .cornerstone file")
def malformed_marker(ctx):
    (ctx["project_dir"] / ".cornerstone").write_text("not valid json {{{")


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("I run cornerstone init in that directory")
def run_init(ctx):
    ctx["exit_code"] = init_project(ctx["project_dir"])


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("a .cornerstone file should be created")
def marker_exists(ctx):
    assert (ctx["project_dir"] / ".cornerstone").exists()


@then('the marker should contain "starter": "unknown"')
def marker_starter_unknown(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["starter"] == "unknown"


@then("the marker should contain the current cornerstone_version")
def marker_current_version(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["cornerstone_version"] == __version__


@then('the marker should contain a UTC timestamp ending in "Z"')
def marker_timestamp_z(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["generated_at"].endswith("Z")


@then('the .cornerstone file should contain "starter": "mcp"')
def marker_starter_mcp(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["starter"] == "mcp"


@then("the .cornerstone file should contain the current cornerstone_version")
def marker_updated_version(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["cornerstone_version"] == __version__


@then('the version should not be "0.0.1"')
def version_not_old(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert data["cornerstone_version"] != "0.0.1"


@then("a valid .cornerstone file should be created")
def valid_marker_after_corrupt(ctx):
    data = json.loads((ctx["project_dir"] / ".cornerstone").read_text())
    assert "starter" in data
    assert "cornerstone_version" in data


@then("the command should exit with code 0")
def exit_code_zero(ctx):
    assert ctx["exit_code"] == 0
