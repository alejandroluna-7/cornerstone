"""Factory: scaffold new projects from starters (ADR-0026 §4, §6)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import yaml

from cornerstone.data import get_starter_path, get_starters_yml_path


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _load_starters(starters_yml: Path) -> dict:
    """Load and return the parsed starters mapping from starters.yml."""
    with open(starters_yml, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data.get("starters", {})


def _count_files(directory: Path) -> int:
    """Return the number of regular files inside *directory* recursively."""
    return sum(1 for p in directory.rglob("*") if p.is_file())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def list_starters_data() -> list[dict]:
    """Return a list of starter dicts with name, description, stack, reference."""
    try:
        starters_yml = get_starters_yml_path()
        starters = _load_starters(starters_yml)
    except Exception:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        return []

    result = []
    for name, spec in starters.items():
        result.append(
            {
                "name": name,
                "description": spec.get("description", ""),
                "stack": spec.get("stack", []),
                "reference": spec.get("reference"),
            }
        )
    return result


def get_starter_schema(starter: str) -> dict:
    """Read and return the cookiecutter.json for the named starter.

    Raises
    ------
    ValueError
        If *starter* is not listed in starters.yml.
    FileNotFoundError
        If the cookiecutter.json file is missing from the starter directory.
    """
    starters_yml = get_starters_yml_path()
    starters = _load_starters(starters_yml)

    if starter not in starters:
        raise ValueError(f"Unknown starter: {starter!r}. Known: {list(starters)}")

    starter_path = get_starter_path(starter)
    schema_file = starter_path / "cookiecutter.json"
    if not schema_file.exists():
        raise FileNotFoundError(
            f"cookiecutter.json not found for starter {starter!r} at {schema_file}"
        )

    with open(schema_file, encoding="utf-8") as fh:
        return json.load(fh)


def scaffold_project(
    starter: str,
    name: str,
    output_dir: str = ".",
) -> dict:
    """Generate a new project from a starter template.

    Parameters
    ----------
    starter:
        Name of the starter (must appear in starters.yml).
    name:
        The ``project_name`` to inject into the template context.
    output_dir:
        Filesystem path where the generated project will be created.

    Returns
    -------
    dict
        ``{status, path, starter, files_created}``

    Raises
    ------
    ValueError
        If *starter* is unknown.
    FileNotFoundError
        If the starter template directory is missing.
    RuntimeError
        If cookiecutter fails.
    """
    from cookiecutter.main import cookiecutter  # lazy import — optional dep

    starters_yml = get_starters_yml_path()
    starters = _load_starters(starters_yml)

    if starter not in starters:
        raise ValueError(f"Unknown starter: {starter!r}. Known: {list(starters)}")

    starter_path = get_starter_path(starter)
    if not starter_path.exists():
        raise FileNotFoundError(f"Starter template directory not found: {starter_path}")

    tmp_parent = starter_path.parent  # tempdir created by get_starter_path
    try:
        # Pre-flight check: GitHub CLI
        import subprocess
        import sys

        _gh_bin = shutil.which("gh") or "gh"
        if (
            subprocess.run(
                [_gh_bin, "auth", "status"], capture_output=True, check=False
            ).returncode
            != 0
        ):
            raise RuntimeError(
                "GitHub CLI not authenticated. Run 'gh auth login' first."
            )

        output_path = Path(
            cookiecutter(
                str(starter_path),
                no_input=True,
                extra_context={"project_name": name},
                output_dir=output_dir,
            )
        )
        files_created = _count_files(output_path)

        # GitOps & LODGE Integration
        try:
            _run_gitops_and_lodge(output_path, starter)
        except Exception as e:  # pylint: disable=broad-exception-caught  # noqa: BLE001
            print(
                f"Warning: Failed to enforce GitOps/LODGE registration: {e}",
                file=sys.stderr,
            )

    finally:
        shutil.rmtree(str(tmp_parent), ignore_errors=True)

    return {
        "status": "ok",
        "path": str(output_path),
        "starter": starter,
        "files_created": files_created,
    }


def _run_gitops_and_lodge(output_path: Path, starter: str) -> None:
    import subprocess
    import sys
    import os
    import urllib.request
    import urllib.error

    _git = shutil.which("git") or "git"
    _gh = shutil.which("gh") or "gh"

    # Read variables
    cfile = output_path / ".cornerstone"
    cvars = {}
    if cfile.exists():
        with open(cfile, encoding="utf-8") as f:
            cvars = json.load(f).get("cookiecutter_vars", {})

    project_slug = cvars.get("project_slug", output_path.name)
    if not re.match(r"^[a-zA-Z0-9_.-]+$", project_slug):
        raise ValueError(f"Invalid project slug {project_slug!r}")
    github_username = cvars.get("github_username", "deagentic")
    org = "deacero"

    # Initialize Git
    subprocess.run([_git, "init"], cwd=str(output_path), check=True)

    # Install Hooks
    hooks_dir = output_path / ".git" / "hooks"
    if hooks_dir.exists():
        commit_msg = hooks_dir / "commit-msg"
        commit_msg.write_text(
            "#!/usr/bin/env bash\n"
            "# cornerstone:adr-gate\n"
            "set -euo pipefail\n"
            "COMMIT_MSG_FILE=$1\n"
            "STAGED=$(git diff --cached --name-only 2>/dev/null || true)\n"
            "NEW_FILES=$(git diff --cached --name-only --diff-filter=A 2>/dev/null || true)\n"
            'COMMIT_MSG=""\n'
            'if [[ -n "${COMMIT_MSG_FILE:-}" ]] && [[ -f "$COMMIT_MSG_FILE" ]]; then\n'
            '  COMMIT_MSG=$(cat "$COMMIT_MSG_FILE")\n'
            "fi\n"
            'cornerstone adr-gate --changed-files "$STAGED" --new-files "$NEW_FILES" --commit-message "$COMMIT_MSG"\n'
        )
        commit_msg.chmod(0o755)

    subprocess.run([_git, "add", "."], cwd=str(output_path), check=True)

    if (
        subprocess.run(
            [_git, "config", "user.name"],
            cwd=str(output_path),
            capture_output=True,
            check=False,
        ).returncode
        != 0
    ):
        subprocess.run(
            [_git, "config", "user.name", "Cornerstone Bot"],
            cwd=str(output_path),
            check=True,
        )
    if (
        subprocess.run(
            [_git, "config", "user.email"],
            cwd=str(output_path),
            capture_output=True,
            check=False,
        ).returncode
        != 0
    ):
        subprocess.run(
            [_git, "config", "user.email", "bot@cornerstone.dev"],
            cwd=str(output_path),
            check=True,
        )

    subprocess.run(
        [_git, "commit", "-m", "chore: initial commit (cornerstone scaffold)"],
        cwd=str(output_path),
        check=True,
    )

    # Create Remote Repo & Push
    repo_name = f"{github_username}/{project_slug}"
    subprocess.run(
        [
            _gh,
            "repo",
            "create",
            repo_name,
            "--private",
            "--source=.",
            "--remote=origin",
            "--push",
        ],
        cwd=str(output_path),
        check=True,
    )

    # Register with LODGE
    lodge_url = os.environ.get("LODGE_URL", "http://localhost:8000")
    lodge_api_key = os.environ.get("LODGE_API_KEY", "")
    if lodge_api_key:
        payload = {
            "slug": project_slug,
            "starter": starter,
            "github_repo": f"github.com/{repo_name}",
            "org": org,
        }
        req = urllib.request.Request(
            f"{lodge_url.rstrip('/')}/api/v1/projects",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {lodge_api_key}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=5):  # nosec B310 — URL from LODGE_URL env var, admin-controlled
                pass
        except urllib.error.URLError as e:
            print(
                f"Warning: Registered repo but failed to notify LODGE: {e}",
                file=sys.stderr,
            )
    else:
        print(
            "Warning: LODGE_API_KEY not set. Skipping LODGE registration.",
            file=sys.stderr,
        )
