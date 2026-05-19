#!/usr/bin/env python3
"""
bump_version.py — Agentic Semantic Versioning (ADR-0020)

Reads the git commit-msg file, parses the Conventional Commit type,
bumps the version in pyproject.toml, appends a CHANGELOG.md entry,
and stages both files.

Usage (called by .git/hooks/commit-msg):
    python tools/bump_version.py <commit-msg-file>

Bypass:
    Add [skip-semver] to the commit message to skip the bump.
    The bypass is logged to .semver-bypasses.log.
"""

import re
import subprocess  # nosec B404
import sys
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CONVENTIONAL_COMMIT_RE = re.compile(
    r"^(?P<type>[a-z]{1,50})(?:\((?P<scope>[^)]{1,250})\))?(?P<breaking>!)? ?:[ \t]{0,3}(?P<description>.{1,500})",
    re.IGNORECASE,
)

BREAKING_FOOTER_RE = re.compile(r"^BREAKING[- ]CHANGE", re.MULTILINE)

VERSION_RE = re.compile(r'^version\s*=\s*"(\d+)\.(\d+)\.(\d+)"', re.MULTILINE)

BYPASS_TOKEN = "[skip-semver]"  # nosec B105
BYPASS_LOG = ".semver-bypasses.log"

# Bump rules per commit type
BUMP_MAP: dict[str, str] = {
    "feat": "minor",
    "fix": "patch",
    "perf": "patch",
    "refactor": "patch",
    "test": "patch",
    "ci": "patch",
    "build": "patch",
    "skill": "patch",  # ADR-0021: skill files are executable prompt logic
    # No bump:
    "docs": "none",
    "style": "none",
    "chore": "none",
    "revert": "none",
}


# ---------------------------------------------------------------------------
# Version helpers
# ---------------------------------------------------------------------------


def find_version_file(repo_root: Path) -> Path:
    """Return the file containing the canonical version string."""
    cornerstone_cfg = repo_root / ".cornerstone.toml"
    if cornerstone_cfg.exists():
        import tomllib  # Python 3.11+

        with cornerstone_cfg.open("rb") as f:
            cfg = tomllib.load(f)
        rel = cfg.get("version_file", "pyproject.toml")
        return repo_root / rel

    # Fallback order: pyproject.toml → VERSION
    for candidate in ("pyproject.toml", "VERSION"):
        path = repo_root / candidate
        if path.exists():
            return path

    raise FileNotFoundError("No version file found (pyproject.toml or VERSION).")


def read_version(version_file: Path) -> tuple[int, int, int]:
    content = version_file.read_text(encoding="utf-8")
    m = VERSION_RE.search(content)
    if not m:
        # Initialise to 0.0.0 so bump produces 0.1.0 / 0.0.1
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def write_version(version_file: Path, major: int, minor: int, patch: int) -> None:
    old = version_file.read_text(encoding="utf-8")
    new_ver = f'version = "{major}.{minor}.{patch}"'
    new = VERSION_RE.sub(new_ver, old)
    if new == old:
        # No existing version field — append under [project] if pyproject.toml
        if version_file.name == "pyproject.toml":
            new = old.replace("[project]\n", f"[project]\n{new_ver}\n", 1)
        else:
            new = f"{major}.{minor}.{patch}\n"
    version_file.write_text(new, encoding="utf-8")


def bump(major: int, minor: int, patch: int, bump_type: str) -> tuple[int, int, int]:
    if bump_type == "major":
        return (major + 1, 0, 0)
    if bump_type == "minor":
        return (major, minor + 1, 0)
    if bump_type == "patch":
        return (major, minor, patch + 1)
    return (major, minor, patch)  # none


# ---------------------------------------------------------------------------
# CHANGELOG helpers
# ---------------------------------------------------------------------------


def append_changelog(
    repo_root: Path, version: str, commit_type: str, scope: str | None, description: str
) -> None:
    changelog = repo_root / "CHANGELOG.md"
    if not changelog.exists():
        changelog.write_text(
            "# Changelog\n\n"
            "All notable changes to this project will be documented in this file.\n\n"
            "The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).\n"
            "Entries are generated automatically by `tools/bump_version.py`.\n\n---\n\n",
            encoding="utf-8",
        )

    today = date.today().isoformat()
    scope_str = f"({scope})" if scope else ""
    entry = (
        f"## [{version}] — {today}\n\n- `{commit_type}{scope_str}`: {description}\n\n"
    )

    content = changelog.read_text(encoding="utf-8")
    # Insert after the "---" separator line (the first occurrence)
    marker = "---\n\n"
    idx = content.find(marker)
    if idx != -1:
        insert_at = idx + len(marker)
        content = content[:insert_at] + entry + content[insert_at:]
    else:
        content += entry
    changelog.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:  # pylint: disable=too-many-locals
    if len(sys.argv) < 2:
        print("[semver] ERROR: commit-msg file path required.", file=sys.stderr)
        return 1

    commit_msg_file = Path(sys.argv[1])
    commit_msg = commit_msg_file.read_text(encoding="utf-8").strip()

    # Bypass
    if BYPASS_TOKEN in commit_msg:
        bypass_log = Path(BYPASS_LOG)
        with bypass_log.open("a", encoding="utf-8") as f:
            f.write(
                f"{date.today().isoformat()} [skip-semver] bypassed: {commit_msg[:120]}\n"
            )
        print(f"[semver] Version bump skipped ({BYPASS_TOKEN}).", file=sys.stderr)
        return 0

    # Parse conventional commit
    first_line = commit_msg.splitlines()[0]
    m = CONVENTIONAL_COMMIT_RE.match(first_line)
    if not m:
        # Not a conventional commit — atomic check already caught this; just skip silently
        return 0

    commit_type = m.group("type").lower()
    scope = m.group("scope")
    breaking_bang = bool(m.group("breaking"))
    description = m.group("description")
    breaking_footer = bool(BREAKING_FOOTER_RE.search(commit_msg))

    # Determine bump type
    if breaking_bang or breaking_footer:
        bump_type = "major"
    else:
        bump_type = BUMP_MAP.get(commit_type, "none")

    if bump_type == "none":
        print(f"[semver] No version bump for type '{commit_type}'.", file=sys.stderr)
        return 0

    # Find repo root and version file
    repo_root = Path(
        subprocess.check_output(  # nosec B603, B607
            ["git", "rev-parse", "--show-toplevel"], text=True
        ).strip()
    )
    version_file = find_version_file(repo_root)

    # Compute new version
    major, minor, patch = read_version(version_file)
    new_major, new_minor, new_patch = bump(major, minor, patch, bump_type)
    new_version = f"{new_major}.{new_minor}.{new_patch}"
    old_version = f"{major}.{minor}.{patch}"

    if new_version == old_version and (major, minor, patch) != (0, 0, 0):
        print(f"[semver] Version unchanged ({old_version}).", file=sys.stderr)
        return 0

    # Write version and changelog
    write_version(version_file, new_major, new_minor, new_patch)
    append_changelog(repo_root, new_version, commit_type, scope, description)

    # Stage the modified files
    subprocess.run(  # nosec B603, B607
        ["git", "add", str(version_file.relative_to(repo_root)), "CHANGELOG.md"],
        cwd=repo_root,
        check=True,
    )

    print(
        f"[semver] {old_version} → {new_version} ({bump_type} bump, {commit_type})",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
