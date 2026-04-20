"""BDD step definitions for tests/features/emit_ci_event.feature."""

import json
from unittest.mock import MagicMock, patch

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.runtime.emit import emit_ci_event

scenarios("../features/emit_ci_event.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx():
    """Mutable context shared across steps in a scenario."""
    return {
        "telemetry_url": "",
        "urlopen_call_count": 0,
        "posted_body": None,
        "exception_raised": False,
    }


# ---------------------------------------------------------------------------
# Given steps
# ---------------------------------------------------------------------------


@given("no AGENTIC_TELEMETRY_URL is configured")
def no_telemetry_url(ctx):
    ctx["telemetry_url"] = ""


@given("AGENTIC_TELEMETRY_URL is set to a mock endpoint")
def mock_telemetry_url(ctx):
    ctx["telemetry_url"] = "http://mock-telemetry.test"


@given("AGENTIC_TELEMETRY_URL is set to an unreachable endpoint")
def unreachable_telemetry_url(ctx):
    ctx["telemetry_url"] = "http://localhost:1"


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("I call emit_ci_event with all gates passing")
def call_emit_all_pass(ctx):
    with patch("urllib.request.urlopen") as mock_open:
        ctx["urlopen_mock"] = mock_open
        emit_ci_event(
            adr_gate_passed=True,
            tests_passed=True,
            lint_passed=True,
            telemetry_url=ctx["telemetry_url"],
        )
        ctx["urlopen_call_count"] = mock_open.call_count


@when("I call emit_ci_event with adr_gate_passed=True and tests_passed=True")
def call_emit_with_payload(ctx):
    mock_response = MagicMock()
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response) as mock_open:
        emit_ci_event(
            adr_gate_passed=True,
            tests_passed=True,
            telemetry_url=ctx["telemetry_url"],
        )
        ctx["urlopen_call_count"] = mock_open.call_count
        if mock_open.call_args:
            request = mock_open.call_args[0][0]
            ctx["request_url"] = request.full_url
            ctx["posted_body"] = json.loads(request.data.decode("utf-8"))


@when("I call emit_ci_event")
def call_emit_basic(ctx):
    try:
        with patch("urllib.request.urlopen", side_effect=OSError("unreachable")):
            emit_ci_event(
                adr_gate_passed=False,
                telemetry_url=ctx["telemetry_url"],
            )
    except Exception:  # pylint: disable=broad-exception-caught
        ctx["exception_raised"] = True


@when("I call emit_ci_event with adr_gate_passed=True")
def call_emit_with_adr(ctx):
    mock_response = MagicMock()
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response) as mock_open:
        emit_ci_event(
            adr_gate_passed=True,
            telemetry_url=ctx["telemetry_url"],
        )
        if mock_open.call_args:
            request = mock_open.call_args[0][0]
            ctx["posted_body"] = json.loads(request.data.decode("utf-8"))


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("no HTTP request should be fired")
def no_http_request(ctx):
    assert ctx["urlopen_call_count"] == 0, "Expected no HTTP call when URL is empty"


@then("an HTTP POST should be made to the /v1/events endpoint")
def http_post_fired(ctx):
    assert ctx["urlopen_call_count"] == 1
    assert "/v1/events" in ctx["request_url"]


@then("no exception should propagate to the caller")
def no_exception(ctx):
    assert not ctx["exception_raised"], "emit_ci_event raised an exception"


@then('the posted JSON should contain "event_type": "ci.run"')
def json_has_event_type(ctx):
    assert ctx["posted_body"] is not None
    assert ctx["posted_body"]["event_type"] == "ci.run"


@then('the posted JSON should contain a "payload" object')
def json_has_payload(ctx):
    assert "payload" in ctx["posted_body"]
    assert isinstance(ctx["posted_body"]["payload"], dict)


@then('the posted JSON should contain a "timestamp" field')
def json_has_timestamp(ctx):
    assert "timestamp" in ctx["posted_body"]
