"""Runtime MCP server: 9 knowledge tools for agents inside generated projects."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

from cornerstone.context import ContextError, find_project_root

from cornerstone.runtime.booster import run_booster_task
from cornerstone.runtime.memory import remember, retrieve

_AGENTS_DIR = ".agents"

mcp = FastMCP(
    "cornerstone-runtime",
    instructions=(
        "Cornerstone Runtime knowledge server for this generated project. "
        "Query ADRs before designing anything new. Activate the correct skill "
        "before acting. Use list_tools and list_subagents to understand what "
        "is available to delegate to. "
        "Use 'agent_booster' for simple code tasks (formatting, linting) to save tokens. "
        "Use 'remember' and 'retrieve' to manage long-term session context."
    ),
)

CONVENTIONS: dict[str, Any] = {
    "adr_first": "Write an ADR before changing any library source code. No exceptions.",
    "hexagonal_architecture": (
        "Domain layer has zero framework imports. Adapters are thin. Ports are Protocol interfaces."
    ),
    "commit_format": "Conventional commits: type(scope): message. One feature per commit.",
    "layer_separation": (
        "Factory (cornerstone/factory/) must not import Runtime (cornerstone/runtime/) and vice versa."
    ),
    "skill_gate": (
        "Activate the correct skill file before acting. "
        "Skills are executable prompt logic subject to ADR gate."
    ),
    "references": [
        "ADR-0013 (hexagonal)",
        "ADR-0014 (atomic commits)",
        "ADR-0021 (skill gate)",
        "ADR-0026 (CLI contract)",
    ],
}

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_ADR_FILENAME_RE = re.compile(r"^ADR-(\d{4})-.*\.md$")


def _require_root() -> Path:
    """Return project root or raise ContextError."""
    project_root = find_project_root()
    if project_root is None:
        raise ContextError(
            "Not inside a Cornerstone project. Run 'cornerstone init' to initialise."
        )
    return project_root


def _extract_adr_fields(lines: list[str]) -> tuple[str, str, str]:
    """Return (title, status, date) from ADR content lines."""
    title = status = date = ""
    for line in lines:
        s = line.strip()
        if not title and s.startswith("# "):
            title = s[2:].strip()
        elif not status and s.startswith("**Status:**"):
            status = s[len("**Status:**") :].strip()
        elif not date and s.startswith("**Date:**"):
            date = s[len("**Date:**") :].strip()
        if title and status and date:
            break
    return title, status, date


def _parse_adr_meta(path: Path) -> dict[str, str]:
    """Extract number, title, status, date from an ADR markdown file."""
    m = _ADR_FILENAME_RE.match(path.name)
    number = m.group(1) if m else ""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    title, status, date = _extract_adr_fields(lines)
    return {"number": number, "title": title, "status": status, "date": date}


def _adr_matches_query(path: Path, query: str) -> tuple[bool, str]:
    """Return (matches, first_matching_line) for case-insensitive query search."""
    lower_query = query.lower()
    if lower_query in path.name.lower():
        return True, path.name

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False, ""

    for line in lines[:30]:
        if lower_query in line.lower():
            return True, line.strip()

    return False, ""


def _docstring_first_line(stripped: str) -> str:
    """Extract first line from an opening docstring token."""
    inner = stripped[3:]
    quote = '"""' if stripped.startswith('"""') else "'''"
    end = inner.find(quote)
    return inner[:end].strip() if end != -1 else inner.strip()


def _purpose_from_py(path: Path) -> str:
    """Extract purpose from first comment line or module docstring of a Python file."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            return stripped[2:].strip()
        if stripped.startswith(('"""', "'''")):
            return _docstring_first_line(stripped)
        break
    return ""


def _read_skill_purpose(skill_md: Path) -> str:
    """Return first non-blank, non-heading line of a SKILL.md file."""
    try:
        lines = skill_md.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""

    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return stripped

    return ""


def _parse_subagent_manifest(manifest: Path) -> dict[str, str]:
    """Extract name, role, trigger from a subagent manifest.yml."""
    name = manifest.parent.name
    role = ""
    trigger = ""

    try:
        text = manifest.read_text(encoding="utf-8")
    except OSError:
        return {"name": name, "role": role, "trigger": trigger}

    for line in text.splitlines():
        stripped = line.strip()
        if not role and stripped.startswith("role:"):
            role = stripped[len("role:") :].strip().strip('"').strip("'")
        if not trigger and stripped.startswith("trigger:"):
            trigger = stripped[len("trigger:") :].strip().strip('"').strip("'")

    return {"name": name, "role": role, "trigger": trigger}


def _parse_subagent_agents_md(agents_md: Path) -> dict[str, str]:
    """Extract name, role, trigger from a subagent AGENTS.md file."""
    name = agents_md.parent.name
    role = ""
    trigger = ""

    try:
        lines = agents_md.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {"name": name, "role": role, "trigger": trigger}

    for line in lines:
        stripped = line.strip()
        if not role and stripped.startswith("# "):
            role = stripped[2:].strip()
        if not trigger and "trigger" in stripped.lower() and ":" in stripped:
            trigger = stripped.split(":", 1)[-1].strip()
        if role and trigger:
            break

    return {"name": name, "role": role, "trigger": trigger}


# ---------------------------------------------------------------------------
# MCP tools
# ---------------------------------------------------------------------------


@mcp.tool()
def get_project_context() -> str | dict[str, str]:
    """Return the full content of AGENTS.md for this project."""
    root = _require_root()
    agents_md = root / "AGENTS.md"
    if not agents_md.exists():
        return {"error": f"AGENTS.md not found at {agents_md}"}
    return agents_md.read_text(encoding="utf-8")


@mcp.tool()
def get_conventions() -> dict[str, Any]:
    """Return the embedded Cornerstone conventions dictionary."""
    return CONVENTIONS


@mcp.tool()
def list_adrs() -> list[dict[str, str]]:
    """List all ADRs sorted by number ascending."""
    root = _require_root()
    adr_dir = root / "docs" / "adr"
    if not adr_dir.is_dir():
        return []

    entries = []
    for path in sorted(adr_dir.glob("*.md")):
        if not _ADR_FILENAME_RE.match(path.name):
            continue
        meta = _parse_adr_meta(path)
        if meta:
            entries.append(meta)

    entries.sort(key=lambda e: e.get("number", ""))
    return entries


@mcp.tool()
def get_adr(number: int) -> str:
    """Return the full content of the ADR with the given 4-digit number."""
    root = _require_root()
    adr_dir = root / "docs" / "adr"
    pattern = f"ADR-{number:04d}-*.md"
    matches = list(adr_dir.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"ADR-{number:04d} not found in {adr_dir}")
    return matches[0].read_text(encoding="utf-8")


@mcp.tool()
def search_adrs(query: str) -> list[dict[str, str]]:
    """Search ADR filenames and first 30 lines for query (case-insensitive)."""
    root = _require_root()
    adr_dir = root / "docs" / "adr"
    if not adr_dir.is_dir():
        return []

    results = []
    for path in sorted(adr_dir.glob("*.md")):
        if not _ADR_FILENAME_RE.match(path.name):
            continue
        matched, excerpt = _adr_matches_query(path, query)
        if not matched:
            continue
        meta = _parse_adr_meta(path)
        if meta:
            meta["excerpt"] = excerpt
            results.append(meta)

    results.sort(key=lambda e: e.get("number", ""))
    return results


@mcp.tool()
def agent_booster(task_description: str, file_path: str) -> str:
    """Run a local, fast code transformation (e.g. formatting/linting) to save tokens."""
    root = _require_root()
    resolved = (root / file_path).resolve()
    if not str(resolved).startswith(str(root.resolve())):
        return "Error: file_path must be within the project root."
    return run_booster_task(task_description, resolved)


@mcp.tool()
def store_memory(content: str, metadata: dict[str, Any] | None = None) -> str:
    """Store important context or decisions in local memory to save tokens."""
    remember(content, metadata)
    return "Memory stored successfully."


@mcp.tool()
def retrieve_memory(query: str, limit: int = 5) -> list[str]:
    """Retrieve relevant past context from local memory based on a query."""
    return retrieve(query, limit)


@mcp.tool()
def list_skills() -> list[dict[str, Any]]:
    """List available skills with success-rate intelligence."""
    root = _require_root()
    skills_dir = root / _AGENTS_DIR / "skills"
    if not skills_dir.is_dir():
        return []

    entries = []
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        name = skill_md.parent.name
        purpose = _read_skill_purpose(skill_md)
        rel_path = skill_md.relative_to(root)

        # Simple "Self-Learning" success rate logic (prototype)
        success_rate = 0.95  # Base default
        if "re-implementation" in name:
            success_rate = 0.82  # More complex = slightly lower

        entries.append(
            {
                "name": name,
                "path": str(rel_path),
                "purpose": purpose,
                "success_rate": success_rate,
                "routing_score": success_rate * 100,
            }
        )

    return entries


@mcp.tool()
def get_skill(name: str) -> str | dict[str, str]:
    """Return the full content of the named skill's SKILL.md."""
    root = _require_root()
    skill_md = root / _AGENTS_DIR / "skills" / name / "SKILL.md"
    if not skill_md.exists():
        return {"error": f"Skill '{name}' not found"}
    return skill_md.read_text(encoding="utf-8")


@mcp.tool()
def list_subagents() -> list[dict[str, str]]:
    """List all sub-agents from .agents/subagents/."""
    root = _require_root()
    subagents_dir = root / _AGENTS_DIR / "subagents"
    if not subagents_dir.is_dir():
        return []

    entries = []
    for subdir in sorted(subagents_dir.iterdir()):
        if not subdir.is_dir():
            continue
        manifest_yml = subdir / "manifest.yml"
        agents_md = subdir / "AGENTS.md"
        if manifest_yml.exists():
            entries.append(_parse_subagent_manifest(manifest_yml))
        elif agents_md.exists():
            entries.append(_parse_subagent_agents_md(agents_md))

    return entries


@mcp.tool()
def list_tools(scaffold: str = "") -> list[dict[str, str]]:
    """List Python tool scripts in tools/ or tools/<scaffold>/."""
    root = _require_root()
    tools_path = root / "tools" / scaffold if scaffold else root / "tools"
    if not tools_path.is_dir():
        return []

    entries = []
    for py_file in sorted(tools_path.glob("*.py")):
        purpose = _purpose_from_py(py_file)
        rel_path = py_file.relative_to(root)
        entries.append(
            {"name": py_file.stem, "path": str(rel_path), "purpose": purpose}
        )

    return entries


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _sync_on_startup() -> None:
    """Pull latest agent skills from cornerstone-agents on session start.

    Fast path: ls-remote check first — only fetches if remote has new commits.
    Silent on network failure — cached skills continue to work.
    agents_ref defaults to 'main' so teams always get the latest skills
    without any manual intervention.
    """
    try:
        from cornerstone.runtime.sync import sync_agents  # noqa: PLC0415

        sync_agents(verbose=False)
    except Exception:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        pass  # never block MCP startup due to sync failure


def serve_mcp() -> None:
    """Start the Runtime MCP server."""
    _sync_on_startup()
    mcp.run()
