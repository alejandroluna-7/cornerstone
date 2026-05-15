"""Runtime: Gitflow enforcement gate — absorbed from tools/enforce_gitflow.py (ADR-0050, ADR-0074)."""

from __future__ import annotations

import os
import sys

_RELEASE_PREFIX = "release/"
_HOTFIX_PREFIX = "hotfix/"
_RELEASE_BRANCHES = ("main", "master")


def run_gate() -> int:
    """Evaluate the Gitflow gate. Returns 0 for pass, 1 for fail."""
    print("=" * 60)
    print("GITFLOW ENFORCEMENT GATE")
    print("=" * 60)

    event_name = os.environ.get("GITHUB_EVENT_NAME")
    if event_name != "pull_request":
        print(
            "Not a PR event (GITHUB_EVENT_NAME != 'pull_request'), skipping Gitflow check."
        )
        return 0

    base_ref = os.environ.get("GITHUB_BASE_REF", "")
    head_ref = os.environ.get("GITHUB_HEAD_REF", "")

    if not head_ref:
        print(
            "[WARN] Could not detect GITHUB_HEAD_REF. Is this running in a GHA PR environment?"
        )
        return 0

    print(f"\nChecking flow: {head_ref} -> {base_ref}")

    if base_ref in _RELEASE_BRANCHES:
        # Release branches (main/master) only accept staging, release/*, or hotfix/* (ADR-0036, ADR-0074)
        if not (
            head_ref == "staging"
            or head_ref.startswith((_RELEASE_PREFIX, _HOTFIX_PREFIX))
        ):
            print(
                f"\n[FAIL] PR to '{base_ref}' (release branch) must come from "
                f"'staging', 'release/*', or 'hotfix/*'.\n"
                f"  Got: {head_ref!r}\n"
                f"  Policy: ADR-0036 (branch strategy), ADR-0074 (master as alias of main)."
            )
            return 1

    if base_ref == "staging":
        # staging accepts feature/*, hotfix/*, release/*, and standard maintenance branches
        valid_prefixes = (
            "feature/",
            _HOTFIX_PREFIX,
            _RELEASE_PREFIX,
            "chore/",
            "docs/",
            "fix/",
            "adrs",
        )
        if not head_ref.startswith(valid_prefixes):
            print(
                f"\n[FAIL] PR to 'staging' must come from a standard branch prefix.\n"
                f"  Valid: {', '.join(valid_prefixes)}\n"
                f"  Got: {head_ref!r}"
            )
            return 1

    print("\n[PASS] Gitflow enforcement passed.")
    return 0


def main(argv: list[str] | None = None) -> None:
    import argparse  # noqa: PLC0415

    parser = argparse.ArgumentParser(prog="cornerstone gitflow-gate")
    parser.parse_args(argv)

    sys.exit(run_gate())
