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
    ref = pkg_resources.files("cornerstone").joinpath(f"data/starters/{starter_name}")
    with pkg_resources.as_file(ref) as p:
        tmp = Path(tempfile.mkdtemp(prefix="cornerstone-starter-"))
        shutil.copytree(str(p), str(tmp / starter_name))
    return tmp / starter_name
