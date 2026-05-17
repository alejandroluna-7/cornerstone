#!/usr/bin/env python3
"""Empty-file scanner — blocks commits or CI if zero-byte files exist
in protected directories (ADR-0076).

Usage:
    # Check staged files (pre-commit mode):
    python tools/check_empty_files.py --mode staged

    # Check all files in protected paths (CI / manual audit):
    python tools/check_empty_files.py --mode all

    # Override scope:
    python tools/check_empty_files.py --mode all --paths docs/adr/ cornerstone/ services/

Exit code: 0 = clean, 1 = empty files found.

Exempt by name (legitimate empty files): __init__.py, .gitkeep, py.typed.
Exempt by suffix: .inbox (swarm-protocol queue files — empty = no pending msgs).
"""

from __future__ import annotations

import argparse
import subprocess  # nosec B404
import sys
from pathlib import Path

_DEFAULT_PATHS = ("docs/adr/", "cornerstone/")
_EXEMPT_NAMES = frozenset({"__init__.py", ".gitkeep", "py.typed"})
_EXEMPT_SUFFIXES = frozenset({".inbox"})


def _is_exempt(path: Path) -> bool:
    return path.name in _EXEMPT_NAMES or path.suffix in _EXEMPT_SUFFIXES


def _staged_files() -> list[Path]:
    """Return staged-for-commit files (added/modified), relative to repo root."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "diff", "--cached", "--name-only", "--diff-filter=AM"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (subprocess.SubprocessError, FileNotFoundError):
        return []
    if result.returncode != 0:
        return []
    return [Path(line) for line in result.stdout.splitlines() if line.strip()]


def _walk(paths: list[str]) -> list[Path]:
    """Walk all configured directories, returning every file underneath."""
    found: list[Path] = []
    for base in paths:
        base_path = Path(base)
        if not base_path.exists():
            continue
        if base_path.is_file():
            found.append(base_path)
            continue
        found.extend(p for p in base_path.rglob("*") if p.is_file())
    return found


def _under_scope(path: Path, scope: list[str]) -> bool:
    posix = path.as_posix()
    return any(posix.startswith(s) for s in scope)


def _empty_files(candidates: list[Path]) -> list[Path]:
    return [
        p
        for p in candidates
        if not _is_exempt(p) and p.exists() and p.stat().st_size == 0
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("staged", "all"),
        required=True,
        help="staged = pre-commit; all = full audit",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        default=list(_DEFAULT_PATHS),
        help=f"Paths to scan (default: {' '.join(_DEFAULT_PATHS)})",
    )
    args = parser.parse_args()

    if args.mode == "staged":
        staged = _staged_files()
        candidates = [p for p in staged if _under_scope(p, args.paths)]
    else:
        candidates = _walk(args.paths)

    empties = _empty_files(candidates)

    if not empties:
        return 0

    print("ERROR: empty file(s) detected in protected directories (ADR-0076):")
    for p in empties:
        print(f"  - {p.as_posix()}")
    print(
        "\nEmpty files are unambiguously wrong in:\n"
        f"  {', '.join(args.paths)}\n"
        "Either write the content, delete the file, or move it out of scope."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
