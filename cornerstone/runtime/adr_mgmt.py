"""Runtime: ADR management — init, new, list, link, supersede.

Implements ADR management workflow similar to standard ADR tools.
"""
# pylint: disable=too-many-arguments,too-many-positional-arguments

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

ADR_DIR = "docs/adr"
INDEX_FILE = "index.md"

ADR_FILENAME_RE = re.compile(r"ADR-(\d{4})-(.+)\.md")

ADR_TEMPLATE = """# ADR-NNNN: {title}

**Status:** proposed
**Deciders:**
**Date:** {date}
**Technical Story:**

---

## Context and Problem Statement

[Describe the context and problem statement in 2-3 sentences.
Articulate the problem as a question where possible.]

---

## Decision Drivers

- [driver 1, e.g., a force, facing concern, constraint]
- [driver 2]
- ...

---

## Considered Options

- [option 1]
- [option 2]
- [option 3]
- ...

---

## Decision Outcome

**Chosen option:** "[option N]", because [justification — which driver it satisfies, why alternatives were rejected].

### Positive Consequences

- [improvement, follow-up decision enabled, risk removed, ...]
- ...

### Negative Consequences

- [trade-off accepted, follow-up required, risk introduced, ...]
- ...

---

## Pros and Cons of the Options

### [option 1]

[example | description | pointer to more information]

- Good, because [argument a]
- Good, because [argument b]
- Bad, because [argument c]

### [option 2]

[example | description | pointer to more information]

- Good, because [argument a]
- Bad, because [argument b]

---

## Links

- [Link type] [Link to ADR or external reference]
"""


def _get_adr_dir(project_root: Path) -> Path:
    return project_root / ADR_DIR


def init_adr(project_root: Path) -> int:
    """Initialize the ADR directory and index file."""
    adr_dir = _get_adr_dir(project_root)
    adr_dir.mkdir(parents=True, exist_ok=True)
    index_path = adr_dir / INDEX_FILE
    if not index_path.exists():
        content = "# Architecture Decision Records\n\n| ID | Title | Status | Date |\n|----|-------|--------|------|\n"
        index_path.write_text(content, encoding="utf-8")
        print(f"  initialized: {INDEX_FILE}")
    else:
        print(f"  already initialized: {INDEX_FILE}")
    return 0


def list_adrs(project_root: Path) -> list[dict[str, str]]:
    """List all ADRs in the project."""
    adr_dir = _get_adr_dir(project_root)
    if not adr_dir.is_dir():
        return []

    entries = []
    for path in sorted(adr_dir.glob("ADR-*.md")):
        match = ADR_FILENAME_RE.match(path.name)
        if not match:
            continue
        number = match.group(1)
        title = match.group(2).replace("-", " ").capitalize()

        # Try to parse more info from file
        status = "unknown"
        date = "unknown"
        try:
            content = path.read_text(encoding="utf-8")
            status_match = re.search(r"\*\*Status:\*\*\s*(.+)", content)
            if status_match:
                status = status_match.group(1).strip()
            date_match = re.search(r"\*\*Date:\*\*\s*(.+)", content)
            if date_match:
                date = date_match.group(1).strip()
        except Exception:  # pylint: disable=broad-exception-caught
            pass

        entries.append(
            {
                "number": number,
                "title": title,
                "status": status,
                "date": date,
                "filename": path.name,
            }
        )
    return entries


def new_adr(project_root: Path, title: str) -> int:
    """Create a new ADR with the next available number."""
    adr_dir = _get_adr_dir(project_root)
    adr_dir.mkdir(parents=True, exist_ok=True)

    existing = list_adrs(project_root)
    next_num = 1
    if existing:
        next_num = int(existing[-1]["number"]) + 1

    slug = title.lower().replace(" ", "-").replace("_", "-")
    filename = f"ADR-{next_num:04d}-{slug}.md"
    file_path = adr_dir / filename

    date_str = datetime.date.today().isoformat()
    content = ADR_TEMPLATE.format(title=title, date=date_str).replace(
        "NNNN", f"{next_num:04d}"
    )

    file_path.write_text(content, encoding="utf-8")
    print(f"  created: {ADR_DIR}/{filename}")

    # Update index
    _update_index(
        project_root, f"{next_num:04d}", title, "proposed", date_str, filename
    )
    return 0


def _update_index(
    project_root: Path, number: str, title: str, status: str, date: str, filename: str
) -> None:
    index_path = _get_adr_dir(project_root) / INDEX_FILE
    if not index_path.exists():
        init_adr(project_root)

    line = f"| [ADR-{number}]({filename}) | {title} | {status} | {date} |\n"

    content = index_path.read_text(encoding="utf-8")
    if line not in content:
        index_path.write_text(content + line, encoding="utf-8")
        print(f"  updated: {INDEX_FILE}")


def supersede_adr(project_root: Path, old_id: int, new_id: int) -> int:
    """Mark an old ADR as superseded and the new one as superseding."""
    adr_dir = _get_adr_dir(project_root)

    old_pattern = f"ADR-{old_id:04d}-*.md"
    new_pattern = f"ADR-{new_id:04d}-*.md"

    old_files = list(adr_dir.glob(old_pattern))
    new_files = list(adr_dir.glob(new_pattern))

    if not old_files:
        print(f"Error: ADR-{old_id:04d} not found", file=sys.stderr)
        return 1
    if not new_files:
        print(f"Error: ADR-{new_id:04d} not found", file=sys.stderr)
        return 1

    old_file = old_files[0]
    new_file = new_files[0]

    # Update old ADR
    old_content = old_file.read_text(encoding="utf-8")
    old_content = re.sub(
        r"\*\*Status:\*\*.*",
        f"**Status:** superseded by [ADR-{new_id:04d}]({new_file.name})",
        old_content,
    )
    old_file.write_text(old_content, encoding="utf-8")

    # Update new ADR
    new_content = new_file.read_text(encoding="utf-8")
    link_line = f"- [Supersedes] [ADR-{old_id:04d}]({old_file.name})\n"
    if "## Links" in new_content:
        new_content = new_content.replace("## Links", f"## Links\n\n{link_line}")
    else:
        new_content += f"\n--- \n\n## Links\n\n{link_line}"
    new_file.write_text(new_content, encoding="utf-8")

    print(f"  ADR-{old_id:04d} superseded by ADR-{new_id:04d}")
    _refresh_index(project_root)
    return 0


def _refresh_index(project_root: Path) -> None:
    """Regenerate index.md from existing ADR files and update mkdocs.yml if present."""
    adr_dir = _get_adr_dir(project_root)
    index_path = adr_dir / INDEX_FILE

    header = "# Architecture Decision Records\n\n| ID | Title | Status | Date |\n|----|-------|--------|------|\n"
    adrs = list_adrs(project_root)

    lines = []
    for entry in adrs:
        lines.append(
            f"| [ADR-{entry['number']}]({entry['filename']}) | {entry['title']} | {entry['status']} | {entry['date']} |\n"
        )

    index_path.write_text(header + "".join(lines), encoding="utf-8")
    print(f"  refreshed: {INDEX_FILE}")

    _update_mkdocs_nav(project_root, adrs)


def _update_mkdocs_nav(project_root: Path, adrs: list[dict[str, str]]) -> None:
    """Attempt to update the ADR section in mkdocs.yml navigation."""
    mkdocs_path = project_root / "mkdocs.yml"
    if not mkdocs_path.exists():
        return

    try:
        content = mkdocs_path.read_text(encoding="utf-8")

        # We look for the 'Architecture Decision Records' section
        # Match from header until next nav item at the same indentation level
        pattern = re.compile(
            r"(^\s*-\s*Architecture Decision Records:\s*)\n(.*?)(?=\n\s*-\s*|\Z)",
            re.MULTILINE | re.DOTALL,
        )

        match = pattern.search(content)
        if not match:
            return

        header_line = match.group(1).rstrip()
        base_indent = header_line[: header_line.find("-")]
        child_indent = base_indent + "  "

        new_section = f"{header_line}\n{child_indent}- Index: adr/index.md"
        for entry in adrs:
            label = f"ADR-{entry['number']}: {entry['title']}"
            new_section += f"\n{child_indent}- \"{label}\": adr/{entry['filename']}"

        new_content = content[: match.start()] + new_section + content[match.end() :]
        if new_content != content:
            mkdocs_path.write_text(new_content, encoding="utf-8")
            print("  updated: mkdocs.yml navigation")

    except Exception as exc:  # pylint: disable=broad-exception-caught
        print(f"  Warning: could not update mkdocs.yml ({exc})")
