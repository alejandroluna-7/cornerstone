#!/usr/bin/env python3
"""tools/validate_skill.py — Validate SKILL.md files for required sections.

Usage
-----
    python tools/validate_skill.py [SKILL.md ...]

    If no arguments are given, scans common/ and capabilities/ automatically.

Exit codes
----------
    0 — all skill files pass
    1 — one or more failures
"""

import sys
from pathlib import Path

REQUIRED_SECTIONS = [
    "## Role",
    "## Core Responsibilities",
    "## Activation Criteria",
]

RECOMMENDED_SECTIONS = [
    "## How to Invoke",
    "## Output",
]


def validate(path: Path) -> list[str]:
    """Return list of error messages for path. Empty means valid."""
    errors: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"{path}: cannot read — {exc}"]

    for section in REQUIRED_SECTIONS:
        if section not in text:
            errors.append(f"{path}: missing required section '{section}'")

    if not text.strip():
        errors.append(f"{path}: file is empty")

    return errors


def collect_skills(roots: list[Path]) -> list[Path]:
    skills: list[Path] = []
    for root in roots:
        if root.is_dir():
            skills.extend(root.rglob("SKILL.md"))
    return sorted(skills)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]

    if args:
        paths = [Path(a) for a in args]
    else:
        paths = collect_skills([Path("common"), Path("capabilities")])

    if not paths:
        print("validate_skill: no SKILL.md files found — nothing to validate")
        return 0

    all_errors: list[str] = []
    for path in paths:
        all_errors.extend(validate(path))

    if all_errors:
        for err in all_errors:
            print(f"ERROR  {err}", file=sys.stderr)
        print(
            f"\nvalidate_skill: {len(all_errors)} error(s) in {len(paths)} file(s)",
            file=sys.stderr,
        )
        return 1

    print(f"validate_skill: {len(paths)} SKILL.md file(s) — all valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
