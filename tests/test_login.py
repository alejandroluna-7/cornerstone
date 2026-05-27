"""Tests for cornerstone.domain.login (FM-13 secure credential handling)."""
from __future__ import annotations

import io
import os
from pathlib import Path
from unittest import mock

import pytest

from cornerstone.domain import login as login_mod
from cornerstone.domain.login import (
    _clear_key_line,
    _get_server_url,
    get_api_key_securely,
    load_credentials,
    save_credentials,
)


# ---------------------------------------------------------------------------
# _clear_key_line
# ---------------------------------------------------------------------------


def test_clear_key_line_writes_escape_sequences(capsys):
    _clear_key_line()
    out = capsys.readouterr().out
    assert "\033[1A\033[2K" in out
    assert "key hidden" in out


# ---------------------------------------------------------------------------
# get_api_key_securely
# ---------------------------------------------------------------------------


def test_get_api_key_securely_returns_getpass_value():
    with mock.patch("getpass.getpass", return_value="tok-abc123") as m:
        result = get_api_key_securely("Enter: ")
    m.assert_called_once_with("Enter: ")
    assert result == "tok-abc123"


def test_get_api_key_securely_default_prompt():
    with mock.patch("getpass.getpass", return_value="x") as m:
        get_api_key_securely()
    m.assert_called_once_with("Paste API Key (hidden): ")


# ---------------------------------------------------------------------------
# save_credentials / load_credentials round-trip
# ---------------------------------------------------------------------------


def test_save_and_load_credentials_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path / ".cornerstone")
    monkeypatch.setattr(
        login_mod, "CREDENTIALS_FILE", tmp_path / ".cornerstone" / "credentials"
    )

    save_credentials("https://lodge.example.com", "tok-xyz")

    creds_file = tmp_path / ".cornerstone" / "credentials"
    assert creds_file.exists()
    assert oct(creds_file.stat().st_mode)[-3:] == "600"

    result = load_credentials()
    assert result == ("https://lodge.example.com", "tok-xyz")


def test_load_credentials_returns_none_when_file_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "no_such_file")
    assert load_credentials() is None


def test_load_credentials_returns_none_for_empty_values(tmp_path, monkeypatch):
    creds = tmp_path / "credentials"
    creds.write_text("[default]\nurl=\ntoken=\n")
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", creds)
    assert load_credentials() is None


# ---------------------------------------------------------------------------
# _get_server_url
# ---------------------------------------------------------------------------


def test_get_server_url_prefers_env_var(monkeypatch):
    monkeypatch.setenv("CORNERSTONE_SERVER_URL", "https://env.example.com")
    assert _get_server_url() == "https://env.example.com"


def test_get_server_url_falls_back_to_saved_credentials(monkeypatch, tmp_path):
    monkeypatch.delenv("CORNERSTONE_SERVER_URL", raising=False)
    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path / ".cornerstone")
    monkeypatch.setattr(
        login_mod, "CREDENTIALS_FILE", tmp_path / ".cornerstone" / "credentials"
    )
    save_credentials("https://saved.example.com", "tok-saved")
    assert _get_server_url() == "https://saved.example.com"


def test_get_server_url_returns_empty_when_nothing_configured(monkeypatch, tmp_path):
    monkeypatch.delenv("CORNERSTONE_SERVER_URL", raising=False)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "no_creds")
    assert _get_server_url() == ""


# ---------------------------------------------------------------------------
# run_login
# ---------------------------------------------------------------------------


def test_run_login_returns_1_when_no_url(monkeypatch, tmp_path):
    monkeypatch.delenv("CORNERSTONE_SERVER_URL", raising=False)
    monkeypatch.setattr(login_mod, "CREDENTIALS_FILE", tmp_path / "no_creds")
    monkeypatch.setattr("builtins.input", lambda _: "")
    result = login_mod.run_login(server_url="")
    assert result == 1


def test_run_login_uses_provided_url(monkeypatch, tmp_path):
    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path / ".cornerstone")
    monkeypatch.setattr(
        login_mod, "CREDENTIALS_FILE", tmp_path / ".cornerstone" / "credentials"
    )
    with mock.patch("getpass.getpass", return_value="tok-test"):
        result = login_mod.run_login(server_url="https://lodge.test", no_browser=True)
    assert result == 0
    creds = load_credentials()
    assert creds == ("https://lodge.test", "tok-test")


def test_run_login_returns_1_when_no_api_key(monkeypatch, tmp_path):
    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path / ".cornerstone")
    monkeypatch.setattr(
        login_mod, "CREDENTIALS_FILE", tmp_path / ".cornerstone" / "credentials"
    )
    with mock.patch("getpass.getpass", return_value=""):
        result = login_mod.run_login(server_url="https://lodge.test", no_browser=True)
    assert result == 1


def test_run_login_with_browser_flow_prints_hint(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(login_mod, "CREDENTIALS_DIR", tmp_path / ".cornerstone")
    monkeypatch.setattr(
        login_mod, "CREDENTIALS_FILE", tmp_path / ".cornerstone" / "credentials"
    )
    with mock.patch("getpass.getpass", return_value="tok-browser"):
        login_mod.run_login(server_url="https://lodge.test", no_browser=False)
    out = capsys.readouterr().out
    assert "automatic flow" in out or "browser" in out
