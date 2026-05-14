"""Runtime: Git Flow CLI wrappers (ADR-0036, ADR-0077)."""

from __future__ import annotations

import argparse
import subprocess  # nosec B404
import sys
import re

# Conservative ref-name regex (ADR-0077): letters/digits/dot/underscore/slash/dash,
# at least one char, no leading dash, no '..' anywhere.
_NAME_RE = re.compile(r"^(?!-)[A-Za-z0-9._/-]+$")
_FLOW_PREFIXES = {"feature": "feature/", "release": "release/", "hotfix": "hotfix/"}


def _current_branch() -> str | None:
    """Return current branch name, or None if detached / git unavailable."""
    res = subprocess.run(  # nosec B603, B607
        ["git", "symbolic-ref", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return None
    branch = res.stdout.strip()
    return branch or None


def _validate_name(name: str, kind: str) -> None:
    """Validate a flow name/version before constructing a refspec (ADR-0077)."""
    if not name:
        print(
            f"Error: empty {kind} name. Pass a name, or check out the "
            f"{_FLOW_PREFIXES[kind]}<name> branch first (ADR-0077).",
            file=sys.stderr,
        )
        sys.exit(2)
    if any(ch.isspace() for ch in name):
        print(
            f"Error: {kind} name {name!r} contains whitespace. "
            f"Git ref names cannot contain spaces (ADR-0036).",
            file=sys.stderr,
        )
        sys.exit(2)
    if ".." in name or not _NAME_RE.match(name):
        print(
            f"Error: {kind} name {name!r} contains invalid characters. "
            f"Allowed: letters, digits, '.', '_', '/', '-' (no leading '-', no '..').",
            file=sys.stderr,
        )
        sys.exit(2)


def _resolve_name(kind: str, name: str | None) -> str:
    """Resolve the effective name for a flow operation (ADR-0077).

    If `name` is provided, validate and return it.
    Otherwise, derive from current branch (must start with the kind's prefix).
    """
    if name is not None:
        _validate_name(name, kind)
        return name
    branch = _current_branch()
    prefix = _FLOW_PREFIXES[kind]
    if branch is None or not branch.startswith(prefix):
        print(
            f"Error: no {kind} name supplied and current branch "
            f"({branch or 'detached HEAD'}) does not start with {prefix!r}.\n"
            f"  Either pass the name explicitly, or `git switch {prefix}<name>` first.\n"
            f"  Policy: ADR-0036, ADR-0077.",
            file=sys.stderr,
        )
        sys.exit(2)
    resolved = branch[len(prefix) :]
    _validate_name(resolved, kind)
    print(f"→ resolved {kind} name from current branch: {resolved}")
    return resolved


def _run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, check=check, capture_output=True, text=True)  # nosec B603, B607
    except subprocess.CalledProcessError as e:
        print(f"Error running '{' '.join(cmd)}'", file=sys.stderr)
        if e.stdout:
            print(e.stdout, file=sys.stderr)
        if e.stderr:
            print(e.stderr, file=sys.stderr)
        sys.exit(e.returncode)


def _check_clean_working_tree() -> None:
    res = _run_cmd(["git", "status", "--porcelain"])
    if res.stdout.strip():
        print(
            "Error: Working tree has uncommitted changes. Please commit or stash them first.",
            file=sys.stderr,
        )
        sys.exit(1)


def _branch_exists(branch: str) -> bool:
    res = _run_cmd(["git", "branch", "--list", branch], check=False)
    return branch in res.stdout


def _ensure_base_branch(branch: str) -> None:
    if not _branch_exists(branch):
        print(f"Error: Base branch '{branch}' does not exist locally.", file=sys.stderr)
        sys.exit(1)


def _get_latest_tag() -> str | None:
    res = _run_cmd(["git", "tag", "--sort=-v:refname"], check=False)
    tags = [t for t in res.stdout.splitlines() if re.match(r"^v?\d+\.\d+\.\d+", t)]
    return tags[0] if tags else None


def _parse_version(v: str) -> tuple[int, int, int]:
    v = v.lstrip("v")
    parts = v.split(".")
    try:
        major = int(parts[0]) if len(parts) > 0 else 0
        minor = int(parts[1]) if len(parts) > 1 else 0
        patch = int(parts[2]) if len(parts) > 2 else 0
        return major, minor, patch
    except ValueError:
        return 0, 0, 1


def _bump_version(version: str | None, level: str) -> str:
    if not version:
        return {"major": "v1.0.0", "minor": "v0.1.0", "patch": "v0.0.1"}.get(
            level, "v0.0.1"
        )

    major, minor, patch = _parse_version(version)

    if level == "major":
        return f"v{major + 1}.0.0"
    if level == "minor":
        return f"v{major}.{minor + 1}.0"
    return f"v{major}.{minor}.{patch + 1}"


def feature_start(name: str) -> None:
    branch = f"feature/{name}"
    _ensure_base_branch("staging")
    print(f"Updating staging and starting feature {branch}...")
    _run_cmd(["git", "checkout", "staging"])
    _run_cmd(["git", "pull", "origin", "staging"], check=False)
    _run_cmd(["git", "checkout", "-b", branch])
    print(f"✓ Switched to a new branch '{branch}'")


def feature_finish(name: str | None = None) -> None:
    name = _resolve_name("feature", name)
    branch = f"feature/{name}"
    print(f"Finishing feature {branch}...")
    _check_clean_working_tree()
    _ensure_base_branch("staging")
    _run_cmd(["git", "checkout", "staging"])
    _run_cmd(["git", "merge", "--no-ff", branch])
    _run_cmd(["git", "branch", "-d", branch])
    print(f"✓ Feature {branch} merged into staging and local branch deleted.")
    print(
        "! Note: ADR-0036 mandates PRs. You may need to push staging or use 'publish' instead if branch protection is active."
    )


def feature_publish(name: str | None = None) -> None:
    name = _resolve_name("feature", name)
    branch = f"feature/{name}"
    print(f"Publishing feature {branch}...")
    _run_cmd(["git", "push", "-u", "origin", branch])
    print(f"✓ Feature {branch} published to origin.")
    print("Next step: Open a Pull Request against 'staging'.")


def release_start(version: str) -> None:
    branch = f"release/{version}"
    _ensure_base_branch("staging")
    print(f"Updating staging and starting release {branch}...")
    _run_cmd(["git", "checkout", "staging"])
    _run_cmd(["git", "pull", "origin", "staging"], check=False)
    _run_cmd(["git", "checkout", "-b", branch])
    print(f"✓ Switched to a new branch '{branch}'")


def release_finish(version: str | None = None) -> None:
    version = _resolve_name("release", version)
    branch = f"release/{version}"
    print(f"Finishing release {branch}...")
    _check_clean_working_tree()
    _ensure_base_branch("main")
    _ensure_base_branch("staging")

    # Merge to main
    _run_cmd(["git", "checkout", "main"])
    _run_cmd(["git", "merge", "--no-ff", branch])
    _run_cmd(["git", "tag", "-a", version, "-m", f"Release {version}"])

    # Merge to staging
    _run_cmd(["git", "checkout", "staging"])
    _run_cmd(["git", "merge", "--no-ff", branch])

    _run_cmd(["git", "branch", "-d", branch])
    print(f"✓ Release {branch} merged into main and staging, and tagged as {version}.")
    print(
        "! Note: ADR-0036 mandates PRs. You may need to push tags manually, or use 'publish' to open a PR."
    )


def release_publish(version: str | None = None) -> None:
    version = _resolve_name("release", version)
    branch = f"release/{version}"
    print(f"Publishing release {branch}...")
    _run_cmd(["git", "push", "-u", "origin", branch])
    print(f"✓ Release {branch} published to origin.")
    print("Next step: Open Pull Requests against 'main' and 'staging'.")


def hotfix_start(version: str) -> None:
    branch = f"hotfix/{version}"
    _ensure_base_branch("main")
    print(f"Updating main and starting hotfix {branch}...")
    _run_cmd(["git", "checkout", "main"])
    _run_cmd(["git", "pull", "origin", "main"], check=False)
    _run_cmd(["git", "checkout", "-b", branch])
    print(f"✓ Switched to a new branch '{branch}'")


def hotfix_finish(version: str | None = None) -> None:
    version = _resolve_name("hotfix", version)
    branch = f"hotfix/{version}"
    print(f"Finishing hotfix {branch}...")
    _check_clean_working_tree()
    _ensure_base_branch("main")
    _ensure_base_branch("staging")

    # Merge to main
    _run_cmd(["git", "checkout", "main"])
    _run_cmd(["git", "merge", "--no-ff", branch])
    _run_cmd(["git", "tag", "-a", version, "-m", f"Hotfix {version}"])

    # Merge to staging
    _run_cmd(["git", "checkout", "staging"])
    _run_cmd(["git", "merge", "--no-ff", branch])

    _run_cmd(["git", "branch", "-d", branch])
    print(f"✓ Hotfix {branch} merged into main and staging, and tagged as {version}.")
    print(
        "! Note: ADR-0036 mandates PRs. You may need to push tags manually, or use 'publish' to open a PR."
    )


def hotfix_publish(version: str | None = None) -> None:
    version = _resolve_name("hotfix", version)
    branch = f"hotfix/{version}"
    print(f"Publishing hotfix {branch}...")
    _run_cmd(["git", "push", "-u", "origin", branch])
    print(f"✓ Hotfix {branch} published to origin.")
    print("Next step: Open Pull Requests against 'main' and 'staging'.")


def flow_init() -> None:
    print("Initializing Cornerstone Git Flow...")
    for branch in ["main", "staging"]:
        if not _branch_exists(branch):
            print(f"Creating local {branch} branch...")
            _run_cmd(["git", "branch", branch])
    print("✓ Git Flow initialized. Base branches 'main' and 'staging' exist.")


def _handle_tag(args: argparse.Namespace) -> int:
    action = getattr(args, "flow_action", None)
    latest = _get_latest_tag()
    if action == "latest":
        if latest:
            print(latest)
            return 0
        print("No semantic version tags found.", file=sys.stderr)
        return 1
    if action == "bump":
        print(_bump_version(latest, args.level))
    return 0


def main(args: argparse.Namespace) -> int:
    target = args.flow_command
    if target == "init":
        flow_init()
        return 0

    if target == "tag":
        return _handle_tag(args)

    action = getattr(args, "flow_action", None)
    name = getattr(args, "name", None)
    bump = getattr(args, "bump", None)

    if bump and target in ("release", "hotfix") and action == "start":
        name = _bump_version(_get_latest_tag(), bump)

    if not name:
        print("Error: you must specify a name/version or use --bump", file=sys.stderr)
        return 1

    from typing import Any

    dispatch: dict[str, dict[str, Any]] = {
        "feature": {
            "start": feature_start,
            "finish": feature_finish,
            "publish": feature_publish,
        },
        "release": {
            "start": release_start,
            "finish": release_finish,
            "publish": release_publish,
        },
        "hotfix": {
            "start": hotfix_start,
            "finish": hotfix_finish,
            "publish": hotfix_publish,
        },
    }

    if target in dispatch and action in dispatch[target]:
        dispatch[target][action](name)
        return 0

    print(f"Unknown flow target or action: {target} {action}", file=sys.stderr)
    return 1
