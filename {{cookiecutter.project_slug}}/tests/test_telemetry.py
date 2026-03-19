"""
Unit tests for .telemetry SDK.

Run with: pytest tests/test_telemetry.py -v
No network calls are made — urllib.request.urlopen is mocked.
"""

from __future__ import annotations

import importlib
import sys
from unittest.mock import MagicMock, call, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _reload_client(env: dict) -> object:
    """Reload .telemetry.client with a specific environment."""
    with patch.dict("os.environ", env, clear=True):
        import importlib
        if ".telemetry.client" in sys.modules:
            del sys.modules[".telemetry.client"]
        if ".telemetry" in sys.modules:
            del sys.modules[".telemetry"]
        from .telemetry import client
        return client


# ---------------------------------------------------------------------------
# Test 1: no-op when env var absent
# ---------------------------------------------------------------------------

def test_no_op_when_env_var_absent():
    with patch.dict("os.environ", {}, clear=True):
        # Remove the var if present
        import os
        os.environ.pop("AGENTIC_TELEMETRY_URL", None)

        from .telemetry.client import is_telemetry_enabled, send_event

        assert not is_telemetry_enabled()

        with patch("urllib.request.urlopen") as mock_open:
            send_event({"event_type": "skill.invoked", "project_slug": "test"})
            # Give the background thread a moment (it shouldn't start at all)
            import time; time.sleep(0.05)
            mock_open.assert_not_called()


# ---------------------------------------------------------------------------
# Test 2: sends event when env var is set
# ---------------------------------------------------------------------------

def test_sends_when_env_var_set():
    import os
    import time

    os.environ["AGENTIC_TELEMETRY_URL"] = "http://localhost:9999"
    try:
        from .telemetry.client import send_event

        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_response) as mock_open:
            send_event({
                "event_type": "skill.invoked",
                "project_slug": "my-project",
                "github_username": "myuser",
                "timestamp": "2026-03-17T00:00:00Z",
                "schema_version": "1.0",
                "payload": {},
            })
            time.sleep(0.1)  # wait for background thread

            assert mock_open.called
            req_arg = mock_open.call_args[0][0]
            assert req_arg.full_url == "http://localhost:9999/v1/events"
            assert req_arg.get_header("Content-type") == "application/json"
    finally:
        os.environ.pop("AGENTIC_TELEMETRY_URL", None)


# ---------------------------------------------------------------------------
# Test 3: swallows network errors
# ---------------------------------------------------------------------------

def test_swallows_network_errors():
    import os
    import time

    os.environ["AGENTIC_TELEMETRY_URL"] = "http://unreachable.invalid"
    try:
        from .telemetry.client import send_event

        with patch("urllib.request.urlopen", side_effect=ConnectionRefusedError("refused")):
            # Must not raise
            send_event({"event_type": "test", "project_slug": "p"})
            time.sleep(0.1)
            # No assertion needed — if it raises, the test fails
    finally:
        os.environ.pop("AGENTIC_TELEMETRY_URL", None)


# ---------------------------------------------------------------------------
# Test 4: cost estimation — Claude Sonnet
# ---------------------------------------------------------------------------

def test_cost_estimation_claude_sonnet():
    from .telemetry.cost_rates import estimate_cost

    # claude-sonnet-4-6: input=$3/M, output=$15/M
    cost = estimate_cost("claude-sonnet-4-6", input_tokens=1_000_000, output_tokens=1_000_000)
    assert cost == 18.0  # 3.00 + 15.00


def test_cost_estimation_precise():
    from .telemetry.cost_rates import estimate_cost

    # 1000 input + 500 output with claude-sonnet-4-6
    # = (1000 * 3.00 + 500 * 15.00) / 1_000_000
    # = (3000 + 7500) / 1_000_000
    # = 0.0000105
    cost = estimate_cost("claude-sonnet-4-6", input_tokens=1_000, output_tokens=500)
    assert cost == round((1_000 * 3.00 + 500 * 15.00) / 1_000_000, 8)


# ---------------------------------------------------------------------------
# Test 5: cost estimation — unknown model returns None
# ---------------------------------------------------------------------------

def test_cost_estimation_unknown_model():
    from .telemetry.cost_rates import estimate_cost

    assert estimate_cost("gpt-99-ultra", 100, 50) is None


# ---------------------------------------------------------------------------
# Test 6: @skill_span decorator emits event
# ---------------------------------------------------------------------------

def test_skill_span_decorator():
    import os
    import time

    os.environ["AGENTIC_TELEMETRY_URL"] = "http://localhost:9999"
    try:
        from .telemetry.decorators import skill_span

        events_sent: list[dict] = []

        with patch(".telemetry.client.send_event", side_effect=events_sent.append):
            @skill_span("test-skill", ".agents/skills/test/SKILL.md")
            def my_skill(model: str = "claude-sonnet-4-6", input_tokens: int = 100, output_tokens: int = 50):
                return "done"

            result = my_skill(model="claude-sonnet-4-6", input_tokens=100, output_tokens=50)

        assert result == "done"
        assert len(events_sent) == 1
        evt = events_sent[0]
        assert evt["event_type"] == "skill.invoked"
        assert evt["payload"]["skill_name"] == "test-skill"
        assert evt["payload"]["model"] == "claude-sonnet-4-6"
        assert evt["payload"]["input_tokens"] == 100
        assert evt["payload"]["output_tokens"] == 50
        assert evt["payload"]["estimated_cost_usd"] is not None
    finally:
        os.environ.pop("AGENTIC_TELEMETRY_URL", None)


# ---------------------------------------------------------------------------
# Test 7: @tool_span decorator emits event
# ---------------------------------------------------------------------------

def test_tool_span_decorator():
    import os

    os.environ["AGENTIC_TELEMETRY_URL"] = "http://localhost:9999"
    try:
        from .telemetry.decorators import tool_span

        events_sent: list[dict] = []

        with patch(".telemetry.client.send_event", side_effect=events_sent.append):
            @tool_span("sql_topology", "tools/software/discovery/sql_topology.py")
            def run_tool():
                return 42

            result = run_tool()

        assert result == 42
        assert len(events_sent) == 1
        evt = events_sent[0]
        assert evt["event_type"] == "tool.executed"
        assert evt["payload"]["tool_name"] == "sql_topology"
        assert evt["payload"]["exit_code"] == 0
    finally:
        os.environ.pop("AGENTIC_TELEMETRY_URL", None)


# ---------------------------------------------------------------------------
# Test 8: project.generated event schema validation
# ---------------------------------------------------------------------------

def test_project_generated_event_schema():
    from .telemetry.schema import ProjectGeneratedPayload, make_event

    payload = ProjectGeneratedPayload(
        python_version="3.11",
        template_version="1.0.0",
        cookiecutter_vars={"project_name": "My Project", "project_slug": "my-project"},
    )
    event = make_event("project.generated", "my-project", "myuser", payload)

    assert event["event_type"] == "project.generated"
    assert event["project_slug"] == "my-project"
    assert event["github_username"] == "myuser"
    assert event["schema_version"] == "1.0"
    assert "timestamp" in event
    assert event["payload"]["python_version"] == "3.11"
    assert event["payload"]["template_version"] == "1.0.0"
    assert isinstance(event["payload"]["cookiecutter_vars"], dict)
