"""Runtime: cornerstone init — write .cornerstone marker for existing projects."""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from cornerstone import __version__


def init_project(project_root: Path | None = None) -> int:
    """Write (or overwrite) the .cornerstone marker in project_root.

    Returns 0 on success, 1 on failure.
    """
    root = project_root or Path.cwd()
    marker_path = root / ".cornerstone"

    existing_starter = "unknown"
    if marker_path.exists():
        try:
            existing = json.loads(marker_path.read_text(encoding="utf-8"))
            existing_starter = existing.get("starter", "unknown")
        except (json.JSONDecodeError, OSError):
            pass

    existing_caps = ["common"]
    existing_agents_repo = "https://github.com/deagentic/cornerstone-agents"
    existing_agents_ref = "master"
    if marker_path.exists():
        try:
            prev = json.loads(marker_path.read_text(encoding="utf-8"))
            existing_caps = prev.get("capabilities", existing_caps)
            existing_agents_repo = prev.get("agents_repo", existing_agents_repo)
            existing_agents_ref = prev.get("agents_ref", existing_agents_ref)
        except (json.JSONDecodeError, OSError):
            pass

    marker = {
        "starter": existing_starter,
        "capabilities": existing_caps,
        "agents_repo": existing_agents_repo,
        "agents_ref": existing_agents_ref,
        "cornerstone_version": __version__,
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
    }

    try:
        marker_path.write_text(json.dumps(marker, indent=2), encoding="utf-8")
        print(f"  wrote: {marker_path}")
        return 0
    except OSError as exc:
        print(f"cornerstone init: failed to write {marker_path}: {exc}")
        return 1
