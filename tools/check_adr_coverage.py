#!/usr/bin/env python3
"""
tools/check_adr_coverage.py — ADR Coverage & Skill Reachability Gate.

Checks two things:

1. ADR Coverage Gate
   Every accepted ADR in docs/adr/index.md must have at least one .feature
   file in tests/features/ that references its ID.

   Coverage is declared by:
     - A comment at the top of the file:  # ADR: 0047
     - A comment with the full ID:        # adr: ADR-0040
     - The ADR ID appearing anywhere:     ADR-0047 or ADR-0040

2. Skill Reachability Gate
   Every path ending in SKILL.md referenced in the root AGENTS.md must
   exist on disk.

Exit codes
----------
0 — all checks pass
1 — one or more gaps found

Output format (machine-readable for agentic consumption):

    ADR COVERAGE GATE
    =================
    PASS: ADR-0001 covered by tests/features/emit_ci_event.feature
    FAIL: ADR-0047 has no feature file coverage
    ...
    SKILL REACHABILITY GATE
    =======================
    PASS: .agents/skills/core/learning-protocol/SKILL.md — exists
    FAIL: .agents/skills/software/sparc/SKILL.md — missing
    ...
    SUMMARY: X ADRs missing coverage, Y skills unreachable
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Repo root resolution
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

# Matches the ADR ID column in the index table.
# Handles both "[ADR-0001](file)" and plain "ADR-0034" formats.
_INDEX_ID_RE = re.compile(r"ADR[-\u2010]?(\d{4})", re.IGNORECASE)

# Matches any "accepted" status in the index table row (case-insensitive).
# We treat "accepted" as the only status that requires feature coverage.
# Rows with status "—", "Proposed", "deprecated", "superseded" etc. are skipped.
_ACCEPTED_RE = re.compile(r"\baccepted\b", re.IGNORECASE)

# Matches any ADR ID reference inside a feature file.
# Covers: ADR-0047, ADR-0040, ADR: 0047, adr: ADR-0040, etc.
# The regex extracts the 4-digit numeric part.
_FEATURE_ADR_RE = re.compile(r"ADR[-:\s]*0*(\d{1,4})\b", re.IGNORECASE)

# Matches paths ending in SKILL.md inside AGENTS.md.
# Example: .agents/skills/software/sparc/SKILL.md
_SKILL_PATH_RE = re.compile(r"([\w./\-]+/SKILL\.md)", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Check 1 — ADR Coverage
# ---------------------------------------------------------------------------


def _parse_accepted_adrs(index_path: Path) -> list[str]:
    """Return list of zero-padded ADR IDs (e.g. '0001', '0047') for accepted ADRs."""
    if not index_path.exists():
        return []

    accepted: list[str] = []
    for line in index_path.read_text(encoding="utf-8").splitlines():
        # Skip header rows (lines without a pipe or without a digit sequence)
        if "|" not in line:
            continue
        # Split the row into cells
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 4:
            continue
        id_cell = cells[1]  # first data column: ID
        status_cell = cells[3]  # third data column: Status (0-indexed after leading |)

        # Must have an ADR ID in the first cell
        id_match = _INDEX_ID_RE.search(id_cell)
        if not id_match:
            continue

        # Must have "accepted" in the status cell
        if not _ACCEPTED_RE.search(status_cell):
            continue

        # Normalise to 4-digit zero-padded string
        adr_id = id_match.group(1).zfill(4)
        accepted.append(adr_id)

    return accepted


def _collect_feature_coverage(features_dir: Path) -> dict[str, list[str]]:
    """
    Return a mapping of ADR ID -> list of feature file paths that mention it.

    Keys are zero-padded 4-digit strings (e.g. '0047').
    Values are relative paths from REPO_ROOT.
    """
    coverage: dict[str, list[str]] = {}

    if not features_dir.exists():
        return coverage

    for feature_file in sorted(features_dir.glob("*.feature")):
        content = feature_file.read_text(encoding="utf-8")
        for match in _FEATURE_ADR_RE.finditer(content):
            adr_id = match.group(1).zfill(4)
            rel_path = str(feature_file.relative_to(REPO_ROOT))
            coverage.setdefault(adr_id, [])
            if rel_path not in coverage[adr_id]:
                coverage[adr_id].append(rel_path)

    return coverage


def run_adr_coverage_gate() -> tuple[list[str], int]:
    """
    Run the ADR coverage gate.

    Returns (output_lines, gap_count).
    """
    index_path = REPO_ROOT / "docs" / "adr" / "index.md"
    features_dir = REPO_ROOT / "tests" / "features"

    accepted_adrs = _parse_accepted_adrs(index_path)
    coverage = _collect_feature_coverage(features_dir)

    lines: list[str] = []
    lines.append("ADR COVERAGE GATE")
    lines.append("=================")

    if not accepted_adrs:
        lines.append("INFO: No accepted ADRs found in docs/adr/index.md")
        return lines, 0

    gaps = 0
    for adr_id in sorted(accepted_adrs):
        label = f"ADR-{adr_id}"
        if adr_id in coverage:
            # Report the first covering file (most concise)
            first_cover = coverage[adr_id][0]
            lines.append(f"PASS: {label} covered by {first_cover}")
        else:
            lines.append(f"FAIL: {label} has no feature file coverage")
            gaps += 1

    return lines, gaps


# ---------------------------------------------------------------------------
# Check 2 — Skill Reachability
# ---------------------------------------------------------------------------

_SKILL_PATH_RE = re.compile(r"([\w./\-]+/SKILL\.md)", re.IGNORECASE)

# Sync hook commands that make skills available to agents
_SYNC_HOOK_RE = re.compile(r"sync_agents\.sh|cornerstone.*sync", re.IGNORECASE)


# Auxiliary subdirectories inside a skill package — not standalone skills
_SKILL_AUX_DIRS = {"evals", "templates", "examples", "fixtures", "assets"}


def _is_under_aux_dir(candidate: Path, skills_root: Path) -> bool:
    """Return True if *candidate* is itself an auxiliary dir or inside one."""
    if candidate.name in _SKILL_AUX_DIRS:
        return True
    return any(
        part in _SKILL_AUX_DIRS for part in candidate.relative_to(skills_root).parts
    )


def _is_leaf_skill_dir(candidate: Path) -> bool:
    """Return True if *candidate* is a leaf skill directory (no non-aux subdirs)."""
    non_aux = [
        c for c in candidate.iterdir() if c.is_dir() and c.name not in _SKILL_AUX_DIRS
    ]
    return not non_aux


def _find_skill_directories_without_skill_md(skills_root: Path) -> list[str]:
    """Return list of leaf skill directories that are missing their SKILL.md file."""
    if not skills_root.exists():
        return []
    missing: list[str] = []
    for candidate in sorted(skills_root.rglob("*")):
        if not candidate.is_dir():
            continue
        if _is_under_aux_dir(candidate, skills_root):
            continue
        if not _is_leaf_skill_dir(candidate):
            continue
        if not (candidate / "SKILL.md").exists():
            missing.append(str(candidate.relative_to(REPO_ROOT)))
    return missing


def _extract_skill_refs_from_settings(settings_path: Path) -> list[str]:
    """Extract SKILL.md paths from hook prompts in a settings.json file."""
    if not settings_path.exists():
        return []
    try:
        import json  # noqa: PLC0415

        content = json.loads(settings_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    text = str(content)  # flatten to search all prompt strings
    refs: list[str] = []
    for match in _SKILL_PATH_RE.finditer(text):
        raw = match.group(1)
        # Normalise to a clean path relative to repo root
        # Strip leading './' or '/' then re-anchor with a leading '.'
        stripped = raw.lstrip("./")
        if stripped.startswith("agents/skills"):
            path = "." + stripped  # ".agents/skills/..." — dot is part of dir name
        elif raw.startswith(".agents/"):
            path = raw  # already correct: ".agents/skills/..."
        else:
            path = raw  # leave as-is
        if path not in refs:
            refs.append(path)
    return refs


def _has_sync_hook(settings_path: Path) -> bool:
    """Return True if the settings file has a skill-sync hook configured."""
    if not settings_path.exists():
        return False
    content = settings_path.read_text(encoding="utf-8")
    return bool(_SYNC_HOOK_RE.search(content))


def _check_skill_md_presence(skills_root: Path) -> tuple[list[str], int]:
    """Check 1: every leaf skill directory has a SKILL.md."""
    missing = _find_skill_directories_without_skill_md(skills_root)
    if missing:
        lines = [f"FAIL: {p}/ — leaf skill directory has no SKILL.md" for p in missing]
        return lines, len(missing)
    count = sum(1 for _ in skills_root.rglob("SKILL.md")) if skills_root.exists() else 0
    return [f"PASS: All {count} skill directories have SKILL.md"], 0


def _check_sync_hooks(
    claude_settings: Path, gemini_settings: Path
) -> tuple[list[str], int]:
    """Check 2: both settings files have a skill-sync hook."""
    pairs = [
        ("Claude (.claude/settings.json)", claude_settings),
        ("Gemini (.gemini/settings.json)", gemini_settings),
    ]
    lines: list[str] = []
    gaps = 0
    for label, path in pairs:
        if _has_sync_hook(path):
            lines.append(f"PASS: {label} — skill sync hook configured")
        else:
            lines.append(
                f"FAIL: {label} — missing skill sync hook (agents won't auto-sync skills)"
            )
            gaps += 1
    return lines, gaps


def _check_explicit_refs(
    claude_settings: Path, gemini_settings: Path
) -> tuple[list[str], int]:
    """Check 3: explicit SKILL.md paths in hook prompts exist on disk."""
    all_refs: set[str] = set()
    for sp in [claude_settings, gemini_settings]:
        all_refs.update(_extract_skill_refs_from_settings(sp))
    if not all_refs:
        return ["INFO: No explicit SKILL.md paths found in hook prompts"], 0
    lines = ["", "Explicit SKILL.md references in hook prompts:"]
    gaps = 0
    for ref in sorted(all_refs):
        if (REPO_ROOT / ref).exists():
            lines.append(f"  PASS: {ref} — exists")
        else:
            lines.append(f"  FAIL: {ref} — referenced in hooks but missing on disk")
            gaps += 1
    return lines, gaps


def run_skill_reachability_gate() -> tuple[list[str], int]:
    """Run all skill reachability checks. Returns (output_lines, total_gap_count)."""
    skills_root = REPO_ROOT / ".agents" / "skills"
    claude_settings = REPO_ROOT / ".claude" / "settings.json"
    gemini_settings = REPO_ROOT / ".gemini" / "settings.json"

    lines: list[str] = ["SKILL REACHABILITY GATE", "======================="]
    gaps = 0

    for check_lines, check_gaps in [
        _check_skill_md_presence(skills_root),
        _check_sync_hooks(claude_settings, gemini_settings),
        _check_explicit_refs(claude_settings, gemini_settings),
    ]:
        lines.extend(check_lines)
        gaps += check_gaps

    return lines, gaps


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    adr_lines, adr_gaps = run_adr_coverage_gate()
    skill_lines, skill_gaps = run_skill_reachability_gate()

    total_gaps = adr_gaps + skill_gaps

    # Print all output
    for line in adr_lines:
        print(line)
    print()
    for line in skill_lines:
        print(line)
    print()
    print(
        f"SUMMARY: {adr_gaps} ADR(s) missing coverage, {skill_gaps} skill(s) unreachable"
    )

    return 0 if total_gaps == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
