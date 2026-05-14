"""Runtime: cornerstone adopt — brownfield migration pipeline (ADR-0055)."""

from __future__ import annotations

import hashlib
import json
import subprocess  # nosec B404
import sys
from pathlib import Path

from cornerstone.logger import get_logger
from cornerstone.runtime.detect import detect_project
from cornerstone.runtime.patterns import match_pattern

logger = get_logger("cornerstone.adopt")

ADOPTION_STAGES = (
    "pre-adoption",
    "phase-4",
    "phase-5",
    "adr-enforced",
    "coverage-enforced",
    "graduated",
)

_MARKER_FILE = ".cornerstone"

_WARN_STAGES = frozenset({"pre-adoption", "phase-4", "phase-5"})

_WARN_GATES: dict[str, list[str]] = {
    "pre-adoption": ["adr-gate", "coverage-gate", "gitops-gate", "commit-gate"],
    "phase-4": ["adr-gate", "coverage-gate", "gitops-gate"],
    "phase-5": ["coverage-gate", "gitops-gate"],
}


def _get_tree_hash(root: Path) -> str:
    """Generate a stable hash of the project tree structure and basic metadata."""
    hasher = hashlib.sha256()
    # Exclude common large/noisy directories and the marker itself
    exclude = {
        ".git",
        ".venv",
        "__pycache__",
        ".agents",
        ".swarm",
        "node_modules",
        _MARKER_FILE,
    }

    for path in sorted(root.rglob("*")):
        if any(part in exclude for part in path.parts):
            continue
        # Hash path and basic stats
        hasher.update(str(path.relative_to(root)).encode())
        if path.is_file():
            # Include mtime and size for better change detection without full read
            stats = path.stat()
            hasher.update(str(stats.st_mtime).encode())
            hasher.update(str(stats.st_size).encode())

    return hasher.hexdigest()


def _read_marker(root: Path) -> dict:
    marker_path = root / _MARKER_FILE
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_marker(root: Path, data: dict) -> None:
    (root / _MARKER_FILE).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )


def set_adoption_stage(root: Path, stage: str) -> None:
    """Write adoption_stage into .cornerstone marker."""
    if stage not in ADOPTION_STAGES:
        raise ValueError(f"Unknown adoption stage: {stage!r}. Valid: {ADOPTION_STAGES}")
    data = _read_marker(root)
    data["adoption_stage"] = stage
    _write_marker(root, data)


def get_adoption_stage(root: Path) -> str | None:
    """Return the current adoption_stage from .cornerstone, or None."""
    return _read_marker(root).get("adoption_stage")


def gates_in_warn_mode(root: Path) -> list[str]:
    """Return gate names still in WARN mode for this project."""
    stage = get_adoption_stage(root)
    if stage not in _WARN_STAGES:
        return []
    return list(_WARN_GATES.get(stage, []))


def is_in_warn_mode(root: Path) -> bool:
    """Return True if any gate is still in WARN mode."""
    return bool(gates_in_warn_mode(root))


def _run_phase1(target: Path) -> dict:
    logger.info("[adopt] Phase 1 — Archaeology")
    findings = detect_project(target)
    logger.info("  language:          %s", findings["language"])
    logger.info("  frameworks:        %s", findings["frameworks"] or "none detected")
    logger.info("  has_tests:         %s", findings["has_tests"])
    logger.info("  has_ci:            %s", findings["has_ci"])
    logger.info("  has_adr:           %s", findings["has_adr"])
    logger.info("  has_rtk:           %s", findings["has_rtk"])
    logger.info("  architecture:      %s", findings["architecture_style"])
    logger.info("  recommended:       %s", findings["recommended_starter"])
    return findings


def _run_phase2(findings: dict) -> dict:
    logger.info("[adopt] Phase 2 — Target Design")

    pattern = match_pattern(findings)
    if pattern:
        logger.info("  ✓ Matched pattern: %s", pattern["id"])

    steps: list[dict] = []

    # Inject pattern-specific steps if available
    if pattern:
        for idx, suggested in enumerate(pattern["target_design"]["suggested_steps"]):
            steps.append(
                {
                    "id": f"pattern-{pattern['id']}-{idx}",
                    "description": suggested,
                    "type": "assisted",
                    "risk": "medium",
                    "agent": "project-adopter",
                    "rationale": f"Suggested by matched pattern: {pattern['id']}",
                }
            )

    if not findings["has_tests"]:
        steps.append(
            {
                "id": "characterization-tests",
                "description": (
                    "Run characterization pipeline: "
                    "software-archeologist → bdd-writer → characterization-tester"
                ),
                "type": "assisted",
                "risk": "low",
                "agent": "software-archeologist",
                "rationale": "No tests found. Green baseline required before any refactoring.",
            }
        )

    if findings["architecture_style"] not in ("hexagonal",):
        steps.append(
            {
                "id": "hexagonal-refactor",
                "description": (
                    f"Refactor from '{findings['architecture_style']}' to hexagonal architecture"
                ),
                "type": "assisted",
                "risk": "high",
                "agent": "refactor-complexity",
                "rationale": "Cornerstone starters use hexagonal architecture (ADR-0013).",
            }
        )

    if not findings["has_ci"]:
        steps.append(
            {
                "id": "ci-scaffold",
                "description": "Scaffold CI pipeline for Cornerstone gates",
                "type": "auto",
                "risk": "low",
                "agent": "gitops-expert",
                "rationale": "No CI found. Cornerstone requires a CI pipeline with gate enforcement.",
            }
        )

    if not findings["has_adr"]:
        steps.append(
            {
                "id": "adr-init",
                "description": "Initialize ADR directory and document existing architecture decisions",
                "type": "assisted",
                "risk": "low",
                "agent": "technical-writer",
                "rationale": "ADR-First mandate requires an ADR directory.",
            }
        )

    if not findings["has_rtk"]:
        steps.append(
            {
                "id": "rtk-init",
                "description": "Initialize RTK (Rust Token Killer) for token-efficient session logs",
                "type": "auto",
                "risk": "low",
                "agent": "cornerstone",
                "rationale": "RTK is mandatory for high-traceability project governance.",
            }
        )

    steps.append(
        {
            "id": "cornerstone-governance",
            "description": "Apply Cornerstone governance (cornerstone update)",
            "type": "auto",
            "risk": "medium",
            "agent": "cornerstone",
            "rationale": "Final step: write .cornerstone marker and graduate gates.",
        }
    )

    plan = {
        "target_starter": findings["recommended_starter"],
        "steps": steps,
        "missing_tests": not findings["has_tests"],
    }
    logger.info("  target_starter:    %s", plan["target_starter"])
    logger.info("  migration_steps:   %s", len(steps))
    return plan


def _display_checkpoint(findings: dict, plan: dict) -> None:
    print("\n" + "=" * 60)
    print("PHASE 3 — HUMAN CHECKPOINT")
    print("=" * 60)
    print("\nCurrent State:")
    print(f"  Language:      {findings['language']}")
    print(f"  Architecture:  {findings['architecture_style']}")
    print(f"  Has tests:     {findings['has_tests']}")
    print(f"  Has CI:        {findings['has_ci']}")
    print(f"  Has ADRs:      {findings['has_adr']}")
    print(f"  Has RTK:       {findings['has_rtk']}")
    print(f"  Cornerstoned:  {findings['has_cornerstone']}")
    print(f"\nTarget starter: {plan['target_starter']}")
    print("\nMigration Steps:")
    for i, step in enumerate(plan["steps"], 1):
        risk_label = f"[{step['risk'].upper()}]"
        print(f"  {i}. {risk_label} {step['description']}")
        print(f"     Type: {step['type']} | Agent: {step['agent']}")
    print()


def _create_adopt_branch(target: Path, branch_name: str) -> bool:
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "checkout", "-b", branch_name],
            cwd=target,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            result2 = subprocess.run(  # nosec B603, B607
                ["git", "checkout", branch_name],
                cwd=target,
                capture_output=True,
                text=True,
                check=False,
            )
            return result2.returncode == 0
        return True
    except FileNotFoundError:
        logger.warning("  ! git not found — skipping branch creation")
        return False


def _run_phase5(target: Path, plan: dict) -> int:
    logger.info("[adopt] Phase 5 — Governance Application")
    from cornerstone.runtime.init_cmd import init_project  # noqa: PLC0415

    rc = init_project(target)
    if rc != 0:
        return rc

    data = _read_marker(target)
    data["starter"] = plan["target_starter"]
    data["adoption_stage"] = "phase-5"
    _write_marker(target, data)

    logger.info(
        "  ✓ .cornerstone written — starter=%s, adoption_stage=phase-5",
        plan["target_starter"],
    )
    logger.info("  ✓ Gates in WARN mode. Run 'cornerstone doctor' to track graduation.")
    return 0


def _load_or_run_archaeology(target: Path, plan_only: bool) -> tuple[dict, dict]:
    """Return (findings, plan) from cache or by running phases 1-2."""
    marker = _read_marker(target)
    current_hash = _get_tree_hash(target)
    cached = (
        marker.get("archaeology_hash") == current_hash
        and "archaeology_findings" in marker
        and "adoption_plan" in marker
    )
    if cached:
        print("[adopt] Tree hash matches cache. Skipping Phase 1 and Phase 2.")
        return marker["archaeology_findings"], marker["adoption_plan"]

    findings = _run_phase1(target)
    plan = _run_phase2(findings)
    if not plan_only:
        marker.update(
            archaeology_hash=current_hash,
            archaeology_findings=findings,
            adoption_plan=plan,
        )
        _write_marker(target, marker)
    return findings, plan


def _confirm(yes: bool, prompt: str) -> bool:
    if yes:
        return True
    return input(prompt).strip().lower() in ("y", "yes")


def _validate_target(target: Path) -> int:
    """Validate target path exists and is a directory."""
    if not target.exists() or not target.is_dir():
        msg = (
            "path does not exist" if not target.exists() else "path is not a directory"
        )
        print(f"cornerstone adopt: {msg}: {target}", file=sys.stderr)
        return 1
    if get_adoption_stage(target) == "graduated":
        logger.info("[adopt] Project is already fully governed. Nothing to do.")
        return 0
    return -1


def _handle_phase4_5(target: Path, plan: dict, yes: bool) -> int:
    """Handle the transition from Phase 4 to Phase 5."""
    if yes or _confirm(False, "Phase 4 complete? Apply governance now? [y/N]: "):
        if yes:
            logger.info(
                "[adopt] --yes flag: skipping interactive Phase 4, applying Phase 5"
            )
        return _run_phase5(target, plan)

    logger.info(
        "[adopt] Phase 5 deferred. Run 'cornerstone adopt <path> --yes' when ready."
    )
    return 0


def adopt_project(
    target: Path,
    plan_only: bool = False,
    yes: bool = False,
    branch: str | None = None,
) -> int:
    """Orchestrate the brownfield adoption pipeline (ADR-0055).

    Returns: 0 success, 1 error, 2 user aborted.
    """
    target = target.resolve()
    rc = _validate_target(target)
    if rc != -1:
        return rc

    logger.info("[adopt] Starting brownfield adoption for: %s", target)
    findings, plan = _load_or_run_archaeology(target, plan_only)

    if plan_only:
        logger.info("[adopt] --plan-only: stopping after Phase 2")
        _display_checkpoint(findings, plan)
        return 0

    _display_checkpoint(findings, plan)

    if not _confirm(yes, "Proceed with adoption? [y/N]: "):
        logger.info("[adopt] Adoption aborted by user.")
        return 2

    branch_name = branch or f"adopt/{target.name}"
    _create_adopt_branch(target, branch_name)
    set_adoption_stage(target, "pre-adoption")

    logger.info("[adopt] Phase 4 — Agent Swarm Handoff")
    logger.info("  Phase 4 is user-piloted. Invoke the 'project-adopter' skill via:")
    logger.info("  cornerstone sync  # ensures project-adopter skill is available")
    logger.info(
        "  Then ask your agent: 'Run the project-adopter skill on this project'"
    )

    return _handle_phase4_5(target, plan, yes)
