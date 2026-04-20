"""Tests for cornerstone.runtime.emit (Phase 5 absorption from tools/emit_ci_event.py)."""

from unittest.mock import MagicMock, patch

import pytest

from cornerstone.runtime.emit import _str_to_bool, emit_ci_event


# ---------------------------------------------------------------------------
# _str_to_bool
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["true", "True", "TRUE", "1", "yes"])
def test_str_to_bool_truthy(value):
    assert _str_to_bool(value) is True


@pytest.mark.parametrize("value", ["false", "False", "0", "no", ""])
def test_str_to_bool_falsy(value):
    assert _str_to_bool(value) is False


# ---------------------------------------------------------------------------
# emit_ci_event — no-op when no URL configured
# ---------------------------------------------------------------------------


def test_emit_ci_event_silent_when_no_url(monkeypatch):
    monkeypatch.setattr("cornerstone.runtime.emit._TELEMETRY_URL", "")
    with patch("urllib.request.urlopen") as mock_open:
        emit_ci_event(adr_gate_passed=True, telemetry_url="")
    mock_open.assert_not_called()


# ---------------------------------------------------------------------------
# emit_ci_event — fires request when URL is set
# ---------------------------------------------------------------------------


def test_emit_ci_event_fires_request():
    mock_response = MagicMock()
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response) as mock_open:
        emit_ci_event(
            adr_gate_passed=True,
            tests_passed=True,
            lint_passed=True,
            telemetry_url="http://localhost:9999",
        )
    mock_open.assert_called_once()
    call_args = mock_open.call_args
    request = call_args[0][0]
    assert "/v1/events" in request.full_url


def test_emit_ci_event_survives_network_error():
    """emit_ci_event must not raise even if the network call fails."""
    with patch("urllib.request.urlopen", side_effect=OSError("unreachable")):
        emit_ci_event(
            adr_gate_passed=False,
            telemetry_url="http://localhost:1",
        )  # should not raise


# ---------------------------------------------------------------------------
# main() — CLI entrypoint
# ---------------------------------------------------------------------------


def test_main_exits_zero(monkeypatch):
    """main() should call emit_ci_event and exit 0."""
    from cornerstone.runtime.emit import main
    import pytest

    with patch("cornerstone.runtime.emit.emit_ci_event") as mock_emit:
        with pytest.raises(SystemExit) as exc_info:
            main(
                [
                    "--adr-gate-passed",
                    "true",
                    "--tests-passed",
                    "true",
                    "--lint-passed",
                    "false",
                    "--run-id",
                    "123",
                    "--ref",
                    "refs/heads/main",
                    "--commit-sha",
                    "abc123",
                    "--duration-ms",
                    "1000",
                    "--workflow",
                    "CI",
                ]
            )
    assert exc_info.value.code == 0
    mock_emit.assert_called_once()


def test_main_defaults(monkeypatch):
    """main() works with all defaults."""
    from cornerstone.runtime.emit import main
    import pytest

    with patch("cornerstone.runtime.emit.emit_ci_event"):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code == 0
