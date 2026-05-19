"""Runtime: atomic-commit gate — absorbed from tools/check_atomic_commit.py (ADR-0026 Phase 5)."""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VALID_TYPES = {
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
    "sec",
    "skill",
}

_CC_RE = re.compile(
    r"^(?P<type>[a-z]{1,50})(?:\((?P<scope>[^)]{1,250})\))?(?P<breaking>!)? ?:[ \t]{0,3}(?P<desc>.{1,500})$"
)
_BUNDLED_RE = re.compile(
    r"^(?:" + "|".join(VALID_TYPES) + r")(?:\([^)]{1,250}\))?!? ?:",
    re.MULTILINE,
)

# Auto-generated merge/revert subjects that should not be validated
_AUTO_MERGE_RE = re.compile(
    r"^Merge (?:[0-9a-f]{40} into [0-9a-f]{40}"
    r"|branch '[^']{1,250}' into '[^']{1,250}'"
    r"|pull request #\d+ from [^\n]{1,250})",
    re.IGNORECASE,
)

SKIP_TOKEN = "[skip-atomic]"  # nosec B105
BYPASS_LOG = ".atomic-commit-bypasses.log"


def _record_bypass(subject: str, reason: str) -> None:
    """Append a bypass entry to the audit log."""
    ts = datetime.now(tz=timezone.utc).isoformat(timespec="seconds")
    line = f"{ts} | reason={reason} | subject={subject[:120]!r}\n"
    try:
        with Path(BYPASS_LOG).open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass


def _read_message(path: str) -> str:
    """Read a commit message file and strip git comment lines."""
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = [line for line in raw.splitlines() if not line.startswith("#")]
    return "\n".join(lines).strip()


def _check_bundled_body(body: str) -> int:
    """Return 1 and print failure if body contains bundled CC prefixes."""
    body_matches = _BUNDLED_RE.findall(body)
    if not body_matches:
        return 0
    found = "\n".join(f"  {b}" for b in body_matches)
    print(
        f"\n[FAIL] Message body contains {len(body_matches)} additional "
        f"conventional-commit prefix(es).\nFound:\n{found}\n"
        f"Fix: split into separate commits, one per concern."
    )
    return 1


def run_gate(message: str) -> int:
    """Apply all atomic-commit rules to message. Returns 0 (pass) or 1 (fail)."""
    print("=" * 60)
    print("ATOMIC COMMIT GATE")
    print("=" * 60)

    lines = message.splitlines()
    subject = lines[0].strip() if lines else ""
    body = "\n".join(lines[1:]) if len(lines) > 1 else ""

    if SKIP_TOKEN in subject:
        print(f"\n[WARN] '{SKIP_TOKEN}' detected — gate bypassed.")
        _record_bypass(subject, SKIP_TOKEN)
        return 0

    if _AUTO_MERGE_RE.match(subject):
        print(
            f"\n[SKIP] Auto-generated merge commit — gate not applicable.\n  Got: {subject!r}"
        )
        return 0

    m = _CC_RE.match(subject)
    if not m:
        print(
            f"\n[FAIL] Subject does not follow Conventional Commits format.\n"
            f"  Got: {subject!r}\n"
            f"  Expected: <type>[(<scope>)][!]: <description>\n"
            f"  Valid types: {', '.join(sorted(VALID_TYPES))}"
        )
        return 1

    commit_type = m.group("type")
    if commit_type not in VALID_TYPES:
        print(
            f"\n[FAIL] Unknown commit type {commit_type!r}.\nValid: {', '.join(sorted(VALID_TYPES))}"
        )
        return 1

    print(
        f"\n[OK] Conventional commit: type={commit_type!r}, scope={m.group('scope')!r}"
    )

    if _check_bundled_body(body) != 0:
        return 1

    desc = m.group("desc")
    if re.search(
        r"\band\b.{5,500}\band\b|\b\w{1,50} and \w{1,50}\b", desc, re.IGNORECASE
    ) and re.search(
        r"\b(?:add|fix|update|remove|refactor|implement|migrate|replace|introduce)\b.{3,500}\band\b",
        desc,
        re.IGNORECASE,
    ):
        print(f"\n[WARN] Subject contains 'and' between actions: {desc!r}")

    print("\n[PASS] Atomic commit gate passed.")
    return 0


def main(argv: list[str] | None = None) -> None:
    import argparse  # noqa: PLC0415

    parser = argparse.ArgumentParser(prog="cornerstone commit-gate")
    parser.add_argument("commit_msg_file", nargs="?")
    parser.add_argument("--message", "-m")
    args = parser.parse_args(argv)

    if args.message:
        message = args.message
    elif args.commit_msg_file:
        message = _read_message(args.commit_msg_file)
    elif not sys.stdin.isatty():
        message = sys.stdin.read().strip()
    else:
        parser.print_help()
        sys.exit(1)

    sys.exit(run_gate(message))
