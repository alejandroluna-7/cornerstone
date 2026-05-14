"""Runtime: SemVer bump gate — absorbed from tools/enforce_semver.py (ADR-0050)."""

from __future__ import annotations

import os
import re
import subprocess  # nosec B404
import sys
from pathlib import Path

VERSION_RE = re.compile(r'^version\s*=\s*"(\d+\.\d+\.\d+)"', re.MULTILINE)
SKIP_TOKEN = "[skip-semver]"  # nosec B105


def _get_base_version(base_sha: str) -> str | None:
    try:
        base_toml = subprocess.check_output(  # nosec B603, B607
            ["git", "show", f"{base_sha}:pyproject.toml"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        m = VERSION_RE.search(base_toml)
        if m:
            return m.group(1)
        print("[INFO] Could not find version in base pyproject.toml. Skipping.")
        return None
    except subprocess.CalledProcessError:
        print("[INFO] pyproject.toml not found in base branch, skipping check.")
        return None


def _get_head_version() -> str | None:
    toml_path = Path("pyproject.toml")
    if not toml_path.exists():
        print("[INFO] pyproject.toml not found in current directory. Skipping.")
        return None
    try:
        head_toml = toml_path.read_text(encoding="utf-8")
        m = VERSION_RE.search(head_toml)
        if m:
            return m.group(1)
    except OSError:
        pass
    print("[INFO] Could not find version in current pyproject.toml. Skipping.")
    return None


def run_gate() -> int:
    """Evaluate the SemVer gate. Returns 0 for pass, 1 for fail."""
    print("=" * 60)
    print("SEMVER BUMP GATE")
    print("=" * 60)

    base_sha = os.environ.get("BASE_SHA")
    head_sha = os.environ.get("HEAD_SHA")

    if not base_sha or not head_sha:
        print("[INFO] BASE_SHA and HEAD_SHA not set, skipping SemVer check.")
        return 0

    print(f"\nComparing: {base_sha[:8]}...{head_sha[:8]}")

    try:
        log_out = subprocess.check_output(  # nosec B603, B607
            ["git", "log", f"{base_sha}..{head_sha}", "--pretty=%B"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        if SKIP_TOKEN in log_out:
            print(f"\n[OK] Found '{SKIP_TOKEN}' in commit messages. Bypassing.")
            return 0
    except subprocess.CalledProcessError:
        print("[WARN] Could not read git log for bypass check.")

    base_version = _get_base_version(base_sha)
    if not base_version:
        return 0

    head_version = _get_head_version()
    if not head_version:
        return 0

    print(f"Base version: {base_version}")
    print(f"Head version: {head_version}")

    if base_version == head_version:
        print(
            f"\n[FAIL] Version in pyproject.toml ({head_version}) was not bumped.\n"
            f"  Base was also {base_version}.\n"
            f"  If this is intentional, add '{SKIP_TOKEN}' to a commit message."
        )
        return 1

    print("\n[PASS] SemVer bump detected.")
    return 0


def main(argv: list[str] | None = None) -> None:
    import argparse  # noqa: PLC0415

    parser = argparse.ArgumentParser(prog="cornerstone semver-gate")
    parser.parse_args(argv)

    sys.exit(run_gate())
