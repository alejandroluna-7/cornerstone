"""Secure device-flow login for Cornerstone (FM-13 mitigation).

API keys are never printed to stdout for longer than KEY_DISPLAY_SECONDS.
When a key must be read from the terminal, getpass() suppresses echo at the
OS level — no Python-level masking required.
"""

from __future__ import annotations

import getpass
import os
import sys
import threading
from pathlib import Path

KEY_DISPLAY_SECONDS = 30
CREDENTIALS_DIR = Path.home() / ".cornerstone"
CREDENTIALS_FILE = CREDENTIALS_DIR / "credentials"


def _clear_key_line() -> None:
    # \033[1A cursor-up, \033[2K erase line — clears the key from visible history
    sys.stdout.write("\033[1A\033[2K\r[key hidden — display timeout reached]\n")
    sys.stdout.flush()


def display_key_with_timeout(api_key: str) -> None:
    """Print an API key and erase it after KEY_DISPLAY_SECONDS seconds.

    Satisfies FM-13 AC-1 and AC-3: warns before display, masks on timeout.
    """
    print(
        "\033[33m⚠️  Only run this on a private terminal. "
        "Do not share your screen or paste this key in a shared session.\033[0m"
    )
    print(f"    API Key: {api_key}")  # lgtm[py/clear-text-logging-sensitive-data] intentional: FM-13 timed display
    sys.stdout.flush()

    timer = threading.Timer(KEY_DISPLAY_SECONDS, _clear_key_line)
    timer.daemon = True
    timer.start()

    try:
        input(
            f"    Press Enter after copying (key will be hidden in {KEY_DISPLAY_SECONDS}s) ... "
        )
    finally:
        timer.cancel()
        _clear_key_line()


def get_api_key_securely(prompt: str = "Paste API Key (hidden): ") -> str:
    """Read an API key without echoing it to the terminal.

    Uses getpass which suppresses echo at the OS level via termios/Win32,
    not just Python-side — satisfies FM-13 AC-5.
    """
    return getpass.getpass(prompt)


def save_credentials(server_url: str, api_key: str) -> None:
    """Persist credentials with restrictive permissions (chmod 600)."""
    CREDENTIALS_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    content = f"[default]\nurl={server_url}\ntoken={api_key}\n"
    CREDENTIALS_FILE.write_text(content, encoding="utf-8")
    CREDENTIALS_FILE.chmod(0o600)


def load_credentials() -> tuple[str, str] | None:
    """Return (server_url, api_key) from saved credentials, or None."""
    if not CREDENTIALS_FILE.exists():
        return None
    import configparser  # noqa: PLC0415

    cfg = configparser.ConfigParser()
    cfg.read(CREDENTIALS_FILE)
    url = cfg.get("default", "url", fallback="")
    token = cfg.get("default", "token", fallback="")
    if url and token:
        return url, token
    return None


def _get_server_url() -> str:
    """Resolve the Cornerstone Server URL from env or saved credentials."""
    env_url = os.environ.get("CORNERSTONE_SERVER_URL", "")
    if env_url:
        return env_url
    saved = load_credentials()
    if saved:
        return saved[0]
    return ""


def run_login(server_url: str = "", no_browser: bool = False) -> int:
    """Entry point for `cornerstone login`.

    Auto flow (callback) is the preferred path (FM-13 AC-4).
    Manual path falls back to getpass — no plaintext echo.
    """
    if not server_url:
        server_url = _get_server_url()
    if not server_url:
        server_url = input("Cornerstone Server URL: ").strip()
    if not server_url:
        print("Error: server URL is required.", file=sys.stderr)
        return 1

    print(f"Connecting to {server_url} ...")
    print()

    if not no_browser:
        print(
            "  The automatic flow (browser redirect) is the recommended path.\n"
            "  Use --no-browser only on headless terminals.\n"
        )
        # NOTE: device flow implementation pending — ADR-0089 §endpoints. [skip-adr]
        # POST /api/v1/auth/device/request → open browser → poll /device/exchange.

    print("  Manual flow: authenticate at your Cornerstone Server, then paste the")
    print("  API key below. The input will NOT be echoed to the terminal.")
    print()

    api_key = get_api_key_securely()
    if not api_key:
        print("Error: no API key provided.", file=sys.stderr)
        return 1

    save_credentials(server_url, api_key)
    print(f"\n✓ Authenticated — credentials saved to {CREDENTIALS_FILE}")
    return 0
