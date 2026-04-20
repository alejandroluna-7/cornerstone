#!/usr/bin/env python3
"""tools/validate_paths.py — Enforce ADR-0052 path conventions for skill repos.

Rules
-----
common/
    Skills must be at: common/<domain>/<skill-name>/SKILL.md
    Flat paths (common/<skill-name>/SKILL.md) are not allowed.

capabilities/<cap>/
    Skills must NOT sit directly under the capability root.
    They must have a sub-domain: capabilities/<cap>/<domain>/<skill-name>/SKILL.md
    Flat paths (capabilities/<cap>/<skill-name>/SKILL.md) are violations.

integrations/
    Not validated — integration structure is freeform.

Usage
-----
    python tools/validate_paths.py

Exit codes
----------
    0 — all paths conform
    1 — one or more violations found
"""

import sys
from pathlib import Path


def _depth_from(root: Path, skill_md: Path) -> int:
    """Number of path components between root and SKILL.md (exclusive of filename)."""
    return len(skill_md.relative_to(root).parts) - 1  # -1 for SKILL.md itself


def check_common(root: Path) -> list[str]:
    """common/<domain>/<skill-name>/SKILL.md — depth must be exactly 2."""
    errors: list[str] = []
    for skill in root.rglob("SKILL.md"):
        depth = _depth_from(root, skill)
        if depth < 2:
            errors.append(
                f"{skill}: flat path in common/ — expected common/<domain>/<skill>/SKILL.md "
                f"(got depth {depth})"
            )
        elif depth > 2:
            errors.append(
                f"{skill}: over-nested in common/ — expected common/<domain>/<skill>/SKILL.md "
                f"(got depth {depth}). Did you accidentally nest a capability inside common/?"
            )
    return errors


def check_capabilities(root: Path) -> list[str]:
    """capabilities/<cap>/<domain>/<skill>/SKILL.md — depth from cap root must be >= 2."""
    errors: list[str] = []
    for cap_dir in sorted(root.iterdir()):
        if not cap_dir.is_dir():
            continue
        for skill in cap_dir.rglob("SKILL.md"):
            depth = _depth_from(cap_dir, skill)
            if depth < 2:
                errors.append(
                    f"{skill}: flat path inside capability '{cap_dir.name}' — "
                    f"expected capabilities/{cap_dir.name}/<domain>/<skill>/SKILL.md "
                    f"(got depth {depth}). Universal skills belong in common/, not flat in a capability."
                )
    return errors


def main() -> int:
    all_errors: list[str] = []

    common = Path("common")
    caps = Path("capabilities")

    if common.is_dir():
        all_errors.extend(check_common(common))
    else:
        print("validate_paths: common/ not found — skipping common check")

    if caps.is_dir():
        all_errors.extend(check_capabilities(caps))
    else:
        print("validate_paths: capabilities/ not found — skipping capabilities check")

    if not common.is_dir() and not caps.is_dir():
        print("validate_paths: no common/ or capabilities/ directory — nothing to validate")
        return 0

    if all_errors:
        for err in all_errors:
            print(f"VIOLATION  {err}", file=sys.stderr)
        print(
            f"\nvalidate_paths: {len(all_errors)} path violation(s) found",
            file=sys.stderr,
        )
        return 1

    skill_count = len(list(Path(".").rglob("SKILL.md")))
    print(f"validate_paths: {skill_count} skill(s) — all paths conform to ADR-0052")
    return 0


if __name__ == "__main__":
    sys.exit(main())
