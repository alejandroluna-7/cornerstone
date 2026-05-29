#!/usr/bin/env python3
"""
Idempotent SonarQube → GitHub Issues sync tool.

Usage:
    python3 tools/sonar_sync.py [--dry-run] [--severity BLOCKER,CRITICAL]

Env vars required:
    SONAR_TOKEN       SonarQube API token
    SONAR_HOST_URL    e.g. https://snr.kronosb.com
    SONAR_PROJECT_KEY e.g. DAGENTIC-CornerStone
    GH_REPO           e.g. deagentic/cornerstone

Idempotency: uses <!-- sq-key: {key} --> HTML comment in issue body.
See ADR-0067 for architecture rationale.
"""

import argparse
import json
import os
import re
import subprocess  # nosec B404
import sys
import time
from typing import Optional

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

SONAR_HOST = os.environ.get("SONAR_HOST_URL", "https://snr.kronosb.com").rstrip("/")
SONAR_PROJECT = os.environ.get("SONAR_PROJECT_KEY", "DAGENTIC-CornerStone")
SONAR_TOKEN = os.environ.get("SONAR_TOKEN", "")
GH_REPO = os.environ.get("GH_REPO", "deagentic/cornerstone")
REPO_ROOT = os.environ.get(
    "REPO_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

SEVERITY_ORDER = {"BLOCKER": 0, "CRITICAL": 1, "MAJOR": 2, "MINOR": 3, "INFO": 4}
TYPE_LABEL_MAP = {
    "BUG": "bug",
    "VULNERABILITY": "security",
    "CODE_SMELL": "code-quality",
}
SEVERITY_LABEL_MAP = {
    "BLOCKER": "severity:blocker",
    "CRITICAL": "severity:critical",
    "MAJOR": "severity:major",
    "MINOR": "severity:minor",
    "INFO": "severity:info",
}
LABEL_COLORS = {
    "sonarqube": "0075ca",
    "bug": "d73a4a",
    "security": "e4e669",
    "code-quality": "cfd3d7",
    "severity:blocker": "b60205",
    "severity:critical": "d93f0b",
    "severity:major": "e99695",
    "severity:minor": "f9d0c4",
    "severity:info": "bfd4f2",
}

# ---------------------------------------------------------------------------
# GitHub helpers (uses gh CLI — no token management in script)
# ---------------------------------------------------------------------------


def gh_raw(*args) -> str:
    result = subprocess.run(  # nosec B603, B607
        ["gh"] + list(args), capture_output=True, text=True, cwd=REPO_ROOT
    )
    return result.stdout.strip()


def ensure_labels(dry_run: bool) -> None:
    existing_raw = gh_raw(
        "label", "list", "--repo", GH_REPO, "--json", "name", "--limit", "200"
    )
    existing = {lbl["name"] for lbl in json.loads(existing_raw or "[]")}
    for name, color in LABEL_COLORS.items():
        if name not in existing:
            print(f"  [label] creating: {name}")
            if not dry_run:
                subprocess.run(  # nosec B603, B607
                    [
                        "gh",
                        "label",
                        "create",
                        name,
                        "--repo",
                        GH_REPO,
                        "--color",
                        color,
                        "--force",
                    ],
                    capture_output=True,
                    cwd=REPO_ROOT,
                )


def get_existing_sq_issues() -> dict[str, int]:
    """Return {sq_key: gh_issue_number} for all SQ-synced open issues."""
    raw = gh_raw(
        "issue",
        "list",
        "--repo",
        GH_REPO,
        "--label",
        "sonarqube",
        "--state",
        "open",
        "--limit",
        "500",
        "--json",
        "number,body",
    )
    result: dict[str, int] = {}
    for issue in json.loads(raw or "[]"):
        m = re.search(r"<!--\s*sq-key:\s*([\w\-]+)\s*-->", issue.get("body", ""))
        if m:
            result[m.group(1)] = issue["number"]
    return result


# ---------------------------------------------------------------------------
# SonarQube helpers
# ---------------------------------------------------------------------------


def sonar_get(path: str, params: dict) -> dict:
    resp = requests.get(
        f"{SONAR_HOST}/api/{path}", auth=(SONAR_TOKEN, ""), params=params, timeout=30
    )
    resp.raise_for_status()
    return resp.json()


def fetch_all_open_issues(severity_filter: Optional[list[str]] = None) -> list[dict]:
    issues: list[dict] = []
    page = 1
    while True:
        params: dict = {
            "projectKeys": SONAR_PROJECT,
            "statuses": "OPEN,CONFIRMED",
            "ps": 500,
            "p": page,
        }
        if severity_filter:
            params["severities"] = ",".join(severity_filter)
        data = sonar_get("issues/search", params)
        batch = data.get("issues", [])
        issues.extend(batch)
        if len(issues) >= data.get("total", 0) or not batch:
            break
        page += 1
    return issues


# ---------------------------------------------------------------------------
# Git blame & author resolution
# ---------------------------------------------------------------------------

_blame_cache: dict[tuple, Optional[str]] = {}
_login_cache: dict[str, Optional[str]] = {}


def _blame_porcelain(filepath: str, line: int) -> list[str]:
    key = (filepath, line, "raw")
    if key in _blame_cache:
        return _blame_cache[key]  # type: ignore[return-value]
    abs_path = os.path.join(REPO_ROOT, filepath)
    if not os.path.exists(abs_path):
        _blame_cache[key] = []
        return []
    result = subprocess.run(  # nosec B603, B607
        ["git", "blame", "-L", f"{line},{line}", "--porcelain", filepath],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    lines = result.stdout.splitlines()
    _blame_cache[key] = lines  # type: ignore[assignment]
    return lines


def git_blame_sha(filepath: str, line: int) -> Optional[str]:
    lines = _blame_porcelain(filepath, line)
    if not lines:
        return None
    sha = lines[0].split()[0]
    return sha if not all(c == "0" for c in sha) else None


def git_blame_email(filepath: str, line: int) -> Optional[str]:
    for blame_line in _blame_porcelain(filepath, line):
        if blame_line.startswith("author-mail"):
            return blame_line.split("<")[1].rstrip(">").strip()
    return None


def resolve_github_login(sha: Optional[str]) -> Optional[str]:
    if not sha:
        return None
    if sha in _login_cache:
        return _login_cache[sha]
    raw = gh_raw("api", f"/repos/{GH_REPO}/commits/{sha}", "--jq", ".author.login")
    login = raw if raw and raw != "null" else None
    _login_cache[sha] = login
    return login


# ---------------------------------------------------------------------------
# Issue body / title builders
# ---------------------------------------------------------------------------


def component_to_path(component: str) -> str:
    return component.split(":", 1)[-1] if ":" in component else component


def build_title(issue: dict) -> str:
    severity = issue.get("severity", "UNKNOWN")
    message = issue.get("message", "")[:80]
    path = component_to_path(issue.get("component", ""))
    short = "/".join(path.split("/")[-2:]) if "/" in path else path
    line = issue.get("line", "?")
    return f"[SonarQube][{severity}] {message} — {short}:{line}"


def build_body(issue: dict, login: Optional[str], email: Optional[str]) -> str:
    key = issue["key"]
    path = component_to_path(issue.get("component", ""))
    line = issue.get("line", "?")
    severity = issue.get("severity", "UNKNOWN")
    itype = issue.get("type", "UNKNOWN")
    rule = issue.get("rule", "")
    message = issue.get("message", "")
    date = issue.get("creationDate", "")[:10]

    if login:
        author = f"@{login}"
    elif email:
        author = f"{email} _(no linked GitHub account)_"
    else:
        author = "_unknown — file not found in HEAD_"

    sonar_url = (
        f"{SONAR_HOST}/project/issues?id={SONAR_PROJECT}&issues={key}&open={key}"
    )
    gh_url = f"https://github.com/{GH_REPO}/blob/master/{path}#L{line}"

    return f"""## SonarQube Issue

<!-- sq-key: {key} -->

| Field | Value |
|-------|-------|
| **Severity** | {severity} |
| **Type** | {itype} |
| **Rule** | `{rule}` |
| **File** | `{path}:{line}` |
| **Detected** | {date} |

**Responsible (git blame):** {author}

### Description

{message}

### Links

- [View in SonarQube]({sonar_url})
- [Source file]({gh_url})
"""


def create_issue(
    issue: dict, login: Optional[str], email: Optional[str], dry_run: bool
) -> Optional[int]:
    title = build_title(issue)
    body = build_body(issue, login, email)
    severity = issue.get("severity", "MINOR")
    itype = issue.get("type", "CODE_SMELL")
    labels = [
        "sonarqube",
        SEVERITY_LABEL_MAP.get(severity, ""),
        TYPE_LABEL_MAP.get(itype, ""),
    ]
    labels = [lbl for lbl in labels if lbl]

    cmd = ["issue", "create", "--repo", GH_REPO, "--title", title, "--body", body]
    for lbl in labels:
        cmd += ["--label", lbl]
    if login:
        cmd += ["--assignee", login]

    if dry_run:
        print(f"    [DRY-RUN] {title[:90]}")
        return None

    result = subprocess.run(["gh"] + cmd, capture_output=True, text=True, cwd=REPO_ROOT)  # nosec B603, B607
    url = result.stdout.strip()
    if result.returncode != 0:
        print(f"    [ERROR] {result.stderr.strip()[:120]}")
        return None
    number = int(url.rstrip("/").split("/")[-1]) if url else None
    return number


# ---------------------------------------------------------------------------
# Close resolved issues
# ---------------------------------------------------------------------------


def close_resolved_issues(
    existing: dict[str, int], open_sq_keys: set[str], dry_run: bool
) -> int:
    """Close GitHub Issues whose SonarQube counterpart is no longer OPEN/CONFIRMED."""
    stale = {k: v for k, v in existing.items() if k not in open_sq_keys}
    for sq_key, gh_number in stale.items():
        print(f"  Closing GH #{gh_number} (SQ {sq_key[:8]}… resolved)")
        if not dry_run:
            subprocess.run(  # nosec B603, B607
                [
                    "gh",
                    "issue",
                    "close",
                    str(gh_number),
                    "--repo",
                    GH_REPO,
                    "--comment",
                    "Automatically closed: SonarQube issue is no longer OPEN/CONFIRMED. ✓",
                ],
                capture_output=True,
                cwd=REPO_ROOT,
            )
    return len(stale)


# ---------------------------------------------------------------------------
# Helpers extracted to keep main() under cognitive complexity threshold
# ---------------------------------------------------------------------------


def _fetch_and_filter(
    severity_filter: Optional[list[str]], existing: dict[str, int]
) -> tuple[list[dict], list[dict]]:
    all_issues = fetch_all_open_issues(severity_filter)
    all_issues.sort(key=lambda i: SEVERITY_ORDER.get(i.get("severity", "INFO"), 99))
    new_issues = [i for i in all_issues if i["key"] not in existing]
    return all_issues, new_issues


def _author_str(login: Optional[str], email: Optional[str]) -> str:
    if login:
        return f"@{login}"
    return email or "unknown"


def _process_issues(new_issues: list[dict], dry_run: bool) -> tuple[int, int, int]:
    created = skipped = errors = 0
    total = len(new_issues)
    for idx, issue in enumerate(new_issues, 1):
        path = component_to_path(issue.get("component", ""))
        line = issue.get("line") or 1
        severity = issue.get("severity", "?")

        sha = git_blame_sha(path, line)
        email = git_blame_email(path, line)
        login = resolve_github_login(sha)

        print(
            f"  [{idx:3d}/{total}] {severity:<9} {path}:{line} → {_author_str(login, email)}"
        )

        num = create_issue(issue, login, email, dry_run)
        if num:
            created += 1
        elif dry_run:
            skipped += 1
        else:
            errors += 1

        if not dry_run and idx % 10 == 0:
            time.sleep(3)

    return created, skipped, errors


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync SonarQube issues to GitHub")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--severity",
        default=None,
        help="Comma-separated severities (e.g. BLOCKER,CRITICAL). Default: all.",
    )
    args = parser.parse_args()

    if not SONAR_TOKEN:
        print("ERROR: SONAR_TOKEN env var is required", file=sys.stderr)
        sys.exit(1)

    severity_filter = (
        [s.strip().upper() for s in args.severity.split(",")] if args.severity else None
    )

    print("=== SonarQube → GitHub Issues Sync (ADR-0067) ===")
    print(f"Project:  {SONAR_PROJECT}")
    print(f"GitHub:   {GH_REPO}")
    print(f"Severity: {severity_filter or 'ALL'}")
    print(f"Dry-run:  {args.dry_run}")
    print()

    print("[1/6] Ensuring GitHub labels...")
    ensure_labels(args.dry_run)

    print("\n[2/6] Loading already-synced issues...")
    existing = get_existing_sq_issues()
    print(f"  Found {len(existing)} open GitHub issues with sonarqube label")

    print("\n[3/6] Fetching open SonarQube issues...")
    all_issues, new_issues = _fetch_and_filter(severity_filter, existing)
    print(f"  Open: {len(all_issues)} total, {len(new_issues)} new")

    print("\n[4/6] Closing resolved GitHub issues...")
    open_sq_keys = {i["key"] for i in all_issues}
    closed = close_resolved_issues(existing, open_sq_keys, args.dry_run)
    print(f"  Closed: {closed}")

    print("\n[5/6] Resolving git blame & GitHub logins...")
    print("\n[6/6] Creating GitHub issues...")
    created, skipped, errors = _process_issues(new_issues, args.dry_run)

    print("\n=== Done ===")
    print(f"  Created:  {created}")
    print(f"  Closed:   {closed}")
    print(f"  Dry-run:  {skipped}")
    print(f"  Errors:   {errors}")
    print(f"  Existing: {len(existing)}")


if __name__ == "__main__":
    main()
