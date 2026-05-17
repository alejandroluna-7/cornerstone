#!/usr/bin/env python3
"""Public safety scanner — blocks commits or CI if sensitive patterns are found.

Usage:
    # Check staged files (pre-commit mode):
    python tools/check_public_safety.py --mode staged

    # Check all tracked files (CI / manual audit):
    python tools/check_public_safety.py --mode all

    # Suppress a specific line:
    Add  # nosafety  as a comment on the same line.

Exit code: 0 = clean, 1 = violations found.
"""

import argparse
import re
import subprocess  # nosec B404
import sys
from pathlib import Path

# ── Forbidden patterns ────────────────────────────────────────────────────────
# Each entry: (regex, human-readable reason)
# Add new patterns here — this list is the single source of truth for both
# the pre-commit hook and the CI gate.
FORBIDDEN: list[tuple[str, str]] = [
    # Internal IP addresses
    (r"192\.99\.38\.188", "internal VPS IP (use <VPS_IP> or a hostname variable)"),
    (
        r"158\.69\.247\.40",
        "internal worker IP (use <WORKER_IP> or a hostname variable)",
    ),
    # Internal hostnames
    (r"othris\.kronosb\.com", "internal SSH tunnel hostname"),
    (r"squit-mcp\.deacero\.us", "internal SQUIT API endpoint"),
    # DeAcero strategic business intelligence
    (r"884\s*M\s*MXN|884M\b", "internal budget figure ($884M MXN)"),
    (r"645\s+repositorios|645\s+repos", "internal Bitbucket repository count"),
    (r"13\s+millones\s+de\s+l[ií]neas", "internal LOC count (13M lines)"),
    (r"65\s+sistemas\s+legacy", "internal legacy system count"),
]

# ── Files to always skip ──────────────────────────────────────────────────────
SKIP_PATHS: list[str] = [
    "tools/check_public_safety.py",  # this file contains the patterns intentionally
    ".git/",
    "site/",
    "__pycache__/",
]

# ── Binary extensions ─────────────────────────────────────────────────────────
BINARY_EXTENSIONS: set[str] = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".bin",
    ".pyc",
}

SUPPRESSION = "nosafety"


def _should_skip(path: str) -> bool:
    return (
        any(skip in path for skip in SKIP_PATHS)
        or Path(path).suffix.lower() in BINARY_EXTENSIONS
    )


def _staged_files() -> list[str]:
    result = subprocess.run(  # nosec B603, B607
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True,
        text=True,
    )
    return [f for f in result.stdout.splitlines() if f]


def _all_tracked_files() -> list[str]:
    result = subprocess.run(  # nosec B603, B607
        ["git", "ls-files"],
        capture_output=True,
        text=True,
    )
    return [f for f in result.stdout.splitlines() if f]


def scan_file(
    path: str, compiled: list[tuple[re.Pattern, str]]
) -> list[tuple[int, str, str]]:
    """Return list of (line_number, matched_text, reason) for each violation."""
    violations: list[tuple[int, str, str]] = []
    try:
        content = Path(path).read_text(encoding="utf-8", errors="replace")
    except (OSError, PermissionError):
        return violations

    for lineno, line in enumerate(content.splitlines(), start=1):
        if SUPPRESSION in line:
            continue
        for pattern, reason in compiled:
            if pattern.search(line):
                violations.append((lineno, line.strip()[:120], reason))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--mode",
        choices=["staged", "all"],
        default="staged",
        help="'staged' checks git-staged files; 'all' checks every tracked file (default: staged)",
    )
    args = parser.parse_args()

    compiled = [
        (re.compile(pattern, re.IGNORECASE), reason) for pattern, reason in FORBIDDEN
    ]

    files = _staged_files() if args.mode == "staged" else _all_tracked_files()
    files = [f for f in files if not _should_skip(f)]

    total_violations = 0
    for path in files:
        violations = scan_file(path, compiled)
        if violations:
            for lineno, text, reason in violations:
                print(f"  {path}:{lineno}  [{reason}]")
                print(f"    > {text}")
            total_violations += len(violations)

    if total_violations:
        print(f"\n✖  {total_violations} public-safety violation(s) found.")
        print(
            "   Fix the issues above, or add  # nosafety  to suppress a specific line."
        )
        print("   See ADR-0066 and issue #100 for guidance.")
        return 1

    print(f"✔  Public safety scan passed ({len(files)} file(s) checked, 0 violations).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
