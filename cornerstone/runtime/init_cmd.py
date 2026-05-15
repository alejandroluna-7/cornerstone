"""Runtime: cornerstone init — write .cornerstone marker for existing projects."""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from cornerstone import __version__


DEFAULT_AGENTS_MD = """# AGENTS.md — Cornerstone Project
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Core Objective:** Understand, document, build, and evolve this codebase with full traceability.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any architecture.
- **Traceability Mandate:** Document the reasoning behind changes.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| General tasks              | Use standard `common/` skills              |

## 4. Universal Agent Runtime Rules
- **Memory-first:** Before acting, check `output/` and `context/` for prior session state.
- **3-tier model routing:** Trivial tasks (formatting, search) → no LLM; Simple tasks → Haiku; Complex (architecture, review) → Sonnet/Opus.
- **Concurrency mandate:** Run independent sub-tasks in parallel whenever possible.
## 5. GitOps & Commit Policies
- **Gitflow:** Follow Gitflow (main/staging).
- **Semantic Versioning:** Adhere to Semantic Versioning.
- **Commits:** Use Atomic and Conventional Commits.
"""


def _read_existing_marker(marker_path: Path) -> dict:
    """Return the parsed .cornerstone dict, or {} if absent or unreadable."""
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _install_precommit(root: Path) -> None:
    """Install pre-commit hooks if pre-commit is available (ADR-0086)."""
    import subprocess  # nosec B404

    if not (root / ".git").is_dir():
        return
    for args in (
        ["pre-commit", "install", "--install-hooks"],
        ["pre-commit", "install", "--hook-type", "commit-msg"],
    ):
        try:
            subprocess.run(args, cwd=root, check=True, capture_output=True, timeout=30)  # nosec B603, B607
        except FileNotFoundError:
            return  # pre-commit not installed — skip silently
        except Exception:
            return  # best-effort; do not fail init
    print("  installed: pre-commit hooks")


def init_project(project_root: Path | None = None) -> int:
    """Write (or overwrite) the .cornerstone marker in project_root.

    Returns 0 on success, 1 on failure.
    """
    root = project_root or Path.cwd()
    marker_path = root / ".cornerstone"

    prev = _read_existing_marker(marker_path)
    existing_starter = prev.get("starter", "unknown")
    existing_caps = prev.get("capabilities", ["common"])
    existing_agents_repo = prev.get(
        "agents_repo", "https://github.com/deagentic/cornerstone-agents"
    )
    existing_agents_ref = prev.get("agents_ref", "main")
    existing_adoption_stage: str | None = prev.get("adoption_stage")

    marker: dict = {
        "starter": existing_starter,
        "capabilities": existing_caps,
        "agents_repo": existing_agents_repo,
        "agents_ref": existing_agents_ref,
        "cornerstone_version": __version__,
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
    }
    if existing_adoption_stage is not None:
        marker["adoption_stage"] = existing_adoption_stage

    try:
        marker_path.write_text(json.dumps(marker, indent=2), encoding="utf-8")
        print(f"  wrote: {marker_path}")

        from cornerstone.runtime.rtk import init_rtk  # noqa: PLC0415

        init_rtk(scope="project", yes=True)

        agents_md_path = root / "AGENTS.md"
        if not agents_md_path.exists():
            agents_md_path.write_text(DEFAULT_AGENTS_MD, encoding="utf-8")
            print(f"  wrote: {agents_md_path}")

        _install_precommit(root)
        return 0
    except OSError as exc:
        print(f"cornerstone init: failed to write {marker_path}: {exc}")
        return 1
