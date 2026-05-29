"""Domain: register a Cornerstone project in Lodge (ADR-0112)."""

from __future__ import annotations

import json
import re
import subprocess  # nosec B404
import sys
import urllib.error
import urllib.request
from pathlib import Path

from cornerstone.domain.login import load_credentials

_SLUG_RE = re.compile(r"^[a-z0-9_-]+$")
_SLUG_SANITIZE_RE = re.compile(r"[^a-z0-9_-]+")
_ENDPOINT = "/api/v1/projects/init"
_TIMEOUT = 10


def _normalize_slug(name: str) -> str:
    slug = name.lower()
    slug = _SLUG_SANITIZE_RE.sub("-", slug)
    return slug.strip("-")


def _is_valid_slug(slug: str) -> bool:
    return bool(slug and _SLUG_RE.match(slug))


def _read_cornerstone(root: Path) -> dict:
    marker = root / ".cornerstone"
    if not marker.exists():
        return {}
    try:
        return json.loads(marker.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _get_github_repo(root: Path) -> str:
    """Return 'owner/repo' from git remote origin, or empty string."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            return ""
        return _parse_github_repo(result.stdout.strip())
    except (subprocess.TimeoutExpired, OSError):
        return ""


def _parse_github_repo(url: str) -> str:
    """Normalize a git remote URL to 'owner/repo' format."""
    url = url.strip()
    # SSH: git@github.com:owner/repo.git  or  git@github.com-alias:owner/repo
    if "@" in url and ":" in url:
        path_part = url.split(":", 1)[1]
        return path_part.rstrip("/").removesuffix(".git")
    # HTTPS: https://github.com/owner/repo.git
    if "github.com" in url:
        parts = url.rstrip("/").removesuffix(".git").split("github.com/", 1)
        if len(parts) == 2:
            return parts[1]
    return ""


def _post_project(
    server_url: str,
    api_key: str,
    slug: str,
    starter: str,
    github_repo: str,
) -> tuple[int, dict]:
    """POST to Lodge /api/v1/projects/init. Returns (http_status, response_body)."""
    url = f"{server_url.rstrip('/')}{_ENDPOINT}"
    payload = {"slug": slug, "starter": starter, "github_repo": github_repo}
    req = urllib.request.Request(  # nosec B310
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:  # nosec B310
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body
    except urllib.error.HTTPError as e:
        body = {}
        try:
            body = json.loads(e.read().decode("utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
        return e.code, body


def _resolve_metadata(
    root: Path,
    slug: str | None,
    starter: str | None,
    github_repo: str | None,
) -> tuple[str, str, str]:
    """Derive slug, starter, and github_repo from local project context."""
    marker = _read_cornerstone(root)
    resolved_slug = slug or marker.get("slug") or _normalize_slug(root.name)
    resolved_starter = starter or marker.get("starter", "unknown")
    resolved_repo = github_repo if github_repo is not None else _get_github_repo(root)
    return resolved_slug, resolved_starter, resolved_repo


def register_project(
    path: Path | None = None,
    slug: str | None = None,
    starter: str | None = None,
    github_repo: str | None = None,
    server_url: str | None = None,
    api_key: str | None = None,
) -> int:
    """Register the project at `path` in Lodge. Returns CLI exit code."""
    root = path or Path.cwd()

    # Resolve credentials (injected args take priority — useful for tests)
    if not (server_url and api_key):
        creds = load_credentials()
        if not creds:
            print(
                "Error: not authenticated. Run `cornerstone login` first.",
                file=sys.stderr,
            )
            return 1
        server_url, api_key = creds

    slug, starter, github_repo = _resolve_metadata(root, slug, starter, github_repo)

    if not _is_valid_slug(slug):
        print(
            f"Error: invalid slug {slug!r}. "
            "Use only lowercase letters, digits, hyphens and underscores.",
            file=sys.stderr,
        )
        return 1

    print(f"Registering {slug!r} → {server_url} ...")
    status, body = _post_project(server_url, api_key, slug, starter, github_repo)

    if status == 201:
        print(f"✓ Registered: {slug}")
        return 0
    if status == 200:
        print(f"  Already registered: {slug}")
        return 0

    detail = body.get("detail", "unknown error")
    print(f"Error: Lodge returned HTTP {status}: {detail}", file=sys.stderr)
    return 1
