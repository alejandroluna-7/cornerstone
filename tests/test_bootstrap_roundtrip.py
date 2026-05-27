"""Bootstrap roundtrip tests — verifies the L0 onboarding flow against a mocked Lodge.

Closes FM-01 / issue #334. Each test exercises a discrete step of the flow so
a regression in any one step fails fast with a clear error.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _FakeHTTPResponse:
    """Minimal urllib response mock."""

    def __init__(self, status: int = 200, body: bytes = b"{}"):
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class _FakeHttpPort:
    """Fake HttpPort that captures calls and returns a configurable status."""

    def __init__(self, status: int = 200):
        self.calls: list[tuple] = []
        self._status = status

    def post_json(self, url: str, payload: dict, timeout: int = 5) -> int:
        self.calls.append((url, payload))
        return self._status


# ---------------------------------------------------------------------------
# Doctor: Lodge reachability check
# ---------------------------------------------------------------------------


@pytest.fixture()
def isolated_home(tmp_path, monkeypatch):
    """Redirect HOME so ~/.cornerstone doesn't leak between tests."""
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


def test_doctor_server_reachable(isolated_home):
    """Doctor reports OK when /v1/healthz returns 200."""
    from cornerstone.domain.doctor import _check_server_reachability

    with patch.dict("os.environ", {"CORNERSTONE_SERVER_URL": "http://lodge.example.com"}):
        resp = _FakeHTTPResponse(200)
        with patch("urllib.request.urlopen", return_value=resp):
            assert _check_server_reachability(isolated_home) is True


def test_doctor_server_unreachable(isolated_home):
    """Doctor returns False when server is configured but not reachable."""
    from cornerstone.domain.doctor import _check_server_reachability

    with patch.dict("os.environ", {"CORNERSTONE_SERVER_URL": "http://lodge.example.com"}):
        with patch("urllib.request.urlopen", side_effect=OSError("Connection refused")):
            assert _check_server_reachability(isolated_home) is False


def test_doctor_server_not_configured_is_advisory(isolated_home):
    """Doctor is advisory-only when no server URL is configured (returns True)."""
    from cornerstone.domain.doctor import _check_server_reachability

    with patch.dict("os.environ", {}, clear=True):
        with patch("cornerstone.domain.login.load_credentials", return_value=None):
            assert _check_server_reachability(isolated_home) is True


def test_doctor_reads_url_from_credentials(isolated_home):
    """Doctor resolves the Lodge URL from ~/.cornerstone/credentials when env is unset."""
    from cornerstone.domain.doctor import _check_server_reachability

    saved_creds = ("http://lodge.internal:8000", "tok-abc")

    with patch.dict("os.environ", {}, clear=True):
        with patch("cornerstone.domain.login.load_credentials", return_value=saved_creds):
            resp = _FakeHTTPResponse(200)
            with patch("urllib.request.urlopen", return_value=resp) as mock_open:
                assert _check_server_reachability(isolated_home) is True
                url_called = mock_open.call_args[0][0]
                assert "lodge.internal:8000" in url_called
                assert url_called.endswith("/v1/healthz")


# ---------------------------------------------------------------------------
# Project registration with Lodge (scaffold.py integration)
# ---------------------------------------------------------------------------


@pytest.fixture()
def project_dir(tmp_path):
    """Minimal project directory with .cornerstone marker for Lodge tests."""
    import json as _json
    cs = tmp_path / ".cornerstone"
    cs.write_text(
        _json.dumps({"cookiecutter_vars": {"project_slug": "my-proj", "github_username": "testorg"}}),
        encoding="utf-8",
    )
    return tmp_path


def test_gitops_registers_project_with_lodge(project_dir, monkeypatch):
    """_run_gitops_and_lodge calls POST /api/v1/projects when LODGE_API_KEY is set."""
    from cornerstone.domain.scaffold import _run_gitops_and_lodge

    monkeypatch.setenv("LODGE_URL", "http://lodge.example.com")
    monkeypatch.setenv("LODGE_API_KEY", "test-api-key")

    fake_http = _FakeHttpPort(status=200)
    fake_git = MagicMock()
    fake_gh = MagicMock()
    fake_git.config_get.return_value = "test"

    _run_gitops_and_lodge(
        output_path=project_dir,
        starter="base",
        git_port=fake_git,
        gh_port=fake_gh,
        http_port=fake_http,
    )

    assert len(fake_http.calls) == 1
    url, payload = fake_http.calls[0]
    assert "lodge.example.com" in url  # lgtm[py/incomplete-url-substring-sanitization]
    assert "/api/v1/projects" in url
    assert payload["starter"] == "base"
    assert payload["slug"] == "my-proj"


def test_gitops_skips_lodge_when_no_api_key(project_dir, monkeypatch):
    """_run_gitops_and_lodge skips Lodge when LODGE_API_KEY is absent."""
    from cornerstone.domain.scaffold import _run_gitops_and_lodge

    monkeypatch.setenv("LODGE_URL", "http://lodge.example.com")
    monkeypatch.delenv("LODGE_API_KEY", raising=False)

    fake_http = _FakeHttpPort(status=200)
    fake_git = MagicMock()
    fake_gh = MagicMock()
    fake_git.config_get.return_value = "test"

    _run_gitops_and_lodge(
        output_path=project_dir,
        starter="base",
        git_port=fake_git,
        gh_port=fake_gh,
        http_port=fake_http,
    )

    assert fake_http.calls == [], "Lodge must not be called without LODGE_API_KEY"
