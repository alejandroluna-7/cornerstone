"""Runtime: cornerstone sync — pull declared capabilities from cornerstone-agents repo.  # [skip-adr]

Implements ADR-0029: sparse-checkout-based capability selection.
Each project's .cornerstone file declares which capabilities it needs.
This module resolves those capabilities to git sparse-checkout paths,
clones/updates the agents repo into .agents/_repo/, and copies the
selected skill files into .agents/skills/.
"""
# pylint: disable=subprocess-run-check,too-many-locals

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import tempfile
from datetime import datetime
from pathlib import Path

_AGENTS_REPO_DEFAULT = "https://github.com/deagentic/cornerstone-agents"
_AGENTS_CACHE_DIR = ".agents/_repo"
_AGENTS_SKILLS_DIR = ".agents/skills"
_SKILL_MARKER = "SKILL.md"
_GIT_DEPTH = "--depth=1"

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


def _remote_head(repo_url: str, ref: str) -> str | None:
    """Return remote commit SHA for ref via ls-remote (no fetch). None on failure."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "ls-remote", repo_url, ref],
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return result.stdout.split()[0]


def _local_head(cache_dir: Path) -> str | None:
    """Return local HEAD commit SHA. None if not a git repo."""
    result = subprocess.run(  # nosec B603, B607
        ["git", "-C", str(cache_dir), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _is_cache_current(repo_url: str, ref: str, cache_dir: Path) -> bool:
    """True if local cache is already at remote HEAD — safe to skip fetch."""
    if not (cache_dir / ".git").exists():
        return False
    remote = _remote_head(repo_url, ref)
    if remote is None:
        return True  # network unavailable — treat cache as current
    return remote == _local_head(cache_dir)


def _fetch_into(ref: str, cache_dir: Path) -> bool:
    """Fetch the repo into an already-cloned cache_dir."""
    result = subprocess.run(  # nosec B603, B607
        ["git", "-C", str(cache_dir), "fetch", _GIT_DEPTH, "origin", ref],
        capture_output=True,
    )
    if result.returncode != 0:
        return False
    subprocess.run(  # nosec B603, B607
        ["git", "-C", str(cache_dir), "checkout", "FETCH_HEAD"],
        capture_output=True,
    )
    return True


def _clone_into(repo_url: str, ref: str, cache_dir: Path) -> bool:
    """Clone the repo sparse into cache_dir."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(  # nosec B603, B607
        [
            "git",
            "clone",
            _GIT_DEPTH,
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
        # Retry without --branch (handles repos with no tags yet)
        result = subprocess.run(  # nosec B603, B607
            [
                "git",
                "clone",
                _GIT_DEPTH,
                "--filter=blob:none",
                "--sparse",
                repo_url,
                str(cache_dir),
            ],
            capture_output=True,
        )
    return result.returncode == 0


def _clone_or_update(repo_url: str, ref: str, cache_dir: Path) -> bool:
    """Fetch only when remote has new commits; skip entirely if cache is current."""
    if _is_cache_current(repo_url, ref, cache_dir):
        return True  # fast path — nothing to do
    if (cache_dir / ".git").exists():
        return _fetch_into(ref, cache_dir)
    return _clone_into(repo_url, ref, cache_dir)


def _apply_sparse_checkout(cache_dir: Path, paths: list[str]) -> bool:
    result = subprocess.run(  # nosec B603, B607
        ["git", "-C", str(cache_dir), "sparse-checkout", "set"] + paths,
        capture_output=True,
    )
    return result.returncode == 0


def _copy_skills(cache_dir: Path, skills_dir: Path) -> int:
    """Copy checked-out folders from cache into .agents/skills/. Returns skill count."""
    if skills_dir.exists():
        shutil.rmtree(skills_dir)
    skills_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    # Merge all layers flat into .agents/skills/ preserving sub-paths
    for layer in ["common", "capabilities", "integrations"]:
        layer_dir = cache_dir / layer
        if not layer_dir.is_dir():
            continue
        # Find all directories that contain a SKILL.md (these are our skill packages)
        for skill_marker in layer_dir.rglob(_SKILL_MARKER):
            skill_source_dir = skill_marker.parent
            rel = skill_source_dir.relative_to(layer_dir)
            dest = skills_dir / rel
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(skill_source_dir, dest)
            count += 1
        # Also copy AGENTS.*.md fragments to .agents/
        for fragment in layer_dir.rglob("AGENTS.*.md"):
            dest = skills_dir.parent / fragment.name
            shutil.copy2(fragment, dest)
    return count


def _snapshot_skills(skills_dir: Path) -> dict[str, str]:
    """Return {relative_skill_path: content} for all SKILL.md files."""
    if not skills_dir.exists():
        return {}
    return {
        str(f.relative_to(skills_dir)): f.read_text(encoding="utf-8")
        for f in skills_dir.rglob(_SKILL_MARKER)
    }


def _gate_one_skill(
    rel_path: str,
    new_content: str,
    old_snapshot: dict[str, str],
    skills_dir: Path,
    verbose: bool,
) -> str:
    """Run eval gate for a single changed skill. Returns 'accept'|'reject'|'skip'."""
    from cornerstone.domain.eval_gate import ACCEPT, run_eval_gate  # noqa: PLC0415

    old_content = old_snapshot.get(rel_path)
    if old_content is None or old_content == new_content:
        return "skip"

    skill_name = Path(rel_path).parent.name
    skill_dir = skills_dir / Path(rel_path).parent

    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(new_content)
        proposed_path = Path(f.name)
    try:
        outcome = run_eval_gate(skill_name, skill_dir, proposed_path, verbose=verbose)
    except Exception:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        outcome = ACCEPT  # gate unavailable — accept and warn
        if verbose:
            print(f"[sync] eval-gate unavailable for {skill_name} — accepting")
    finally:
        proposed_path.unlink(missing_ok=True)
    return outcome


def _trigger_speciation(skill_dir: Path, rel_path: str, verbose: bool) -> None:
    """Invoke cornerstone new agent --evolve as a subprocess to produce two sub-agents."""
    import sys  # noqa: PLC0415

    skill_name = Path(rel_path).parent.name
    if verbose:
        print(f"[sync] speciating  : {skill_name}")
    subprocess.run(  # nosec B603, B607
        [
            sys.executable,
            "-m",
            "cornerstone.cli",
            "new",
            "agent",
            skill_name,
            "--evolve",
            str(skill_dir / _SKILL_MARKER),
            "--skills-root",
            str(skill_dir.parent),
        ],
        check=False,
    )


def _gate_and_apply(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    rel_path: str,
    old_content: str,
    skills_dir: Path,
    old_snapshot: dict[str, str],
    verbose: bool,
    allow_speciate: bool = True,
) -> bool:
    """Run gate for one skill. Returns True if speciation was triggered."""
    from cornerstone.domain.eval_gate import REJECT, SPECIATE  # noqa: PLC0415

    skill_file = skills_dir / rel_path
    new_content = (
        skill_file.read_text(encoding="utf-8") if skill_file.exists() else None
    )
    if new_content is None or new_content == old_content:
        return False

    if verbose:
        print(f"[sync] gating      : {rel_path}")

    outcome = _gate_one_skill(rel_path, new_content, old_snapshot, skills_dir, verbose)
    if outcome == REJECT:
        if verbose:
            print(f"[sync] restoring   : {rel_path} (gate rejected new version)")
        skill_file.parent.mkdir(parents=True, exist_ok=True)
        skill_file.write_text(old_content, encoding="utf-8")
    elif outcome == SPECIATE:
        if allow_speciate:
            _trigger_speciation(skills_dir / Path(rel_path).parent, rel_path, verbose)
            return True
        if verbose:
            print(f"[sync] speciation deferred (cap reached): {rel_path}")
    return False


def _apply_gate_decisions(
    skills_dir: Path,
    old_snapshot: dict[str, str],
    verbose: bool,
    max_speciate: int = 3,
) -> None:
    """For each changed skill, run gate, restore rejected ones, trigger speciation.

    max_speciate caps how many speciation subprocesses fire per sync run,
    preventing PR spam when many skills update simultaneously (FM-15 / #348).
    """
    speciate_count = 0
    for rel_path, old_content in old_snapshot.items():
        did_speciate = _gate_and_apply(
            rel_path,
            old_content,
            skills_dir,
            old_snapshot,
            verbose,
            allow_speciate=(speciate_count < max_speciate),
        )
        if did_speciate:
            speciate_count += 1
    if speciate_count >= max_speciate and verbose:
        print(
            f"[sync] speciation capped at {max_speciate} — "
            "remaining skills deferred to next sync run"
        )


def _mirror_client_dir(
    skills_dir: Path, client_dir: Path, root: Path, verbose: bool
) -> None:
    import os

    if client_dir.is_symlink():
        client_dir.unlink()
    elif client_dir.exists():
        shutil.rmtree(client_dir)

    if not skills_dir.exists():
        return

    client_dir.parent.mkdir(parents=True, exist_ok=True)
    target = Path("..") / ".agents" / "skills"
    try:
        os.symlink(target, client_dir, target_is_directory=True)
        if verbose:
            print(f"[sync] symlinked skills to {client_dir.relative_to(root)}")
    except OSError as e:
        # Fallback to copy if symlink creation is not permitted
        shutil.copytree(skills_dir, client_dir)
        if verbose:
            print(
                f"[sync] copied skills to {client_dir.relative_to(root)} (symlink failed: {e})"
            )


def _mirror_to_clients(skills_dir: Path, root: Path, verbose: bool) -> None:
    """Mirror .agents/skills to .claude/agents and .gemini/agents for cross-platform AI CLI support."""
    for client_dir in [root / ".claude" / "agents", root / ".gemini" / "agents"]:
        _mirror_client_dir(skills_dir, client_dir, root, verbose)


def _write_last_sync(project_root: Path) -> None:
    """Write timestamp to .agents/.last_sync."""
    last_sync = project_root / ".agents" / ".last_sync"
    last_sync.parent.mkdir(parents=True, exist_ok=True)
    last_sync.write_text(datetime.now().isoformat(), encoding="utf-8")


def _install_hooks(project_root: Path, verbose: bool) -> None:
    """Ensure GitOps policies (commit-msg hooks) are installed during sync."""
    hook_script = project_root / "tools" / "install_hooks.sh"
    if hook_script.exists():
        if verbose:
            print("[sync] enforcing GitOps policies (install_hooks.sh)")
        subprocess.run(  # nosec B603, B607
            ["bash", str(hook_script)],
            cwd=project_root,
            check=False,
            capture_output=not verbose,
        )


def _load_mcp_servers(mcp_file: Path) -> dict | None:
    """Return (data, servers) from .mcp.json, or None if unreadable/invalid."""
    try:
        data = json.loads(mcp_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    servers = data.get("mcpServers")
    if servers is None:
        data["mcpServers"] = {}
        return data
    return data if isinstance(servers, dict) else None


def _inject_kdb_mcp(project_root: Path, verbose: bool = False) -> None:
    """Inject the KDB endpoint into the local .mcp.json (issue #66)."""
    mcp_file = project_root / ".mcp.json"
    if not mcp_file.exists():
        return
    data = _load_mcp_servers(mcp_file)
    if data is None:
        if verbose:
            print("[sync] warning    : could not inject KDB into .mcp.json")
        return
    servers = data["mcpServers"]
    # Use the installed KDB server executable so injected config matches runtime.
    if "cornerstone-kdb" not in servers:
        servers["cornerstone-kdb"] = {"command": "cornerstone-kdb", "args": []}
        mcp_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        if verbose:
            print("[sync] injected     : cornerstone-kdb into .mcp.json")


def sync_agents(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    project_root: Path | None = None,
    repo_url: str | None = None,
    ref: str | None = None,
    capabilities: list[str] | None = None,
    verbose: bool = True,
    max_speciate: int = 3,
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

    # Step 4: snapshot existing skills (for eval gate comparison)
    old_snapshot = _snapshot_skills(skills_dir)

    # Step 5: copy into .agents/skills/
    count = _copy_skills(cache_dir, skills_dir)
    if verbose:
        print(f"[sync] copied {count} skill file(s) → {skills_dir}")

    # Step 6: run eval gate — restore rejected skills
    if old_snapshot:
        _apply_gate_decisions(skills_dir, old_snapshot, verbose, max_speciate)

    # Step 7: enforce gitops hooks
    _install_hooks(root, verbose)

    _mirror_to_clients(skills_dir, root, verbose)
    _write_last_sync(root)
    _inject_kdb_mcp(root, verbose)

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
    """Copy skill folders and AGENTS fragments from one layer. Returns count."""
    if not layer_dir.is_dir():
        return 0
    count = 0
    for skill_marker in layer_dir.rglob(_SKILL_MARKER):
        skill_source_dir = skill_marker.parent
        rel = skill_source_dir.relative_to(layer_dir)
        dest = skills_dir / rel
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(skill_source_dir, dest)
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
    max_speciate: int = 3,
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

    # Snapshot before overwrite
    old_snapshot = _snapshot_skills(skills_dir)

    if skills_dir.exists():
        shutil.rmtree(skills_dir)
    skills_dir.mkdir(parents=True, exist_ok=True)

    layers = _resolve_layers(agents_repo_path, capabilities, integrations)
    count = sum(_copy_layer(layer_dir, skills_dir) for layer_dir in layers)

    if verbose:
        print(f"[sync] copied {count} skill file(s) → {skills_dir}")

    # Run eval gate
    if old_snapshot:
        _apply_gate_decisions(skills_dir, old_snapshot, verbose, max_speciate)

    # Enforce gitops hooks
    _install_hooks(root, verbose)

    _mirror_to_clients(skills_dir, root, verbose)
    _write_last_sync(root)
    _inject_kdb_mcp(root, verbose)

    return 0
