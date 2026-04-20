"""Runtime: project health checks — absorbed from tools/cornerstone.py (ADR-0026 Phase 5)."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

REQUIRED_ENV_KEYS = ["AGENTIC_TELEMETRY_URL", "SQUIT_API_KEY"]
SYNC_MAX_AGE_HOURS = 24


def _get_env_value(base_dir: str, key: str) -> str | None:
    """Read a single variable's value from the .env file in base_dir."""
    env_file = Path(base_dir) / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return None


def _check_env(base_dir: str = ".") -> bool:
    """Verify .env exists and declares all required keys.

    A missing .env is treated as optional (consistent with doctor).
    Only fails when .env exists but required keys are absent.
    """
    env_file = Path(base_dir) / ".env"
    if not env_file.exists():
        return True  # optional — mirrors doctor._check_env (ADR-0046)
    keys = {
        line.split("=")[0].strip()
        for line in env_file.read_text(encoding="utf-8").splitlines()
        if "=" in line and not line.strip().startswith("#")
    }
    return all(k in keys for k in REQUIRED_ENV_KEYS)


def _check_observability(base_dir: str = ".") -> bool:
    """Probe the observability service /healthz endpoint.

    Returns True when no URL is configured (service is optional, ADR-0046).
    Only fails when a URL is set but the endpoint is unreachable.
    """
    url = _get_env_value(base_dir, "AGENTIC_TELEMETRY_URL") or os.environ.get(
        "AGENTIC_TELEMETRY_URL"
    )
    if not url:
        return True  # not configured — treat as optional (ADR-0046)
    try:
        with urllib.request.urlopen(  # nosec B310  # URL from config/env, not user input
            f"{url.rstrip('/')}/healthz", timeout=5
        ) as response:
            return response.status == 200
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def _check_github_auth() -> bool:
    """Confirm gh CLI is authenticated."""
    try:
        result = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            timeout=10,
            check=False,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _check_skills_sync(base_dir: str = ".") -> bool:
    """Confirm agent-skills bundle was synced within the last 24 hours."""
    sync_file = Path(base_dir) / ".agents" / ".last_sync"
    if not sync_file.exists():
        return False
    mtime = datetime.fromtimestamp(sync_file.stat().st_mtime)
    return datetime.now() - mtime < timedelta(hours=SYNC_MAX_AGE_HOURS)


def _check_rtk() -> bool:
    """Check if RTK is installed and in PATH."""
    try:
        result = subprocess.run(
            ["rtk", "--version"],
            capture_output=True,
            timeout=5,
            check=False,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _sym(ok: bool) -> str:
    return "✓" if ok else "✗"


def check_status(json_output: bool, base_dir: str = ".") -> int:
    """Run all health checks and report the aggregated result.

    Returns 0 when every check passes; 1 otherwise.
    """
    checks: dict[str, bool] = {
        "environment": _check_env(base_dir),
        "observability_service": _check_observability(base_dir),
        "github_auth": _check_github_auth(),
        "skills_sync": _check_skills_sync(base_dir),
        "rtk_proxy": _check_rtk(),
    }
    all_ok = all(checks.values())

    if json_output:
        print(
            json.dumps(
                {"status": "healthy" if all_ok else "unhealthy", "checks": checks},
                indent=2,
            )
        )
    else:
        print(f"{_sym(checks['environment'])} Environment")
        print(f"{_sym(checks['observability_service'])} Observability Service")
        print(f"{_sym(checks['github_auth'])} GitHub Auth")
        print(f"{_sym(checks['skills_sync'])} Agent Skills Sync")
        print(f"{_sym(checks['rtk_proxy'])} RTK Proxy")

    return 0 if all_ok else 1
