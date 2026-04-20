"""Runtime: cornerstone update — retro-compatible template upgrade (ADR-0033)."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from cornerstone.data import get_starter_path


def _read_marker(project_root: Path) -> dict:
    marker_path = project_root / ".cornerstone"
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def run_update(project_root: Path, dry_run: bool = False) -> int:
    """Update project based on latest starter template."""
    marker = _read_marker(project_root)
    starter = marker.get("starter")
    vars_to_use = marker.get("cookiecutter_vars")

    if not starter or not vars_to_use:
        print("[update] ERROR: Project marker .cornerstone missing or incomplete.")
        print("  Try running 'cornerstone doctor --fix' first.")
        return 1

    print(f"[update] Updating project using starter: {starter}...")

    from cookiecutter.main import cookiecutter

    starter_path = get_starter_path(starter)
    # get_starter_path creates a temp dir and returns Path(tempdir) / starter
    # We want to clean up that temp dir after use.
    temp_bundle_dir = starter_path.parent

    try:
        with tempfile.TemporaryDirectory() as gen_dir:
            output_path = Path(
                cookiecutter(
                    str(starter_path),
                    no_input=True,
                    extra_context=vars_to_use,
                    output_dir=gen_dir,
                )
            )
            return _apply_updates(output_path, project_root, dry_run)
    finally:
        if temp_bundle_dir.name.startswith("cornerstone-starter-"):
            shutil.rmtree(str(temp_bundle_dir), ignore_errors=True)


def _is_infra_file(rel_path: Path) -> bool:
    infra_paths = [
        ".github/workflows",
        "tools/",
        ".agents/skills",
        ".claude/settings.json",
        "sonar-project.properties",
    ]
    return any(str(rel_path).startswith(p) for p in infra_paths)


def _process_file(
    source_file: Path, target: Path, rel_path: Path, dry_run: bool
) -> str | None:
    """Process a single file from template. Returns 'new'|'updated'|None."""
    target_file = target / rel_path

    if not target_file.exists():
        if not dry_run:
            # print(f"DEBUG: creating {target_file}")
            target_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, target_file)
        return "new"

    if source_file.read_bytes() != target_file.read_bytes():
        if _is_infra_file(rel_path):
            if not dry_run:
                shutil.copy2(source_file, target_file)
            return "updated"
    return None


def _apply_updates(source: Path, target: Path, dry_run: bool) -> int:
    """Compare generated template with target project and apply changes."""
    print(f"[update] Comparing template at {source.name}...")

    new_files: list[Path] = []
    updated_infra: list[Path] = []

    for source_file in source.rglob("*"):
        if not source_file.is_file():
            continue

        rel_path = source_file.relative_to(source)
        res = _process_file(source_file, target, rel_path, dry_run)
        if res == "new":
            new_files.append(rel_path)
        elif res == "updated":
            updated_infra.append(rel_path)

    _print_results(new_files, updated_infra, dry_run)
    return 0


def _print_new_files(files: list[Path], dry_run: bool) -> None:
    if not files:
        return
    print(f"[update] Added {len(files)} new file(s).")
    if dry_run:
        for f in files:
            print(f"  + {f}")


def _print_updated_infra(files: list[Path], dry_run: bool) -> None:
    if not files:
        return
    print(f"[update] Updated {len(files)} infrastructure file(s).")
    if dry_run:
        for f in files:
            print(f"  M {f}")


def _print_results(
    new_files: list[Path], updated_infra: list[Path], dry_run: bool
) -> None:
    _print_new_files(new_files, dry_run)
    _print_updated_infra(updated_infra, dry_run)

    if not new_files and not updated_infra:
        print("[update] Project is already up-to-date with latest template.")
    elif not dry_run:
        print("[update] Success. Run 'cornerstone sync' to refresh skills.")
