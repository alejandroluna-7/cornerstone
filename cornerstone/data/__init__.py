"""Data path helpers for Cornerstone starters and agents."""

from __future__ import annotations

import importlib.resources as pkg_resources
import shutil
import tempfile
from pathlib import Path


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
    tmp = Path(tempfile.mkdtemp(prefix="cornerstone-starter-"))
    target = tmp / starter_name

    # 1. Copy common mixin template if it exists
    common_ref = pkg_resources.files("cornerstone").joinpath("data/starters/common")
    try:
        with pkg_resources.as_file(common_ref) as common_p:
            if common_p.exists() and common_p.is_dir():
                shutil.copytree(str(common_p), str(target))
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    # 2. Overlay the specific starter on top
    ref = pkg_resources.files("cornerstone").joinpath(f"data/starters/{starter_name}")
    with pkg_resources.as_file(ref) as p:
        if target.exists():
            shutil.copytree(str(p), str(target), dirs_exist_ok=True)
        else:
            shutil.copytree(str(p), str(target))

    return target
