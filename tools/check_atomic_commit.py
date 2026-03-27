"""
check_atomic_commit.py — One-feature-per-commit gate enforcer.

Validates that a commit message describes a single, atomic concern.
Designed for use as a git commit-msg hook or in CI.

Why enforce atomic commits?
---------------------------
"Atomic" does not mean small — it means *coherent*: every change in the
commit serves one stated purpose.  Atomic commits make ``git bisect``
reliable, code review focused, and revert surgery safe.  When a commit
mixes two independent concerns (e.g., "fix auth bug and bump version"),
both concerns are permanently coupled in history — reverting the bug fix
forces reverting the version bump too.

Rule set (applied in order)
---------------------------
1. **Conventional Commits format** — The subject line must match
   ``<type>[(<scope>)][!]: <description>``.  Valid types are listed in
   ``VALID_TYPES``.  This is the baseline: if the message is not
   structured, we cannot reason about it mechanically.
2. **No bundled concerns in body** — The message *body* must not contain
   additional conventional-commit-style prefixes (e.g., a second line
   starting with ``fix:`` or ``feat(auth):``).  This pattern is the
   clearest signal that two independent commits were glued together.
3. **"and" heuristic (warning only)** — If the subject description
   contains the word "and" between two action verbs (e.g., "add X and
   fix Y"), a non-blocking warning is printed.  This is a heuristic —
   many valid descriptions use "and" — so it never blocks the commit.
4. **Escape hatch** — Adding ``[skip-atomic]`` to the *subject line*
   bypasses all checks and logs the bypass to
   ``.atomic-commit-bypasses.log`` for auditability.

Exit codes
----------
* ``0`` — passed (or bypassed)
* ``1`` — failed (commit blocked)

Usage (as commit-msg hook)
--------------------------
.. code-block:: bash

    # .git/hooks/commit-msg:
    python tools/check_atomic_commit.py "$1"

See ADR-0014 for the full policy rationale.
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
}

# Matches: type[(scope)][!]: description
_CC_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?\s*:\s*(?P<desc>.+)$"
)

# Matches a conventional commit prefix at the START of any line in the body.
# Used to detect "bundled concern" commits where multiple independent changes
# are described as separate conventional-commit prefixes in the body.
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
    """
    Append a structured bypass entry to the audit log file.

    Why log bypasses?
    ~~~~~~~~~~~~~~~~~
    The escape hatch (``[skip-atomic]``) is intentionally low-friction —
    it should be usable without ceremony for genuinely multi-concern
    scaffolding commits.  But *unaudited* escape hatches erode the
    discipline the gate is designed to build.  The log file lets teams
    review bypass frequency in retrospectives and refine the policy when
    legitimate patterns recur.

    The log file (``.atomic-commit-bypasses.log``) lives in the repo
    root so it is version-controlled and visible to all team members.
    ``OSError`` is silenced rather than propagated: a logging failure
    must never block a commit.

    Parameters
    ----------
    subject:
        The first line of the commit message (truncated to 120 chars to
        keep the log readable).
    reason:
        A label describing why the bypass was triggered (currently always
        the value of ``SKIP_TOKEN``).
    """
    ts = datetime.now(tz=timezone.utc).isoformat(timespec="seconds")
    line = f"{ts} | reason={reason} | subject={subject[:120]!r}\n"
    try:
        with Path(BYPASS_LOG).open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass


def _read_message(path: str) -> str:
    """
    Read a commit message file and strip git comment lines.

    Git writes the commit message to a temporary file (typically
    ``.git/COMMIT_EDITMSG``) and passes its path as the first argument
    to the ``commit-msg`` hook.  The file includes the user's message
    *plus* auto-generated comment lines (starting with ``#``) that
    summarise the staged diff.  These comments must be excluded before
    any structural analysis so the gate does not flag them as content.

    The ``errors="replace"`` flag ensures files with unexpected encodings
    (e.g., a commit message typed in a non-UTF-8 terminal) are read
    without crashing — the replacement character ``\ufffd`` is harmless
    for our pattern matching purposes.

    Parameters
    ----------
    path:
        Filesystem path to the commit message file.

    Returns
    -------
    str
        The commit message with comment lines removed and leading/trailing
        whitespace stripped.
    """
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = [line for line in raw.splitlines() if not line.startswith("#")]
    return "\n".join(lines).strip()


# ---------------------------------------------------------------------------
# Gate logic
# ---------------------------------------------------------------------------


def run_gate(message: str) -> int:
    """
    Apply all atomic-commit rules to *message* and return an exit code.

    This function is deliberately pure: it takes a string and returns an
    int with no side effects beyond printing to stdout.  This makes it
    straightforward to unit-test without mocking the filesystem or git.

    Rule execution order matters
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    Rules are checked in order and the function returns immediately on
    the first failure.  This is intentional: later rules build on
    earlier ones (e.g., rule 2 assumes rule 1 has already confirmed the
    subject is a valid Conventional Commit).  The bypass check is
    performed first so it short-circuits everything else when present.

    Parameters
    ----------
    message:
        The full commit message string (subject + optional body),
        comment lines already stripped.

    Returns
    -------
    int
        ``0`` when all applicable rules pass; ``1`` on the first rule
        violation.
    """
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
        print(
            f"""
[FAIL] Subject line does not follow Conventional Commits format.

  Got:      {subject!r}
  Expected: <type>[(<scope>)][!]: <description>
  Example:  feat(auth): add JWT refresh endpoint

Valid types: {", ".join(sorted(VALID_TYPES))}

Fix: rewrite your subject line, or add [{SKIP_TOKEN}] to bypass.
""".strip()
        )
        return 1

    commit_type = m.group("type")
    if commit_type not in VALID_TYPES:
        print(
            f"""
[FAIL] Unknown commit type {commit_type!r}.

Valid types: {", ".join(sorted(VALID_TYPES))}
""".strip()
        )
        return 1

    print(
        f"\n[OK] Conventional commit format: type={commit_type!r}, scope={m.group('scope')!r}"
    )

    # ── Rule 2: No bundled concerns in body ───────────────────────────────
    # A body line that starts with a conventional-commit prefix (e.g.,
    # "fix: resolve import error") is a strong signal that the author
    # mentally wrote two commit messages and concatenated them.
    body_matches = _BUNDLED_RE.findall(body)
    if body_matches:
        print(
            f"""
[FAIL] Message body contains {len(body_matches)} additional conventional-commit prefix(es).
This signals multiple independent commits bundled into one.

Found in body:
{chr(10).join('  ' + b for b in body_matches)}

Fix: split into separate commits, one per concern.
To override for a deliberate multi-concern commit (e.g., initial scaffold),
add '{SKIP_TOKEN}' to your commit message.
""".strip()
        )
        return 1

    # ── Rule 3: "and" heuristic (warning only) ────────────────────────────
    # This heuristic catches the common pattern "add X and fix Y" where
    # two action verbs separated by "and" suggest two distinct intents.
    # It is intentionally non-blocking: legitimate descriptions like
    # "add validation and update docs" describe a single cohesive action.
    desc = m.group("desc")
    if re.search(r"\band\b.{5,}\band\b|\b\w+ and \w+\b", desc, re.IGNORECASE):
        if re.search(
            r"\b(?:add|fix|update|remove|refactor|implement|migrate|replace|introduce)\b.{3,}\band\b",
            desc,
            re.IGNORECASE,
        ):
            print(f"\n[WARN] Subject contains 'and' between actions: {desc!r}")
            print("       Consider whether this is truly one atomic concern.")

    print("\n[PASS] Atomic commit gate passed.")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    """
    Entry point for the ``check_atomic_commit`` CLI / commit-msg hook.

    Accepts the commit message via three mutually exclusive channels,
    in priority order:

    1. ``--message`` / ``-m`` flag — useful for ad-hoc testing without
       a real git workflow (e.g., ``check_atomic_commit -m "feat: add X"``).
    2. Positional ``commit_msg_file`` argument — the canonical hook
       invocation (``check_atomic_commit .git/COMMIT_EDITMSG``).
    3. Standard input (when stdin is not a TTY) — enables pipe-based
       testing (``echo "feat: add X" | check_atomic_commit``).

    If none of the three channels provides input, the help text is
    printed and the process exits with code 1.
    """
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
        "--message",
        "-m",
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
