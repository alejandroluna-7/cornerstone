"""
BDD step definitions for tests/features/cornerstone_status.feature
"""

import io
import json
import os
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.runtime.status import check_status

# Load all scenarios from the feature file.
scenarios("../features/cornerstone_status.feature")


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def run_context(tmp_path):
    """Mutable context dict shared across all steps in a single scenario.

    Defaults represent a fully healthy environment so that individual `Given`
    steps only need to override the aspect under test.
    """
    return {
        "base_dir": str(tmp_path),
        "obs_status": 200,  # HTTP status the mock observability server returns
        "gh_auth_ok": True,  # whether `gh auth status` exits 0
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given("a valid `.env` file with telemetry and API keys configured")
def valid_env_file(run_context):
    base = Path(run_context["base_dir"])
    (base / ".env").write_text(
        "AGENTIC_TELEMETRY_URL=http://telemetry.example.com\nSQUIT_API_KEY=test123\n"
    )


@given("an active authenticated sessions in the `gh` CLI")
def active_gh_auth(run_context):
    run_context["gh_auth_ok"] = True


@given("the observability service at `$AGENTIC_TELEMETRY_URL` returns 200 OK")
def obs_service_ok(run_context):
    run_context["obs_status"] = 200


@given("the `.agents/.last_sync` file is up to date")
def last_sync_fresh(run_context):
    agents_dir = Path(run_context["base_dir"]) / ".agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    (agents_dir / ".last_sync").touch()


@given(
    "the observability service at `$AGENTIC_TELEMETRY_URL` is unreachable or returns 500"
)
def obs_service_down(run_context):
    run_context["obs_status"] = 500


@given("all checks are passing")
def all_checks_passing(run_context):
    base = Path(run_context["base_dir"])
    (base / ".env").write_text(
        "AGENTIC_TELEMETRY_URL=http://telemetry.example.com\nSQUIT_API_KEY=test123\n"
    )
    agents_dir = base / ".agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    (agents_dir / ".last_sync").touch()
    run_context["obs_status"] = 200
    run_context["gh_auth_ok"] = True


@given("the `.agents/.last_sync` file is older than 24 hours")
def last_sync_stale(run_context):
    agents_dir = Path(run_context["base_dir"]) / ".agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    sync_file = agents_dir / ".last_sync"
    sync_file.touch()
    # Back-date the file mtime by 25 hours.
    stale_ts = (datetime.now() - timedelta(hours=25)).timestamp()
    os.utime(sync_file, (stale_ts, stale_ts))


@given("the `.env` file is missing the `AGENTIC_TELEMETRY_URL` variable")
def env_missing_required_key(run_context):
    base = Path(run_context["base_dir"])
    # Write .env with the API key but without the telemetry URL.
    (base / ".env").write_text("SQUIT_API_KEY=test123\n")


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


def _invoke_check_status(run_context, *, json_output: bool) -> None:
    """Run check_status with mocked externals and capture stdout + exit code."""
    base_dir = run_context["base_dir"]
    obs_status = run_context["obs_status"]
    gh_auth_ok = run_context["gh_auth_ok"]

    # --- mock: urllib.request.urlopen ---
    def mock_urlopen(url, timeout=None):
        if obs_status == 200:
            resp = MagicMock()
            resp.__enter__ = lambda s: s
            resp.__exit__ = MagicMock(return_value=False)
            resp.status = 200
            return resp
        raise urllib.error.URLError("Connection refused")

    # --- mock: subprocess.run (for `gh auth status`) ---
    mock_proc = MagicMock()
    mock_proc.returncode = 0 if gh_auth_ok else 1

    captured = io.StringIO()

    with (
        patch("urllib.request.urlopen", side_effect=mock_urlopen),
        patch("subprocess.run", return_value=mock_proc),
        patch.dict(os.environ, {"AGENTIC_TELEMETRY_URL": "http://mock-telemetry.test"}),
        redirect_stdout(captured),
    ):
        exit_code = check_status(json_output=json_output, base_dir=base_dir)

    run_context["exit_code"] = exit_code
    run_context["output"] = captured.getvalue()


@when("I run `cornerstone status`")
def run_cornerstone_status(run_context):
    _invoke_check_status(run_context, json_output=False)


@when("I run `cornerstone status --json`")
def run_cornerstone_status_json(run_context):
    _invoke_check_status(run_context, json_output=True)


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("the exit code should be 0")
def exit_code_zero(run_context):
    assert run_context["exit_code"] == 0, (
        f"Expected exit code 0, got {run_context['exit_code']}.\n"
        f"Output:\n{run_context['output']}"
    )


@then("the exit code should be 1")
def exit_code_one(run_context):
    assert run_context["exit_code"] == 1, (
        f"Expected exit code 1, got {run_context['exit_code']}.\n"
        f"Output:\n{run_context['output']}"
    )


@then('the output should contain "✓ Observability Service"')
def output_obs_ok(run_context):
    assert "✓ Observability Service" in run_context["output"]


@then('the output should contain "✓ GitHub Auth"')
def output_gh_ok(run_context):
    assert "✓ GitHub Auth" in run_context["output"]


@then('the output should contain "✓ Agent Skills Sync"')
def output_sync_ok(run_context):
    assert "✓ Agent Skills Sync" in run_context["output"]


@then('the output should contain "✗ Observability Service"')
def output_obs_fail(run_context):
    assert "✗ Observability Service" in run_context["output"]


@then('the output should contain "✗ Agent Skills Sync"')
def output_sync_fail(run_context):
    assert "✗ Agent Skills Sync" in run_context["output"]


@then('the output should contain "✗ Environment"')
def output_env_fail(run_context):
    assert "✗ Environment" in run_context["output"]


@then('the output should be valid JSON containing a "status": "healthy" field')
def output_json_healthy(run_context):
    try:
        data = json.loads(run_context["output"])
    except json.JSONDecodeError as exc:
        pytest.fail(
            f"Output is not valid JSON: {exc}\nOutput:\n{run_context['output']}"
        )
    assert data.get("status") == "healthy", (
        f"Expected status 'healthy', got {data.get('status')!r}"
    )
