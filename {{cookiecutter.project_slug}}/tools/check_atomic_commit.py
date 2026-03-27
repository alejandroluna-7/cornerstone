"""
check_atomic_commit.py — One-feature-per-commit gate enforcer.

Validates that a commit message describes a single, atomic concern.
Designed for use as a git commit-msg hook or in CI.

Rules (in order):
  1. Commit message must follow Conventional Commits format:
       <type>[(<scope>)][!]: <description>
     Valid types: feat, fix, docs, style, refactor, perf, test,
                  build, ci, chore, revert, sec
  2. The message body must not contain additional type-prefixed lines
     (signals two independent commits glued together).
  3. A warning (non-blocking) is printed if the subject contains
     " and " connecting two distinct action phrases.
  4. [skip-atomic] in the message bypasses all checks (logged to
     .atomic-commit-bypasses.log).

Exit codes:
  0 — passed (or bypassed)
  1 — failed (commit blocked)

Usage (as commit-msg hook):
  cp tools/check_atomic_commit.py tools/check_atomic_commit.py
  # .git/hooks/commit-msg calls:
  #   python tools/check_atomic_commit.py "$1"
"""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

VALID_TYPES = {
    "feat", "fix", "docs", "style", "refactor",
    "perf", "test", "build", "ci", "chore", "revert", "sec",
}

# Matches: type[(scope)][!]: description
_CC_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?\s*:\s*(?P<desc>.+)$"
)

# Matches a conventional commit prefix at the START of any line
_BUNDLED_RE = re.compile(
    r"^(?:" + "|".join(VALID_TYPES) + r")(?:\([^)]+\))?!?\s*:",
    re.MULTILINE,
)

SKIP_TOKEN = "[skip-atomic]"
BYPASS_LOG = ".atomic-commit-bypasses.log"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _record_bypass(subject: str, reason: str) -> None:
    ts = datetime.now(tz=timezone.utc).isoformat(timespec="seconds")
    line = f"{ts} | reason={reason} | subject={subject[:120]!r}\n"
    try:
        with Path(BYPASS_LOG).open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass


def _read_message(path: str) -> str:
    """Read commit message from file, stripping comment lines."""
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in raw.splitlines() if not ln.startswith("#")]
    return "\n".join(lines).strip()


# ---------------------------------------------------------------------------
# Gate logic
# ---------------------------------------------------------------------------

def run_gate(message: str) -> int:
    """Return 0 for pass, 1 for fail."""
    print("=" * 60)
    print("ATOMIC COMMIT GATE")
    print("=" * 60)

    lines = message.splitlines()
    subject = lines[0].strip() if lines else ""
    body = "\n".join(lines[1:]) if len(lines) > 1 else ""

    # ── Bypass (subject line only — body may reference the token by name) ─
    if SKIP_TOKEN in subject:
        print(f"\n[WARN] '{SKIP_TOKEN}' detected — gate bypassed.")
        _record_bypass(subject, SKIP_TOKEN)
        return 0

    # ── Rule 1: Conventional commit format ────────────────────────────────
    m = _CC_RE.match(subject)
    if not m:
        print(f"""
[FAIL] Subject line does not follow Conventional Commits format.

  Got:      {subject!r}
  Expected: <type>[(<scope>)][!]: <description>
  Example:  feat(auth): add JWT refresh endpoint

Valid types: {", ".join(sorted(VALID_TYPES))}

Fix: rewrite your subject line, or add [{SKIP_TOKEN}] to bypass.
""".strip())
        return 1

    commit_type = m.group("type")
    if commit_type not in VALID_TYPES:
        print(f"""
[FAIL] Unknown commit type {commit_type!r}.

Valid types: {", ".join(sorted(VALID_TYPES))}
""".strip())
        return 1

    print(f"\n[OK] Conventional commit format: type={commit_type!r}, scope={m.group('scope')!r}")

    # ── Rule 2: No bundled concerns in body ───────────────────────────────
    body_matches = _BUNDLED_RE.findall(body)
    if body_matches:
        print(f"""
[FAIL] Message body contains {len(body_matches)} additional conventional-commit prefix(es).
This signals multiple independent commits bundled into one.

Found in body:
{chr(10).join('  ' + b for b in body_matches)}

Fix: split into separate commits, one per concern.
To override for a deliberate multi-concern commit (e.g., initial scaffold),
add '{SKIP_TOKEN}' to your commit message.
""".strip())
        return 1

    # ── Rule 3: "and" heuristic (warning only) ────────────────────────────
    desc = m.group("desc")
    if re.search(r"\band\b.{5,}\band\b|\b\w+ and \w+\b", desc, re.IGNORECASE):
        # Only warn if "and" appears between two verb-like phrases
        if re.search(r"\b(?:add|fix|update|remove|refactor|implement|migrate|replace|introduce)\b.{3,}\band\b", desc, re.IGNORECASE):
            print(f"\n[WARN] Subject contains 'and' between actions: {desc!r}")
            print("       Consider whether this is truly one atomic concern.")

    print("\n[PASS] Atomic commit gate passed.")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="check_atomic_commit",
        description="Enforce one-feature-per-commit policy (ADR-0014).",
    )
    parser.add_argument(
        "commit_msg_file",
        nargs="?",
        help="Path to the commit message file (passed by git as $1 in commit-msg hook).",
    )
    parser.add_argument(
        "--message", "-m",
        help="Commit message string (alternative to file, for testing).",
    )
    args = parser.parse_args()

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


if __name__ == "__main__":
    main()
