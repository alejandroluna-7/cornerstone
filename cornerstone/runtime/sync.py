"""Runtime: cornerstone sync — pull declared capabilities from cornerstone-agents repo.

Implements ADR-0029: sparse-checkout-based capability selection.

Each project's .cornerstone file declares which capabilities it needs.
This module resolves those capabilities to git sparse-checkout paths,
clones/updates the agents repo into .agents/_repo/, and copies the
selected skill files into .agents/skills/.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

_AGENTS_REPO_DEFAULT = "https://github.com/deagentic/cornerstone-agents"
_AGENTS_CACHE_DIR = ".agents/_repo"
_AGENTS_SKILLS_DIR = ".agents/skills"

# Capabilities whose integrations are auto-inferred (all pairwise combos)
_INTEGRATION_SEPARATOR = "+"


def _read_marker(project_root: Path) -> dict:
    marker_path = project_root / ".cornerstone"
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _infer_integrations(capabilities: list[str], repo_root: Path) -> list[str]:
    """Return integration names whose both capabilities are declared."""
    integrations_dir = repo_root / "integrations"
    if not integrations_dir.is_dir():
        return []
    active = set(capabilities)
    found = []
    for entry in integrations_dir.iterdir():
        if not entry.is_dir():
            continue
        parts = entry.name.split(_INTEGRATION_SEPARATOR)
        if all(p in active for p in parts):
            found.append(entry.name)
    return sorted(found)


def _sparse_paths(capabilities: list[str], integrations: list[str]) -> list[str]:
    """Resolve capability + integration names to sparse-checkout paths."""
    paths = ["common/"]
    for cap in capabilities:
        paths.append(f"capabilities/{cap}/")
    for intg in integrations:
        paths.append(f"integrations/{intg}/")
    return paths


def _clone_or_update(repo_url: str, ref: str, cache_dir: Path) -> bool:
    """Clone agents repo into cache_dir (or fetch latest if already cloned)."""
    if (cache_dir / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(cache_dir), "fetch", "--depth=1", "origin", ref],
            capture_output=True,
        )
        if result.returncode != 0:
            return False
        subprocess.run(
            ["git", "-C", str(cache_dir), "checkout", "FETCH_HEAD"],
            capture_output=True,
        )
    else:
        cache_dir.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [
                "git",
                "clone",
                "--depth=1",
                "--filter=blob:none",
                "--sparse",
                "--branch",
                ref,
                repo_url,
                str(cache_dir),
            ],
            capture_output=True,
        )
        if result.returncode != 0:
            # Try without --branch (for repos without tags yet — use HEAD)
            result = subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth=1",
                    "--filter=blob:none",
                    "--sparse",
                    repo_url,
                    str(cache_dir),
                ],
                capture_output=True,
            )
            if result.returncode != 0:
                return False
    return True


def _apply_sparse_checkout(cache_dir: Path, paths: list[str]) -> bool:
    result = subprocess.run(
        ["git", "-C", str(cache_dir), "sparse-checkout", "set"] + paths,
        capture_output=True,
    )
    return result.returncode == 0


def _copy_skills(cache_dir: Path, skills_dir: Path) -> int:
    """Copy checked-out files from cache into .agents/skills/. Returns file count."""
    if skills_dir.exists():
        shutil.rmtree(skills_dir)
    skills_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    # Merge all layers flat into .agents/skills/ preserving sub-paths
    for layer in ["common", "capabilities", "integrations"]:
        layer_dir = cache_dir / layer
        if not layer_dir.is_dir():
            continue
        for skill_file in layer_dir.rglob("SKILL.md"):
            # Determine destination path relative to layer root
            rel = skill_file.relative_to(layer_dir)
            dest = skills_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(skill_file, dest)
            count += 1
        # Also copy AGENTS.*.md fragments to .agents/
        for fragment in layer_dir.rglob("AGENTS.*.md"):
            dest = skills_dir.parent / fragment.name
            shutil.copy2(fragment, dest)
    return count


def sync_agents(
    project_root: Path | None = None,
    repo_url: str | None = None,
    ref: str | None = None,
    capabilities: list[str] | None = None,
    verbose: bool = True,
) -> int:
    """Main entry point for cornerstone sync.

    Reads .cornerstone for declared capabilities, resolves integrations,
    sparse-checks out the agents repo, and copies skills into .agents/skills/.

    Returns 0 on success, 1 on failure.
    """
    root = project_root or Path.cwd()
    marker = _read_marker(root)

    effective_caps = capabilities or marker.get("capabilities", ["common"])
    effective_url = repo_url or marker.get("agents_repo", _AGENTS_REPO_DEFAULT)
    effective_ref = ref or marker.get("agents_ref", "main")

    cache_dir = root / _AGENTS_CACHE_DIR
    skills_dir = root / _AGENTS_SKILLS_DIR

    if verbose:
        print(f"[sync] agents repo : {effective_url}@{effective_ref}")
        print(f"[sync] capabilities: {', '.join(effective_caps)}")

    # Step 1: clone / fetch
    ok = _clone_or_update(effective_url, effective_ref, cache_dir)
    if not ok:
        print("[sync] ERROR: could not clone agents repo.", flush=True)
        print(
            "[sync] Hint: check network, or set agents_repo in .cornerstone.",
            flush=True,
        )
        return 1

    # Step 2: infer integrations
    integrations = _infer_integrations(effective_caps, cache_dir)
    if verbose and integrations:
        print(f"[sync] integrations: {', '.join(integrations)}")

    # Step 3: apply sparse checkout
    paths = _sparse_paths(effective_caps, integrations)
    if verbose:
        print(f"[sync] sparse paths: {paths}")
    _apply_sparse_checkout(cache_dir, paths)

    # Step 4: copy into .agents/skills/
    count = _copy_skills(cache_dir, skills_dir)
    if verbose:
        print(f"[sync] copied {count} skill file(s) → {skills_dir}")

    return 0


def _resolve_layers(
    agents_repo_path: Path, capabilities: list[str], integrations: list[str]
) -> list[Path]:
    """Return ordered list of layer directories to copy from."""
    layers: list[Path] = [agents_repo_path / "common"]
    for cap in capabilities:
        cap_dir = agents_repo_path / "capabilities" / cap
        if cap_dir.is_dir():
            layers.append(cap_dir)
    for intg in integrations:
        intg_dir = agents_repo_path / "integrations" / intg
        if intg_dir.is_dir():
            layers.append(intg_dir)
    return layers


def _copy_layer(layer_dir: Path, skills_dir: Path) -> int:
    """Copy SKILL.md files and AGENTS fragments from one layer. Returns count."""
    if not layer_dir.is_dir():
        return 0
    count = 0
    for skill_file in layer_dir.rglob("SKILL.md"):
        rel = skill_file.relative_to(layer_dir)
        dest = skills_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(skill_file, dest)
        count += 1
    for fragment in layer_dir.rglob("AGENTS.*.md"):
        dest = skills_dir.parent / fragment.name
        shutil.copy2(fragment, dest)
    return count


def sync_local(
    agents_repo_path: Path,
    capabilities: list[str],
    project_root: Path | None = None,
    verbose: bool = True,
) -> int:
    """Sync from a local agents repo path (no git clone needed).

    Used by cornerstone new (post-gen hook) and for offline/dev workflows.
    """
    root = project_root or Path.cwd()
    skills_dir = root / _AGENTS_SKILLS_DIR
    integrations = _infer_integrations(capabilities, agents_repo_path)

    if verbose:
        print(f"[sync] local repo  : {agents_repo_path}")
        print(f"[sync] capabilities: {', '.join(capabilities)}")
        if integrations:
            print(f"[sync] integrations: {', '.join(integrations)}")

    if skills_dir.exists():
        shutil.rmtree(skills_dir)
    skills_dir.mkdir(parents=True, exist_ok=True)

    layers = _resolve_layers(agents_repo_path, capabilities, integrations)
    count = sum(_copy_layer(layer_dir, skills_dir) for layer_dir in layers)

    if verbose:
        print(f"[sync] copied {count} skill file(s) → {skills_dir}")
    return 0
