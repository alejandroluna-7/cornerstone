"""Runtime: cornerstone init — write .cornerstone marker for existing projects."""

from __future__ import annotations

import datetime
import json
import subprocess  # nosec B404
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


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(  # nosec B603, B607
        ["git"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def _ensure_adrs_branch(root: Path) -> None:
    """Create the adrs orphan branch via git plumbing (ADR-0092).

    Uses mktree/commit-tree/update-ref so HEAD and the working tree are never
    touched. Fails open: any error prints a warning and returns cleanly.
    """
    # Guard: must be inside a git repo
    res = _run_git(["rev-parse", "--git-dir"], root)
    if res.returncode != 0:
        return

    # Idempotent: local branch already exists
    local = _run_git(["show-ref", "--verify", "--quiet", "refs/heads/adrs"], root)
    if local.returncode == 0:
        return

    # Prefer tracking remote if origin/adrs exists
    remote = _run_git(
        ["show-ref", "--verify", "--quiet", "refs/remotes/origin/adrs"], root
    )
    if remote.returncode == 0:
        fetch = _run_git(["fetch", "origin", "adrs:adrs"], root)
        if fetch.returncode != 0:
            print("  warning: could not fetch origin/adrs — skipping adrs branch setup")
        return

    # Create via plumbing — working-tree-safe (ADR-0092)
    try:
        tree = _run_git(["mktree"], root)
        if tree.returncode != 0:
            raise RuntimeError(tree.stderr.strip())
        tree_sha = tree.stdout.strip()

        commit = subprocess.run(  # nosec B603, B607
            ["git", "commit-tree", tree_sha, "-m", "chore: init ADR ledger (ADR-0092)"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            input="",
        )
        if commit.returncode != 0:
            raise RuntimeError(commit.stderr.strip())
        commit_sha = commit.stdout.strip()

        ref = _run_git(["update-ref", "refs/heads/adrs", commit_sha], root)
        if ref.returncode != 0:
            raise RuntimeError(ref.stderr.strip())

        print("  created: adrs orphan branch (ADR ledger)")
    except RuntimeError as exc:
        print(f"  warning: adrs branch setup skipped — {exc}")


def _read_existing_marker(marker_path: Path) -> dict:
    """Return the parsed .cornerstone dict, or {} if absent or unreadable."""
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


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

        from cornerstone.domain.rtk import init_rtk  # noqa: PLC0415

        init_rtk(scope="project", yes=True)

        agents_md_path = root / "AGENTS.md"
        if not agents_md_path.exists():
            agents_md_path.write_text(DEFAULT_AGENTS_MD, encoding="utf-8")
            print(f"  wrote: {agents_md_path}")

        _ensure_adrs_branch(root)

        return 0
    except OSError as exc:
        print(f"cornerstone init: failed to write {marker_path}: {exc}")
        return 1
