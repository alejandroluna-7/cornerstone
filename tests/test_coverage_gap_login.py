"""Integration tests for cornerstone login — Device Activation Flow (ADR-0108).

Lodge HTTP calls are stubbed via respx/unittest.mock — no real server needed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FAKE_SERVER = "http://lodge.test"
FAKE_DEVICE_CODE = "aabbcc-device-code"
FAKE_USER_CODE = "WXCD-PQRS"
FAKE_VERIFY_URI = f"{FAKE_SERVER}/auth/activate"
FAKE_TOKEN = "lodge_api_key_abc123"
FAKE_EMAIL = "test@deacero.com"

DEVICE_RESPONSE = {
    "device_code": FAKE_DEVICE_CODE,
    "user_code": FAKE_USER_CODE,
    "verification_uri": FAKE_VERIFY_URI,
    "expires_in": 60,
    "interval": 0,  # 0 so tests don't actually sleep
}

TOKEN_PENDING = {"status": "pending"}
TOKEN_AUTHORIZED = {"token": FAKE_TOKEN, "email": FAKE_EMAIL}


def _mock_client(post_responses: list[dict], statuses: list[int] | None = None):
    """Return a context manager that stubs httpx.Client.post calls."""
    if statuses is None:
        statuses = [200] * len(post_responses)

    responses = list(zip(statuses, post_responses))
    call_count = {"n": 0}

    class _FakeResponse:
        def __init__(self, data, status):
            self._data = data
            self.status_code = status

        def raise_for_status(self):
            if self.status_code >= 400:
                raise httpx.HTTPStatusError(
                    "error", request=MagicMock(), response=MagicMock(status_code=self.status_code)
                )

        def json(self):
            return self._data

    class _FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, **kwargs):
            idx = call_count["n"]
            call_count["n"] += 1
            if idx < len(responses):
                status, data = responses[idx]
            else:
                status, data = 200, TOKEN_AUTHORIZED
            return _FakeResponse(data, status)

    return _FakeClient()


# ---------------------------------------------------------------------------
# _request_device_code
# ---------------------------------------------------------------------------


def test_request_device_code_calls_correct_endpoint():
    from cornerstone.domain.login import _request_device_code

    captured = {}

    class _Client:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, **kwargs):
            captured["url"] = url
            m = MagicMock()
            m.raise_for_status.return_value = None
            m.json.return_value = DEVICE_RESPONSE
            return m

    with patch("cornerstone.domain.login.httpx.Client", return_value=_Client()):
        result = _request_device_code(FAKE_SERVER)

    assert captured["url"].endswith("/api/v1/auth/device/request")
    assert result == DEVICE_RESPONSE


def test_request_device_code_raises_on_http_error():
    from cornerstone.domain.login import _request_device_code

    class _Client:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, **kwargs):
            raise httpx.ConnectError("unreachable")

    with patch("cornerstone.domain.login.httpx.Client", return_value=_Client()):
        with pytest.raises(httpx.ConnectError):
            _request_device_code(FAKE_SERVER)


# ---------------------------------------------------------------------------
# _poll_device_token
# ---------------------------------------------------------------------------


def test_poll_returns_token_on_authorized():
    from cornerstone.domain.login import _poll_device_token

    client = _mock_client([TOKEN_AUTHORIZED])
    with patch("cornerstone.domain.login.httpx.Client", return_value=client):
        with patch("cornerstone.domain.login.time.sleep"):
            result = _poll_device_token(FAKE_SERVER, FAKE_DEVICE_CODE, interval=0, expires_in=10)

    assert result is not None
    assert result["token"] == FAKE_TOKEN
    assert result["email"] == FAKE_EMAIL


def test_poll_skips_pending_then_returns_token():
    from cornerstone.domain.login import _poll_device_token

    client = _mock_client([TOKEN_PENDING, TOKEN_PENDING, TOKEN_AUTHORIZED])
    with patch("cornerstone.domain.login.httpx.Client", return_value=client):
        with patch("cornerstone.domain.login.time.sleep"):
            result = _poll_device_token(FAKE_SERVER, FAKE_DEVICE_CODE, interval=0, expires_in=30)

    assert result is not None
    assert result["token"] == FAKE_TOKEN


def test_poll_returns_none_on_400():
    from cornerstone.domain.login import _poll_device_token

    client = _mock_client([{"detail": "expired"}], statuses=[400])
    with patch("cornerstone.domain.login.httpx.Client", return_value=client):
        with patch("cornerstone.domain.login.time.sleep"):
            result = _poll_device_token(FAKE_SERVER, FAKE_DEVICE_CODE, interval=0, expires_in=5)

    assert result is None


def test_poll_returns_none_on_timeout():
    from cornerstone.domain.login import _poll_device_token
    import cornerstone.domain.login as login_mod

    original_monotonic = login_mod.time.monotonic
    call_count = {"n": 0}

    def _fake_monotonic():
        call_count["n"] += 1
        # First call sets the deadline, subsequent calls simulate time passing
        if call_count["n"] <= 1:
            return 0.0
        return 999.0  # way past deadline

    client = _mock_client([TOKEN_PENDING] * 10)
    with patch("cornerstone.domain.login.httpx.Client", return_value=client):
        with patch("cornerstone.domain.login.time.sleep"):
            with patch("cornerstone.domain.login.time.monotonic", side_effect=_fake_monotonic):
                result = _poll_device_token(
                    FAKE_SERVER, FAKE_DEVICE_CODE, interval=0, expires_in=1
                )

    assert result is None


# ---------------------------------------------------------------------------
# run_login (full flow)
# ---------------------------------------------------------------------------


def test_run_login_happy_path(tmp_path, monkeypatch):
    from cornerstone.domain.login import run_login
    import cornerstone.domain.login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")

    with patch("cornerstone.domain.login._request_device_code", return_value=DEVICE_RESPONSE):
        with patch(
            "cornerstone.domain.login._poll_device_token",
            return_value=TOKEN_AUTHORIZED,
        ):
            with patch("cornerstone.domain.login.webbrowser.open"):
                rc = run_login(server_url=FAKE_SERVER)

    assert rc == 0
    creds_file = tmp_path / "credentials"
    assert creds_file.exists()
    content = creds_file.read_text()
    assert FAKE_TOKEN in content
    assert FAKE_SERVER in content


def test_run_login_no_browser_skips_webbrowser(tmp_path, monkeypatch):
    from cornerstone.domain.login import run_login
    import cornerstone.domain.login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")

    open_called = {"called": False}

    def _fake_open(url):
        open_called["called"] = True

    with patch("cornerstone.domain.login._request_device_code", return_value=DEVICE_RESPONSE):
        with patch(
            "cornerstone.domain.login._poll_device_token",
            return_value=TOKEN_AUTHORIZED,
        ):
            with patch("cornerstone.domain.login.webbrowser.open", side_effect=_fake_open):
                rc = run_login(server_url=FAKE_SERVER, no_browser=True)

    assert rc == 0
    assert not open_called["called"]


def test_run_login_server_unreachable_returns_1():
    from cornerstone.domain.login import run_login

    with patch(
        "cornerstone.domain.login._request_device_code",
        side_effect=httpx.ConnectError("unreachable"),
    ):
        rc = run_login(server_url=FAKE_SERVER)

    assert rc == 1


def test_run_login_poll_timeout_returns_1(tmp_path, monkeypatch):
    from cornerstone.domain.login import run_login
    import cornerstone.domain.login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")

    with patch("cornerstone.domain.login._request_device_code", return_value=DEVICE_RESPONSE):
        with patch("cornerstone.domain.login._poll_device_token", return_value=None):
            with patch("cornerstone.domain.login.webbrowser.open"):
                rc = run_login(server_url=FAKE_SERVER)

    assert rc == 1


def test_run_login_empty_server_url_returns_1():
    from cornerstone.domain.login import run_login

    with patch("cornerstone.domain.login._get_server_url", return_value=""):
        with patch("builtins.input", return_value=""):
            rc = run_login(server_url="")

    assert rc == 1


def test_run_login_uses_env_url(tmp_path, monkeypatch):
    from cornerstone.domain.login import run_login
    import cornerstone.domain.login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")
    monkeypatch.setenv("CORNERSTONE_SERVER_URL", FAKE_SERVER)

    with patch("cornerstone.domain.login._request_device_code", return_value=DEVICE_RESPONSE):
        with patch(
            "cornerstone.domain.login._poll_device_token",
            return_value=TOKEN_AUTHORIZED,
        ):
            with patch("cornerstone.domain.login.webbrowser.open"):
                rc = run_login()

    assert rc == 0


# ---------------------------------------------------------------------------
# save_credentials / load_credentials
# ---------------------------------------------------------------------------


def test_save_and_load_credentials(tmp_path, monkeypatch):
    from cornerstone.domain import login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")

    login_mod.save_credentials(FAKE_SERVER, FAKE_TOKEN)
    result = login_mod.load_credentials()

    assert result is not None
    assert result == (FAKE_SERVER, FAKE_TOKEN)


def test_load_credentials_returns_none_when_missing(tmp_path, monkeypatch):
    from cornerstone.domain import login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "no_such_file")
    assert login_mod.load_credentials() is None


# ---------------------------------------------------------------------------
# CLI integration — `cornerstone login` dispatch
# ---------------------------------------------------------------------------


def test_cli_login_dispatches_to_run_login(tmp_path, monkeypatch):
    from cornerstone.cli import main
    import cornerstone.domain.login as login_mod

    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "credentials")

    with patch("cornerstone.domain.login._request_device_code", return_value=DEVICE_RESPONSE):
        with patch(
            "cornerstone.domain.login._poll_device_token",
            return_value=TOKEN_AUTHORIZED,
        ):
            with patch("cornerstone.domain.login.webbrowser.open"):
                with pytest.raises(SystemExit) as exc:
                    main(["login", "--server-url", FAKE_SERVER, "--no-browser"])

    assert exc.value.code == 0
