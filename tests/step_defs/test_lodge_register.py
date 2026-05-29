"""BDD step definitions for tests/features/lodge_register.feature (ADR-0112)."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.domain.register import register_project

scenarios("../features/lodge_register.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx(tmp_path):
    return {
        "project_dir": tmp_path,
        "exit_code": None,
        "stdout": "",
        "stderr": "",
        "captured_payload": None,
        "lodge_status": 201,
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given('a Cornerstone project at a temp directory with starter "api"')
def cornerstone_project_api(ctx):
    marker = {"starter": "api", "cornerstone_version": "0.73.3"}
    (ctx["project_dir"] / ".cornerstone").write_text(json.dumps(marker))


@given('a Cornerstone project at a temp directory with starter "mcp"')
def cornerstone_project_mcp(ctx):
    marker = {"starter": "mcp", "cornerstone_version": "0.73.3"}
    (ctx["project_dir"] / ".cornerstone").write_text(json.dumps(marker))


@given("a Lodge server is configured with a valid token")
def lodge_server_configured(ctx):
    ctx["server_url"] = "https://lodge.example.com"
    ctx["api_key"] = "test-token-abc"


@given('the project directory is named "my-service"')
def project_named_my_service(ctx):
    # rename tmp dir is complex; instead override slug via path name mock
    ctx["slug_override"] = None
    ctx["dir_name"] = "my-service"


@given("no Lodge credentials are saved")
def no_credentials(ctx):
    ctx["server_url"] = None
    ctx["api_key"] = None


@given("the Lodge server returns 200 for already-registered projects")
def lodge_returns_200(ctx):
    ctx["lodge_status"] = 200


@given("the Lodge server returns 422 for the registration request")
def lodge_returns_422(ctx):
    ctx["lodge_status"] = 422


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


def _run_register(ctx, slug=None, github_repo=None):
    """Execute register_project with mocked I/O, capture stdout/stderr."""
    lodge_status = ctx.get("lodge_status", 201)
    server_url = ctx.get("server_url")
    api_key = ctx.get("api_key")
    dir_name = ctx.get("dir_name", "my-service")

    # Create a fake project dir with the expected name by using a subdirectory
    project_dir = ctx["project_dir"] / dir_name
    project_dir.mkdir(exist_ok=True)
    # Copy .cornerstone if present in ctx["project_dir"]
    src_marker = ctx["project_dir"] / ".cornerstone"
    if src_marker.exists():
        (project_dir / ".cornerstone").write_text(src_marker.read_text())

    captured = {}

    def fake_post(srv_url, key, s, starter, gh_repo):
        captured["slug"] = s
        captured["github_repo"] = gh_repo
        body = {"slug": s, "starter": starter}
        return lodge_status, body

    ctx["captured_payload"] = captured

    import io

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()

    creds = (server_url, api_key) if (server_url and api_key) else None

    with (
        patch("cornerstone.domain.register.load_credentials", return_value=creds),
        patch("cornerstone.domain.register._post_project", side_effect=fake_post),
        patch("cornerstone.domain.register._get_github_repo", return_value="org/repo"),
        patch("sys.stdout", stdout_buf),
        patch("sys.stderr", stderr_buf),
    ):
        ctx["exit_code"] = register_project(
            path=project_dir,
            slug=slug,
            github_repo=github_repo,
        )

    ctx["stdout"] = stdout_buf.getvalue()
    ctx["stderr"] = stderr_buf.getvalue()


@when("I run cornerstone register")
def run_register(ctx):
    _run_register(ctx)


@when('I run cornerstone register with slug "custom-slug"')
def run_register_with_slug(ctx):
    _run_register(ctx, slug="custom-slug")


@when('I run cornerstone register with github_repo "org/override-repo"')
def run_register_with_repo(ctx):
    _run_register(ctx, github_repo="org/override-repo")


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("the command should exit with code 0")
def exit_code_0(ctx):
    assert ctx["exit_code"] == 0, (
        f"Expected exit 0, got {ctx['exit_code']}. "
        f"stdout={ctx['stdout']!r} stderr={ctx['stderr']!r}"
    )


@then("the command should exit with code 1")
def exit_code_1(ctx):
    assert ctx["exit_code"] == 1, (
        f"Expected exit 1, got {ctx['exit_code']}. "
        f"stdout={ctx['stdout']!r} stderr={ctx['stderr']!r}"
    )


@then('the output should contain "Registered: my-service"')
def output_registered(ctx):
    combined = ctx["stdout"] + ctx["stderr"]
    assert "Registered: my-service" in combined, f"Output: {combined!r}"


@then('the output should contain "Already registered: my-service"')
def output_already_registered(ctx):
    combined = ctx["stdout"] + ctx["stderr"]
    assert "Already registered: my-service" in combined, f"Output: {combined!r}"


@then('the output should contain "cornerstone login"')
def output_login_hint(ctx):
    combined = ctx["stdout"] + ctx["stderr"]
    assert "cornerstone login" in combined, f"Output: {combined!r}"


@then('the output should contain "422"')
def output_422(ctx):
    combined = ctx["stdout"] + ctx["stderr"]
    assert "422" in combined, f"Output: {combined!r}"


@then('the payload slug should be "custom-slug"')
def payload_slug_custom(ctx):
    assert ctx["captured_payload"].get("slug") == "custom-slug"


@then('the payload github_repo should be "org/override-repo"')
def payload_github_repo_override(ctx):
    assert ctx["captured_payload"].get("github_repo") == "org/override-repo"
