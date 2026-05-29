#!/usr/bin/env python3
# ADR: 0017
"""tools/adr_gate.py — ADR Gate for Claude Code / Gemini PreToolUse[Edit|Write] hooks.

An edit to a guarded file is allowed when ANY of:
  (a) Post-edit content (or existing file) carries an ADR annotation: # ADR: NNNN
  (b) An untracked ADR-NNNN exists AND the post-edit content references that same NNNN
  (c) A new ADR file is staged or committed in the current branch diff
  (d) The hook payload contains a typed bypass token
  (e) The current branch is exempt (hotfix/*)

Typed bypass vocabulary (strict format -- never matches session metadata accidentally):
  [skip-adr: trivial]          -- formatting / lint fix, no architectural decision
  [skip-adr: covered-by:NNNN] -- ADR-NNNN already covers this change
  [skip-adr: no-decision]      -- purely mechanical change

Every bypass is logged with the typed reason to .adr-gate-bypasses.log.

Configuration
-------------
CORNERSTONE_ADR_PATH  -- directory scanned for ADR files (default: docs/adr)

Modes
-----
  PreToolUse hook (default): reads $ARGUMENTS env var or stdin, emits JSON decision.
  Pre-commit hook:           invoke with --pre-commit; reads staged file list from git.
"""

import json
import os
import re
import subprocess  # nosec B404
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_ADR_PATH = os.environ.get("CORNERSTONE_ADR_PATH", "docs/adr")
_LOG_FILE = Path(".adr-gate-bypasses.log")

_GUARDED_EXTENSIONS = {".py", ".sh", ".yml", ".yaml"}

_EXEMPT_FRAGMENTS = [
    "tests/",
    "/tests/",
    "migrations/",
    "/migrations/",
    "{{cookiecutter.",  # cookiecutter template variables -- never block
]

_EXEMPT_BRANCH_PREFIXES = ("hotfix/",)

# Strict typed bypass -- the format makes accidental matches from session IDs impossible
_BYPASS_RE = re.compile(
    r"\[skip-adr:\s*(trivial|covered-by:\d{4}|no-decision)\]", re.IGNORECASE
)

# File-level ADR annotation: # ADR: NNNN  or  # ADR: ADR-0005
_ADR_ANNOTATION_RE = re.compile(r"#\s*adr\s*:?\s*(?:ADR-)?(\d{4})", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _read_stdin() -> str:
    try:
        return sys.stdin.read()
    except Exception:  # nosec B110
        return ""


def _parse_payload(raw: str) -> tuple[str, str]:
    """Return (file_path, post_edit_content) from the hook JSON payload.

    post_edit_content is new_string (Edit) or content (Write) -- the text
    that will exist in the file after the operation completes.
    """
    if not raw:
        return "", ""
    try:
        data = json.loads(raw)
        tool_input = data.get("tool_input", {})
        file_path = tool_input.get("file_path", "")
        post_content = tool_input.get("new_string") or tool_input.get("content") or ""
        return file_path, post_content
    except (json.JSONDecodeError, AttributeError, TypeError):
        return "", ""


def _get_repo_root() -> "Path | None":
    """Return the absolute path of the current git repository root, or None."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        root = result.stdout.strip()
        return Path(root) if result.returncode == 0 and root else None
    except Exception:  # nosec B110
        return None


def _needs_adr(file_path: str) -> bool:
    """True if this file path is subject to the ADR mandate."""
    if not file_path:
        return False

    if file_path.startswith(_ADR_PATH + "/") or ("/" + _ADR_PATH + "/") in file_path:
        return False

    for fragment in _EXEMPT_FRAGMENTS:
        if fragment in file_path:
            return False

    p = Path(file_path)

    if p.suffix == ".md":
        return False

    # ADR-0017: only apply mandate to files within this repository
    repo_root = _get_repo_root()
    if repo_root is not None:
        try:
            Path(file_path).resolve().relative_to(repo_root)
        except ValueError:
            return False  # file is outside our repo -- no jurisdiction

    return p.suffix in _GUARDED_EXTENSIONS


def _current_branch() -> str:
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "symbolic-ref", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.stdout.strip()
    except Exception:  # nosec B110
        return ""


def _on_exempt_branch() -> bool:
    """True when the current branch is exempt from the ADR mandate (hotfix/*)."""
    branch = _current_branch()
    return any(branch.startswith(p) for p in _EXEMPT_BRANCH_PREFIXES)


def _annotated_adrs(content: str) -> set[str]:
    """Return zero-padded ADR IDs declared via # ADR: NNNN in content."""
    return {m.group(1).zfill(4) for m in _ADR_ANNOTATION_RE.finditer(content)}


def _untracked_adr_ids() -> set[str]:
    """Return ADR IDs present as untracked or staged-new files in docs/adr/."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "status", "--porcelain", _ADR_PATH + "/"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        ids: set[str] = set()
        for line in result.stdout.splitlines():
            status = line[:2].strip()
            if status in ("??", "A", "AM"):
                m = re.search(r"ADR-(\d{4})", line, re.IGNORECASE)
                if m:
                    ids.add(m.group(1).zfill(4))
        return ids
    except Exception:  # nosec B110
        return set()


def _is_new_adr_file(line: str) -> bool:
    return _ADR_PATH + "/" in line and line.endswith(".md")


def _new_adr_in_diff(base: str) -> tuple[bool, bool]:
    """Run git diff for one base ref. Return (found, succeeded)."""
    result = subprocess.run(  # nosec B603, B607
        ["git", "diff", "--name-only", "--diff-filter=A", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if result.returncode != 0:
        return False, False
    found = any(_is_new_adr_file(line) for line in result.stdout.splitlines())
    return found, True


def _new_adr_in_staged() -> bool:
    """True if a new ADR file is staged in the git index."""
    staged = subprocess.run(  # nosec B603, B607
        ["git", "diff", "--name-only", "--diff-filter=A", "--cached"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    return any(_is_new_adr_file(line) for line in staged.stdout.splitlines())


def _committed_new_adr_in_branch() -> bool:
    """True if a new ADR file is staged or committed in the current branch diff."""
    try:
        for base in ("origin/master", "origin/main", "HEAD~1"):
            found, succeeded = _new_adr_in_diff(base)
            if found:
                return True
            if succeeded:
                break
        return _new_adr_in_staged()
    except Exception:  # nosec B110
        return True  # fail-open


def _log_bypass(bypass_type: str, file_path: str) -> None:
    try:
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entry = f"{ts} | type={bypass_type} | file={file_path}\n"
        with _LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(entry)
    except Exception:  # nosec B110
        pass


# ---------------------------------------------------------------------------
# Decision builders
# ---------------------------------------------------------------------------


def _allow() -> dict:
    return {
        "decision": "allow",  # Gemini CLI
        "hookSpecificOutput": {  # Claude Code
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        },
    }


def _deny(file_path: str) -> dict:
    reason = (
        f"ADR MANDATE BLOCKED\n\n"
        f"Modifying '{file_path}' requires an Architecture Decision Record.\n\n"
        f"Options:\n"
        f"  1. Include '# ADR: NNNN' in your edit (if an existing ADR covers this)\n"
        f"  2. Write {_ADR_PATH}/ADR-NNNN-<title>.md first, then retry\n"
        f"     (see {_ADR_PATH}/index.md for the next number)\n\n"
        f"Typed bypasses (include verbatim in your message):\n"
        f"  [skip-adr: trivial]            -- formatting / lint, no design decision\n"
        f"  [skip-adr: covered-by:NNNN]    -- ADR-NNNN already covers this change\n"
        f"  [skip-adr: no-decision]         -- purely mechanical change\n"
    )
    return {
        "decision": "deny",  # Gemini CLI
        "reason": reason,  # Gemini CLI
        "hookSpecificOutput": {  # Claude Code
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
    }


# ---------------------------------------------------------------------------
# Pre-commit mode helpers
# ---------------------------------------------------------------------------


def _get_staged_guarded_files() -> "list[str] | None":
    """Return staged files subject to the ADR mandate, or None if git failed."""
    try:
        result = subprocess.run(  # nosec B603, B607
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.stdout.splitlines()
    except Exception:  # nosec B110
        return None


def _has_bypass_in_diff(staged: list[str]) -> bool:
    """True if staged diff content contains a typed bypass token."""
    try:
        diff = subprocess.run(  # nosec B603, B607
            ["git", "diff", "--cached"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        bypass_match = _BYPASS_RE.search(diff.stdout)
        if bypass_match:
            _log_bypass(bypass_match.group(1).lower(), ",".join(staged))
            return True
        return False
    except Exception:  # nosec B110
        return False


def _any_file_annotated(files: list[str]) -> bool:
    """True if any guarded staged file already carries an ADR annotation."""
    for f in files:
        if not _needs_adr(f):
            continue
        try:
            content = Path(f).read_text(encoding="utf-8", errors="ignore")
            if _annotated_adrs(content):
                return True
        except (OSError, ValueError):
            pass
    return False


# ---------------------------------------------------------------------------
# Pre-commit mode
# ---------------------------------------------------------------------------


def _precommit_check() -> int:
    """Pre-commit mode: exit 0 if ADR mandate is satisfied, 1 if not."""
    if _on_exempt_branch():
        return 0

    staged = _get_staged_guarded_files()
    if staged is None or not any(_needs_adr(f) for f in staged):
        return 0

    if _has_bypass_in_diff(staged):
        return 0

    if _any_file_annotated(staged):
        return 0

    if _committed_new_adr_in_branch():
        return 0

    branch = _current_branch()
    print(
        f"ADR MANDATE: staged files on '{branch}' require an ADR.\n"
        f"  Option 1: Add '# ADR: NNNN' to the files being changed.\n"
        f"  Option 2: Write {_ADR_PATH}/ADR-NNNN-<title>.md and stage it.\n"
        f"  See {_ADR_PATH}/index.md for the next ADR number.\n"
        f"  Typed bypasses: [skip-adr: trivial] | [skip-adr: covered-by:NNNN] | [skip-adr: no-decision]",
        file=sys.stderr,
    )
    return 1


# ---------------------------------------------------------------------------
# Main hook logic
# ---------------------------------------------------------------------------


def run(raw: str = "") -> dict:
    """Evaluate the hook payload and return a permissionDecision."""
    if not raw:
        raw = _read_stdin()

    file_path, post_content = _parse_payload(raw)

    # (d) Typed bypass -- strict format prevents accidental envelope matches
    bypass_match = _BYPASS_RE.search(raw)
    if bypass_match:
        _log_bypass(bypass_match.group(1).lower(), file_path)
        return _allow()

    # (e) Exempt branch (hotfix/*)
    if _on_exempt_branch():
        return _allow()

    if not _needs_adr(file_path):
        return _allow()

    # Read existing file content for annotation check
    disk_content = ""
    try:
        disk_content = Path(file_path).read_text(encoding="utf-8", errors="ignore")
    except (OSError, ValueError):
        pass

    # (a) Post-edit content or existing file carries an ADR annotation
    combined = disk_content + "\n" + post_content
    if _annotated_adrs(combined):
        return _allow()

    # (b) Untracked ADR-NNNN AND post-edit content references that same NNNN
    untracked = _untracked_adr_ids()
    post_ids = _annotated_adrs(post_content)
    if untracked and post_ids and (untracked & post_ids):
        return _allow()

    # (c) New ADR committed or staged in this branch diff
    if _committed_new_adr_in_branch():
        return _allow()

    return _deny(file_path)


def main() -> int:
    if "--pre-commit" in sys.argv:
        return _precommit_check()

    arguments_env = os.environ.get("ARGUMENTS", "")
    gemini_mode = bool(arguments_env)
    raw = arguments_env or _read_stdin()
    result = run(raw)

    # Each CLI only tolerates its own fields at the root level.
    # Claude Code rejects unknown keys; Gemini ignores hookSpecificOutput.
    if gemini_mode:
        output = {k: v for k, v in result.items() if k in ("decision", "reason")}
    else:
        output = {k: v for k, v in result.items() if k == "hookSpecificOutput"}
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
