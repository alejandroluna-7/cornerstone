"""Factory: scaffold new projects from starters (ADR-0026 §4, §6)."""

from __future__ import annotations

import importlib.resources as pkg_resources
import json
import shutil
import tempfile
from pathlib import Path

import yaml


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
# Public path helpers
# ---------------------------------------------------------------------------


def get_starters_yml_path() -> Path:
    """Resolve the bundled starters.yml path via importlib.resources."""
    ref = pkg_resources.files("cornerstone").joinpath("data/starters.yml")
    with pkg_resources.as_file(ref) as p:
        return p


def get_starter_path(starter_name: str) -> Path:
    """Return a real filesystem path to the named starter directory.

    The starter is copied to a temporary directory so that cookiecutter
    can operate on a real path even when the package is inside a zip/wheel.
    Callers are responsible for cleaning up the returned path's parent
    (``path.parent``) after use.
    """
    ref = pkg_resources.files("cornerstone").joinpath(f"data/starters/{starter_name}")
    with pkg_resources.as_file(ref) as p:
        tmp = Path(tempfile.mkdtemp(prefix="cornerstone-starter-"))
        shutil.copytree(str(p), str(tmp / starter_name))
    return tmp / starter_name


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def list_starters_data() -> list[dict]:
    """Return a list of starter dicts with name, description, stack, reference."""
    try:
        starters_yml = get_starters_yml_path()
        starters = _load_starters(starters_yml)
    except Exception:  # noqa: BLE001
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
        output_path = Path(
            cookiecutter(
                str(starter_path),
                no_input=True,
                extra_context={"project_name": name},
                output_dir=output_dir,
            )
        )
        files_created = _count_files(output_path)

        # Trigger initial skill sync (ADR-0029 §4)
        try:
            from cornerstone.runtime.sync import sync_agents  # noqa: PLC0415

            sync_agents(project_root=output_path, verbose=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  Warning: initial skill sync failed ({exc}).")
            print("  Run 'cornerstone sync' manually after setup.")

    finally:
        shutil.rmtree(str(tmp_parent), ignore_errors=True)

    return {
        "status": "ok",
        "path": str(output_path),
        "starter": starter,
        "files_created": files_created,
    }
