#!/usr/bin/env python3
"""tools/validate_evals.py — Validate eval coverage for every SKILL.md.

Every SKILL.md must have a sibling evals/evals.json with at least one
eval case. Skills with no evals block CI — they cannot be quality-gated
by downstream projects running `cornerstone sync`.

Usage
-----
    python tools/validate_evals.py

Exit codes
----------
    0 — all skills have valid eval coverage
    1 — one or more skills are missing evals or have an invalid evals.json
"""

import json
import sys
from pathlib import Path

MIN_EVAL_CASES = 1


def validate_evals_for(skill_md: Path) -> list[str]:
    """Return error messages for this skill. Empty means valid."""
    errors: list[str] = []
    evals_path = skill_md.parent / "evals" / "evals.json"

    if not evals_path.exists():
        errors.append(
            f"{skill_md}: missing evals/evals.json "
            f"(every skill must have >= {MIN_EVAL_CASES} eval case)"
        )
        return errors

    try:
        data = json.loads(evals_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{evals_path}: invalid JSON — {exc}")
        return errors

    # Accept either top-level list or {"eval_cases": [...]}
    cases: list = []
    if isinstance(data, list):
        cases = data
    elif isinstance(data, dict):
        cases = data.get("eval_cases", data.get("cases", []))

    if not isinstance(cases, list):
        errors.append(f"{evals_path}: expected a list of eval cases, got {type(cases).__name__}")
        return errors

    if len(cases) < MIN_EVAL_CASES:
        errors.append(
            f"{evals_path}: has {len(cases)} eval case(s), "
            f"minimum is {MIN_EVAL_CASES}"
        )

    return errors


def main() -> int:
    skills = sorted(
        list(Path("common").rglob("SKILL.md"))
        + list(Path("capabilities").rglob("SKILL.md"))
    )

    if not skills:
        print("validate_evals: no SKILL.md files found — nothing to validate")
        return 0

    all_errors: list[str] = []
    for skill in skills:
        all_errors.extend(validate_evals_for(skill))

    if all_errors:
        for err in all_errors:
            print(f"ERROR  {err}", file=sys.stderr)
        print(
            f"\nvalidate_evals: {len(all_errors)} error(s) across {len(skills)} skill(s)",
            file=sys.stderr,
        )
        return 1

    print(f"validate_evals: {len(skills)} skill(s) — all have valid eval coverage")
    return 0


if __name__ == "__main__":
    sys.exit(main())
