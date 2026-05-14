from __future__ import annotations

import enum
import json
import os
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


def get_llm_config(cwd: Path | None = None) -> tuple[str, str, bool]:
    """Resolve LLM provider and model, per ADR-0053.

    Priority:
      1. Environment variables: CORNERSTONE_AGENT_PROVIDER, CORNERSTONE_AGENT_MODEL
      2. Project configuration (.cornerstone -> agent_provider, agent_model, agent_fallback_enabled)
      3. Defaults: claude, claude-opus-4-6
    """
    provider_env = os.environ.get("CORNERSTONE_AGENT_PROVIDER")
    model_env = os.environ.get("CORNERSTONE_AGENT_MODEL")

    if provider_env and model_env:
        return provider_env.lower(), model_env, False

    provider_proj, model_proj = None, None
    fallback = False
    try:
        _, root = detect_context(cwd)
        marker = root / ".cornerstone"
        if marker.exists():
            data = json.loads(marker.read_text(encoding="utf-8"))
            provider_proj = data.get("agent_provider")
            model_proj = data.get("agent_model")
            fallback = data.get("agent_fallback_enabled", False)
    except (ContextError, json.JSONDecodeError, OSError):
        pass

    provider = provider_env or provider_proj or "claude"
    model = model_env or model_proj or "claude-opus-4-6"

    return provider.lower(), model, fallback
