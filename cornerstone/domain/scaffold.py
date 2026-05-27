"""Factory: scaffold new projects from starters (ADR-0026 §4, §6). # [skip-adr]"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess  # nosec B404
import sys
import urllib.error
from pathlib import Path

import yaml

from cornerstone.data import get_starter_path, get_starters_yml_path
from cornerstone.ports.outbound import (
    GitPort,
    GitHubCliPort,
    HttpPort,
    TemplateEnginePort,
)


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


def scaffold_project(  # pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-locals
    starter: str,
    name: str,
    output_dir: str = ".",
    git_port: GitPort | None = None,
    gh_port: GitHubCliPort | None = None,
    http_port: HttpPort | None = None,
    template_port: TemplateEnginePort | None = None,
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
    git_port:
        Optional GitPort concrete adapter.
    gh_port:
        Optional GitHubCliPort concrete adapter.
    http_port:
        Optional HttpPort concrete adapter.
    template_port:
        Optional TemplateEnginePort concrete adapter.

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
    from cornerstone.adapters.outbound import (
        CookiecutterTemplateEngineAdapter,
        SubprocessGitHubCliAdapter,
        SubprocessGitAdapter,
        UrllibHttpAdapter,
    )

    git_port = git_port or SubprocessGitAdapter()
    gh_port = gh_port or SubprocessGitHubCliAdapter()
    http_port = http_port or UrllibHttpAdapter()
    template_port = template_port or CookiecutterTemplateEngineAdapter()

    starters_yml = get_starters_yml_path()
    starters = _load_starters(starters_yml)

    if starter not in starters:
        raise ValueError(f"Unknown starter: {starter!r}. Known: {list(starters)}")

    starter_path = get_starter_path(starter)
    if not starter_path.exists():
        raise FileNotFoundError(f"Starter template directory not found: {starter_path}")

    tmp_parent = starter_path.parent  # tempdir created by get_starter_path
    try:
        # Pre-flight check: GitHub CLI authentication status
        if not gh_port.is_authenticated():
            raise RuntimeError(
                "GitHub CLI not authenticated. Run 'gh auth login' first."
            )

        output_path = template_port.generate(
            starter_path,
            extra_context={"project_name": name},
            output_dir=Path(output_dir),
            no_input=True,
        )
        files_created = _count_files(output_path)

        # GitOps & LODGE Integration
        try:
            _run_gitops_and_lodge(
                output_path,
                starter,
                git_port=git_port,
                gh_port=gh_port,
                http_port=http_port,
            )
        except (
            ValueError,
            subprocess.SubprocessError,
            OSError,
            KeyError,
            AttributeError,
        ) as e:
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


def _register_with_lodge(
    http_port: HttpPort,
    project_slug: str,
    starter: str,
    github_username: str,
    org: str,
) -> None:
    lodge_url = os.environ.get("LODGE_URL", "http://localhost:8000")
    lodge_api_key = os.environ.get("LODGE_API_KEY", "")
    if not lodge_api_key:
        print(
            "Warning: LODGE_API_KEY not set. Skipping LODGE registration.",
            file=sys.stderr,
        )
        return
    payload = {
        "slug": project_slug,
        "starter": starter,
        "github_repo": f"github.com/{github_username}/{project_slug}",
        "org": org,
    }
    lodge_endpoint = f"{lodge_url.rstrip('/')}/api/v1/projects"
    if not (
        lodge_endpoint.startswith("http://") or lodge_endpoint.startswith("https://")
    ):
        raise ValueError(f"Forbidden LODGE_URL scheme: {lodge_url}")
    status = http_port.post_json(lodge_endpoint, payload, timeout=5)
    if status >= 400:
        raise urllib.error.URLError(f"LODGE returned error status code: {status}")


def _run_gitops_and_lodge(  # pylint: disable=too-many-locals
    output_path: Path,
    starter: str,
    git_port: GitPort,
    gh_port: GitHubCliPort,
    http_port: HttpPort,
) -> None:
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
    git_port.init(output_path)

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

    # Stage files and check/set git configs cleanly using GitPort
    git_port.add_all(output_path)

    if git_port.config_get(output_path, "user.name") is None:
        git_port.config_set(output_path, "user.name", "Cornerstone Bot")

    if git_port.config_get(output_path, "user.email") is None:
        git_port.config_set(output_path, "user.email", "bot@cornerstone.dev")

    git_port.commit(output_path, "chore: initial commit (cornerstone scaffold)")

    # Create Remote Repo & Push via gh_port
    repo_name = f"{github_username}/{project_slug}"
    gh_port.create_repo(
        output_path,
        repo_name,
        private=True,
        source=".",
        remote="origin",
        push=True,
    )

    # Register with LODGE via http_port
    _register_with_lodge(http_port, project_slug, starter, github_username, org)
