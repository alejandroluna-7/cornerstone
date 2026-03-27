"""
check_adr_gate.py — ADR-first gate enforcer.

Enforces the project mandate that any change to library source code must be
accompanied by a new ADR file.  Designed for use in CI (GitHub Actions) or
as a local pre-push check.

Exit codes:
  0  — gate passed (no guarded files changed, or ADR present, or skip flag)
  1  — gate failed (guarded files changed with no new ADR)

Usage:
  python tools/check_adr_gate.py \\
      --changed-files "library/my_package/module.py" \\
      --new-files     "docs/adr/ADR-0001-new-decision.md" \\
      --commit-message "feat: add new feature"

  git diff --name-only HEAD~1 | python tools/check_adr_gate.py \\
      --new-files "$(git diff --name-only --diff-filter=A HEAD~1)"
"""

import argparse
import fnmatch
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


# ---------------------------------------------------------------------------
# Configuration — edit these to match your project layout
# ---------------------------------------------------------------------------

GUARDED_PATTERNS = [
    # Library source code (original gate)
    "__LIBRARY_PATH__/__PACKAGE_NAME__/*.py",
    "__LIBRARY_PATH__/__PACKAGE_NAME__/**/*.py",
    # Agent skill files — executable prompt logic (ADR-0021)
    ".agents/skills/*.md",
    ".agents/skills/**/*.md",
]

EXCLUSION_PATTERNS = [
    "*/__pycache__/*",
    "*.pyc",
]

ADR_PATTERN = "__ADR_PATH__/ADR-*.md"

SKIP_TOKEN = "[skip-adr]"

BYPASS_LOG = ".adr-gate-bypasses.log"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalise(path: str) -> str:
    """Return a forward-slash path string with no leading './' or '/'.

    Returns an empty string for paths containing traversal sequences ('..') or
    absolute paths so they are silently excluded from pattern matching rather
    than accidentally matching a guarded pattern.  See ADR-0007 F4.
    """
    p = path.strip().replace("\\", "/")
    # Reject absolute paths and traversal sequences (OWASP A01 / ADR-0007 F4)
    if p.startswith("/") or ".." in p.split("/"):
        return ""
    p = p.lstrip("./")
    return p


def _split_file_list(raw: str) -> list[str]:
    """Split a whitespace-or-newline-separated file list into individual paths."""
    parts = []
    for token in raw.replace("\n", " ").split(" "):
        token = token.strip()
        if token:
            parts.append(_normalise(token))
    return parts


def _is_excluded(path: str) -> bool:
    """Return True if the path matches any exclusion pattern."""
    return any(fnmatch.fnmatch(path, pat) for pat in EXCLUSION_PATTERNS)


def _is_guarded(path: str) -> bool:
    """Return True if the path is library source code that requires an ADR."""
    if _is_excluded(path):
        return False
    return any(fnmatch.fnmatch(path, pat) for pat in GUARDED_PATTERNS)


def _is_new_adr(path: str) -> bool:
    """Return True if the path looks like a new ADR document."""
    return fnmatch.fnmatch(path, ADR_PATTERN)


def _record_bypass(reason: str, guarded_changed: list[str], commit_message: str) -> None:
    """Append a structured bypass record to BYPASS_LOG (ADR-0007, F8)."""
    ts = datetime.now(tz=timezone.utc).isoformat(timespec="seconds")
    files_snippet = ", ".join(guarded_changed[:5])
    if len(guarded_changed) > 5:
        files_snippet += f" … (+{len(guarded_changed) - 5} more)"
    msg_snippet = (commit_message or "").replace("\n", " ")[:120]
    line = f"{ts} | reason={reason} | files=[{files_snippet}] | msg={msg_snippet!r}\n"
    try:
        with Path(BYPASS_LOG).open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass  # Non-fatal — do not block the commit if the log cannot be written


# ---------------------------------------------------------------------------
# Core gate logic
# ---------------------------------------------------------------------------

def run_gate(
    changed_files: list[str],
    new_files: list[str],
    commit_message: str,
    skip_flag: bool,
) -> int:
    """
    Evaluate the ADR gate.

    Returns 0 for pass, 1 for fail.
    """
    print("=" * 60)
    print("ADR GATE — checking library source and skill file changes")
    print("=" * 60)

    guarded_changed = [f for f in changed_files if _is_guarded(f)]

    print(f"\nChanged files checked : {len(changed_files)}")
    print(f"Guarded files changed : {len(guarded_changed)}")

    if not guarded_changed:
        print("\n[PASS] No guarded files (library source or skill files) were changed. Gate open.")
        return 0

    print("\nGuarded files that changed:")
    for f in guarded_changed:
        print(f"  - {f}")

    if skip_flag:
        print("\n[WARN] --skip-adr flag detected. Gate bypassed. Use only for trivial fixes.")
        _record_bypass("--skip-adr flag", guarded_changed, commit_message)
        return 0

    if SKIP_TOKEN in (commit_message or ""):
        print(f"\n[WARN] '{SKIP_TOKEN}' found in commit message. Gate bypassed.")
        _record_bypass(SKIP_TOKEN, guarded_changed, commit_message)
        return 0

    new_adrs = [f for f in new_files if _is_new_adr(f)]

    print(f"\nNew ADR files in this commit : {len(new_adrs)}")
    for f in new_adrs:
        print(f"  - {f}")

    if new_adrs:
        print("\n[PASS] Library changes are accompanied by a new ADR. Gate open.")
        return 0

    changed_list = "\n".join(f"  - {f}" for f in guarded_changed)

    message = f"""
ADR-GATE FAILED: guarded files were changed without a new ADR.

Changed guarded files:
{changed_list}

Guarded file types:
  - Library source code (__LIBRARY_PATH__/__PACKAGE_NAME__/)
  - Agent skill files (.agents/skills/**/*.md) — these are executable prompt logic (ADR-0021)

Required action:
  1. Write an ADR in __ADR_PATH__/ADR-NNNN-<decision-title>.md
  2. Document the design decision, alternatives considered, and rationale
  3. Commit the change together with the ADR

To bypass (trivial fixes only): add [skip-adr] to your commit message.
  For skill edits covered by an existing ADR: [skip-adr] covered by ADR-NNNN
See __ADR_PATH__/index.md for ADR writing guidance.
""".strip()

    print("\n" + message)
    return 1


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check_adr_gate",
        description=(
            "Enforce the ADR-first mandate: library source changes must be "
            "accompanied by a new ADR document."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--changed-files", metavar="FILES", default="")
    parser.add_argument("--new-files", metavar="FILES", default="")
    parser.add_argument("--commit-message", metavar="MSG", default="")
    parser.add_argument("--skip-adr", action="store_true", default=False)
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.changed_files.strip():
        changed_files = _split_file_list(args.changed_files)
    elif not sys.stdin.isatty():
        changed_files = _split_file_list(sys.stdin.read())
    else:
        changed_files = []

    new_files = _split_file_list(args.new_files) if args.new_files.strip() else []

    exit_code = run_gate(
        changed_files=changed_files,
        new_files=new_files,
        commit_message=args.commit_message,
        skip_flag=args.skip_adr,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
