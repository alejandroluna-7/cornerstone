"""Runtime: SemVer bump gate — absorbed from tools/enforce_semver.py (ADR-0050)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

VERSION_RE = re.compile(r'^version\s*=\s*"(\d+\.\d+\.\d+)"', re.MULTILINE)
SKIP_TOKEN = "[skip-semver]"


def run_gate() -> int:  # noqa: CCR001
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

    # 1. Check for bypass token in commit range
    try:
        log_out = subprocess.check_output(
            ["git", "log", f"{base_sha}..{head_sha}", "--pretty=%B"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        if SKIP_TOKEN in log_out:
            print(f"\n[OK] Found '{SKIP_TOKEN}' in commit messages. Bypassing.")
            return 0
    except subprocess.CalledProcessError:
        print("[WARN] Could not read git log for bypass check.")

    # 2. Extract base version from pyproject.toml at base_sha
    base_version = None
    try:
        base_toml = subprocess.check_output(
            ["git", "show", f"{base_sha}:pyproject.toml"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        m_base = VERSION_RE.search(base_toml)
        if m_base:
            base_version = m_base.group(1)
    except subprocess.CalledProcessError:
        print("[INFO] pyproject.toml not found in base branch, skipping check.")
        return 0

    if not base_version:
        print("[INFO] Could not find version in base pyproject.toml. Skipping.")
        return 0

    # 3. Extract head version from local pyproject.toml
    head_version = None
    toml_path = Path("pyproject.toml")
    if not toml_path.exists():
        print("[INFO] pyproject.toml not found in current directory. Skipping.")
        return 0

    try:
        head_toml = toml_path.read_text(encoding="utf-8")
        m_head = VERSION_RE.search(head_toml)
        if m_head:
            head_version = m_head.group(1)
    except OSError:
        pass

    if not head_version:
        print("[INFO] Could not find version in current pyproject.toml. Skipping.")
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
