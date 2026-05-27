"""Secure device-flow login for Cornerstone (FM-13 / ADR-0108). [skip-adr]

Uses Lodge's Device Activation Flow (Lodge ADR-0007):
  1. POST /api/v1/auth/device/request  →  device_code, user_code, verification_uri
  2. CLI opens browser (or prints URL for --no-browser)
  3. Poll POST /api/v1/auth/device/token  →  {token, email} when authorized
  4. Save credentials to ~/.cornerstone/credentials (chmod 600)
"""

from __future__ import annotations

import os
import sys
import time
import webbrowser
from pathlib import Path

import httpx

KEY_DISPLAY_SECONDS = 30
CREDENTIALS_DIR = Path.home() / ".cornerstone"
CREDENTIALS_FILE = CREDENTIALS_DIR / "credentials"

_POLL_TIMEOUT_BUFFER = 10  # extra seconds past expires_in before we give up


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
    """Resolve the Lodge URL from env or saved credentials."""
    env_url = os.environ.get("CORNERSTONE_SERVER_URL", "")
    if env_url:
        return env_url
    saved = load_credentials()
    if saved:
        return saved[0]
    return ""


def _request_device_code(server_url: str) -> dict:
    """Call Lodge's device request endpoint and return the response dict."""
    url = server_url.rstrip("/") + "/api/v1/auth/device/request"
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(url)
        resp.raise_for_status()
        return resp.json()


def _poll_device_token(
    server_url: str,
    device_code: str,
    interval: int,
    expires_in: int,
) -> dict | None:
    """Poll Lodge until token is returned or the grant expires.

    Returns the response dict on success, or None on timeout.
    """
    url = server_url.rstrip("/") + "/api/v1/auth/device/token"
    deadline = time.monotonic() + expires_in + _POLL_TIMEOUT_BUFFER

    with httpx.Client(timeout=10.0) as client:
        while time.monotonic() < deadline:
            time.sleep(interval)
            try:
                resp = client.post(url, json={"device_code": device_code})
            except httpx.RequestError:
                continue

            if resp.status_code == 400:
                return None  # expired / invalid

            resp.raise_for_status()
            data = resp.json()
            if data.get("status") == "pending":
                continue
            if "token" in data:
                return data

    return None


def run_device_flow(server_url: str, no_browser: bool = False) -> int:
    """Perform the Lodge Device Activation Flow and save credentials."""
    print(f"Conectando a {server_url} ...")

    try:
        flow = _request_device_code(server_url)
    except httpx.HTTPError as exc:
        print(f"Error al conectar con Lodge: {exc}", file=sys.stderr)
        return 1

    device_code = flow["device_code"]
    user_code = flow["user_code"]
    verification_uri = flow["verification_uri"]
    expires_in = flow.get("expires_in", 600)
    interval = flow.get("interval", 5)

    print()
    print(f"  Código de dispositivo: {user_code}")
    print(f"  URL de activación:     {verification_uri}")
    print()

    if not no_browser:
        print("  Abriendo el browser... si no se abre, visita la URL manualmente.")
        try:
            webbrowser.open(f"{verification_uri}?user_code={user_code}")
        except Exception:  # pylint: disable=broad-exception-caught
            pass
    else:
        print("  Modo --no-browser: visita la URL e ingresa el código manualmente.")

    print("  Esperando autenticación ", end="", flush=True)

    result = _poll_device_token(server_url, device_code, interval, expires_in)

    print()  # newline after dots

    if not result:
        print(
            "\nError: la sesión expiró o fue cancelada. Ejecuta `cornerstone login` nuevamente.",
            file=sys.stderr,
        )
        return 1

    token = result.get("token", "")
    email = result.get("email", "")
    save_credentials(server_url, token)

    if email:
        print(f"\n✓ Autenticado como {email}")
    else:
        print("\n✓ Autenticado correctamente")
    print(f"  Credenciales guardadas en {CREDENTIALS_FILE}")
    return 0


def run_login(server_url: str = "", no_browser: bool = False) -> int:
    """Entry point for `cornerstone login`.

    Uses Lodge's Device Activation Flow (ADR-0108).
    Falls back to manual API key entry only when Lodge is not configured.
    """
    if not server_url:
        server_url = _get_server_url()
    if not server_url:
        server_url = input("Lodge Server URL: ").strip()
    if not server_url:
        print("Error: se requiere la URL del servidor Lodge.", file=sys.stderr)
        return 1

    return run_device_flow(server_url, no_browser=no_browser)
