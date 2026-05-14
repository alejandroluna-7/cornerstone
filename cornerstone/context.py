from __future__ import annotations
import enum
from pathlib import Path


_MARKER_FILE = ".cornerstone"


class ContextMode(enum.Enum):
    FACTORY = "factory"
    RUNTIME = "runtime"


class ContextError(RuntimeError):
    pass


def find_project_root(cwd: Path | None = None) -> Path | None:
    """Walk upward from cwd; return first directory containing .cornerstone."""
    start = Path(cwd or Path.cwd()).resolve()
    for directory in [start, *start.parents]:
        if (directory / _MARKER_FILE).exists():
            return directory
    return None


def find_factory_root(cwd: Path | None = None) -> Path | None:
    """Walk upward from cwd; return first directory containing starters.yml."""
    start = Path(cwd or Path.cwd()).resolve()
    for directory in [start, *start.parents]:
        if (directory / "starters.yml").exists():
            return directory
    return None


_NOT_FOUND_MSG = (
    "Not inside a Cornerstone project or factory.\n"
    "  • To scaffold a new project: pip install git+https://github.com/deagentic/cornerstone"
    " && cornerstone new\n"
    "  • To initialise an existing project: cornerstone init"
)


def _resolved(cwd: Path | None) -> Path:
    return Path(cwd or Path.cwd()).resolve()


def _detect_override(cwd: Path | None, mode_override: str) -> tuple[ContextMode, Path]:
    if mode_override == "factory":
        return ContextMode.FACTORY, find_factory_root(cwd) or _resolved(cwd)
    return ContextMode.RUNTIME, find_project_root(cwd) or _resolved(cwd)


def _detect_by_walk(cwd: Path | None) -> tuple[ContextMode, Path]:
    start = _resolved(cwd)
    for directory in [start, *start.parents]:
        if (directory / _MARKER_FILE).exists():
            return ContextMode.RUNTIME, directory
        if (directory / "starters.yml").exists():
            return ContextMode.FACTORY, directory
    raise ContextError(_NOT_FOUND_MSG)


def detect_context(
    cwd: Path | None = None,
    mode_override: str | None = None,
) -> tuple[ContextMode, Path]:
    """Determine factory vs runtime mode per ADR-0026 §3.2."""
    if mode_override in ("factory", "runtime"):
        return _detect_override(cwd, mode_override)
    return _detect_by_walk(cwd)
