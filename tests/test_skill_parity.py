"""Drift prevention: every starter must ship the canonical skill suite (ADR-0052).

Two invariants are enforced:

1. CANONICAL_SKILLS — every skill in this list must be present in every
   assembled starter directory (common/ + starter overlay).

2. No canonical skill may be duplicated inside a starter's own directory.
   If a skill is in common/, it must NOT also appear in the starter-specific
   directory — that would shadow common/ and re-create the maintenance problem.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).parent.parent
STARTERS_ROOT = REPO_ROOT / "cornerstone" / "data" / "starters"

ALL_STARTERS = ["agents", "api", "archaeology", "base", "cli", "mcp", "pipeline"]

#: Every generated project must have these skills under .agents/skills/
CANONICAL_SKILLS: list[str] = [
    # Core meta-skills
    "core/learning-protocol/SKILL.md",
    "core/telemetry/SKILL.md",
    "core/tool-writer/SKILL.md",
    # Infrastructure
    "infrastructure/database-expert/SKILL.md",
    "infrastructure/gitops-expert/SKILL.md",
    # Security (universal)
    "security/security-expert/SKILL.md",
    # Architecture
    "software/architecture/adr-writer/SKILL.md",
    "software/architecture/architect/SKILL.md",
    "software/architecture/decision-logger/SKILL.md",
    # Discovery / archaeology
    "software/discovery/cobol-analyst/SKILL.md",
    "software/discovery/problem-intake/SKILL.md",
    "software/discovery/retro-engineer/SKILL.md",
    "software/discovery/software-archeologist/SKILL.md",
    "software/discovery/unknown-domain-protocol/SKILL.md",
    # Quality
    "software/quality/bdd-writer/SKILL.md",
    "software/quality/characterization-tester/SKILL.md",
    "software/quality/code-reviewer/SKILL.md",
    "software/quality/qa-validator/SKILL.md",
    "software/quality/tdd-developer/SKILL.md",
    "software/quality/tech-lead/SKILL.md",
    "software/quality/technical-writer/SKILL.md",
]

#: Skills that are archetype-specific — present in SOME starters but not all.
#  Listed here so the duplication check does NOT flag them as unexpected.
ARCHETYPE_SKILLS: dict[str, list[str]] = {
    "base": [
        "design/stitch/stitch-design/SKILL.md",
        "design/stitch/stitch-loop/SKILL.md",
        "hardware/systems/hardware-analyst/SKILL.md",
        "hardware/systems/embedded-specialist/SKILL.md",
        "hardware/systems/smart-card-specialist/SKILL.md",
        "hardware/wired/serial-specialist/SKILL.md",
        "hardware/wired/usb-hid-specialist/SKILL.md",
        "hardware/wireless/bluetooth-specialist/SKILL.md",
        "hardware/wireless/nfc-rfid-specialist/SKILL.md",
    ],
    "mcp": [
        "security/mcp-security-auditor/SKILL.md",
        "software/mcp/tool-schema-validator/SKILL.md",
    ],
    "api": [
        "software/api/api-designer/SKILL.md",
        "software/api/migration-expert/SKILL.md",
        "software/api/performance-profiler/SKILL.md",
    ],
    "cli": [
        "software/cli/cli-ux-expert/SKILL.md",
        "software/cli/distribution-expert/SKILL.md",
    ],
    "pipeline": [
        "software/pipeline/pipeline-reliability-expert/SKILL.md",
        "software/pipeline/data-quality-checker/SKILL.md",
    ],
    "archaeology": [],  # gets full discovery suite from common
    "agents": [],  # skill repo archetype — gets common toolkit; no software archetype skills
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SLUG = "{{cookiecutter.project_slug}}"


def _assemble_starter(starter: str) -> Path:
    """Reproduce get_starter_path() assembly without the importlib machinery.

    Returns a temp dir containing the assembled starter (common + overlay).
    Caller is responsible for cleanup.
    """
    tmp = Path(tempfile.mkdtemp(prefix=f"cornerstone-test-{starter}-"))
    target = tmp / starter

    common_src = STARTERS_ROOT / "common" / SLUG
    if common_src.exists():
        shutil.copytree(str(common_src), str(target))
    else:
        target.mkdir(parents=True)

    starter_src = STARTERS_ROOT / starter / SLUG
    if starter_src.exists():
        shutil.copytree(str(starter_src), str(target), dirs_exist_ok=True)

    return tmp


def _skills_dir(assembled: Path, starter: str) -> Path:
    return assembled / starter / ".agents" / "skills"


# ---------------------------------------------------------------------------
# Test 1: Every starter must contain all canonical skills
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_canonical_skills_present(starter: str) -> None:
    """All 21 canonical skills must be present in every assembled starter."""
    tmp = _assemble_starter(starter)
    try:
        skills = _skills_dir(tmp, starter)
        missing = [skill for skill in CANONICAL_SKILLS if not (skills / skill).exists()]
        assert not missing, (
            f"Starter '{starter}' is missing {len(missing)} canonical skill(s):\n"
            + "\n".join(f"  - {s}" for s in missing)
            + "\n\nFix: add the missing skill to common/{{cookiecutter.project_slug}}/.agents/skills/"
        )
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 2: Canonical skills must NOT be duplicated in starter-specific dirs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_no_canonical_skill_duplicated_in_starter(starter: str) -> None:
    """No canonical skill should be duplicated in a starter's own directory.

    If a skill is in both common/ and starter/, the starter's version shadows
    common/ — re-creating the maintenance problem this architecture solves.
    """
    starter_src = STARTERS_ROOT / starter / SLUG / ".agents" / "skills"
    if not starter_src.exists():
        return  # starter has no skills of its own — OK

    duplicated = [skill for skill in CANONICAL_SKILLS if (starter_src / skill).exists()]
    assert not duplicated, (
        f"Starter '{starter}' duplicates {len(duplicated)} canonical skill(s) "
        f"that already live in common/:\n"
        + "\n".join(f"  - {s}" for s in duplicated)
        + "\n\nFix: delete these from the starter directory — common/ owns them."
    )


# ---------------------------------------------------------------------------
# Test 3: Archetype-specific skills are present in their designated starters
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "starter,skills",
    [
        (starter, skills)
        for starter, skills in ARCHETYPE_SKILLS.items()
        if skills  # skip starters with no archetype skills
    ],
)
def test_archetype_skills_present(starter: str, skills: list[str]) -> None:
    """Each starter's own archetype-specific skills must be present."""
    tmp = _assemble_starter(starter)
    try:
        skills_dir = _skills_dir(tmp, starter)
        missing = [s for s in skills if not (skills_dir / s).exists()]
        assert not missing, (
            f"Starter '{starter}' is missing archetype-specific skill(s):\n"
            + "\n".join(f"  - {s}" for s in missing)
            + f"\n\nFix: add to {starter}/{{cookiecutter.project_slug}}/.agents/skills/"
        )
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


# ---------------------------------------------------------------------------
# Test 4: Context routing files present in every assembled starter
# ---------------------------------------------------------------------------

CONTEXT_FILES = [
    ".agents/AGENTS.archaeology.md",
    ".agents/AGENTS.cli.md",
    ".agents/AGENTS.server.md",
]


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_context_routing_files_present(starter: str) -> None:
    """Agent context routing files must be present in every assembled starter."""
    tmp = _assemble_starter(starter)
    try:
        base = tmp / starter
        missing = [f for f in CONTEXT_FILES if not (base / f).exists()]
        assert not missing, (
            f"Starter '{starter}' is missing context routing file(s):\n"
            + "\n".join(f"  - {f}" for f in missing)
            + "\n\nFix: ensure files exist in common/{{cookiecutter.project_slug}}/.agents/"
        )
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)
