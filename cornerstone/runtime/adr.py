"""Runtime: ADR-first gate — absorbed from tools/check_adr_gate.py (ADR-0026 Phase 5)."""

from __future__ import annotations

import fnmatch
import sys
from datetime import datetime, timezone
from pathlib import Path

GUARDED_PATTERNS = [
    "services/*.py",
    "services/**/*.py",
    "tools/*.py",
    "tools/**/*.py",
    "hooks/*.py",
]

EXCLUSION_PATTERNS = [
    "*/__pycache__/*",
    "*.pyc",
    "tools/check_adr_gate.py",
    "tools/emit_ci_event.py",
    "tools/check_atomic_commit.py",
    "tools/generate_stubs.py",
    "tools/run_swarm_eval.py",
    "tools/cornerstone.py",
    "tools/refactor_agents.py",
]

ADR_PATTERN = "docs/adr/ADR-*.md"
SKIP_TOKEN = "[skip-adr]"  # nosec B105
BYPASS_LOG = ".adr-gate-bypasses.log"


def _normalise(path: str) -> str:
    """Return a forward-slash path string with no leading './' or '/'.

    Rejects absolute paths and traversal sequences; see ADR-0007 F4.
    """
    p = path.strip().replace("\\", "/")
    if p.startswith("/") or ".." in p.split("/"):
        return ""
    return p.lstrip("./")


def _split_file_list(raw: str) -> list[str]:
    """Split a whitespace-or-newline-separated file list into paths."""
    return [_normalise(t) for t in raw.replace("\n", " ").split() if t.strip()]


ORG_ADR_PATTERN = "docs/adr/org/ORG-ADR-*.md"


def _is_excluded(path: str) -> bool:
    return any(fnmatch.fnmatch(path, pat) for pat in EXCLUSION_PATTERNS)


def _is_guarded(path: str) -> bool:
    if _is_excluded(path):
        return False
    return any(fnmatch.fnmatch(path, pat) for pat in GUARDED_PATTERNS)


def _is_new_adr(path: str) -> bool:
    return fnmatch.fnmatch(path, ADR_PATTERN)


def _is_org_adr(path: str) -> bool:
    return fnmatch.fnmatch(path, ORG_ADR_PATTERN)


def _record_bypass(
    reason: str, guarded_changed: list[str], commit_message: str
) -> None:
    """Append a structured bypass record to BYPASS_LOG."""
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
        pass


def run_gate(
    changed_files: list[str],
    new_files: list[str],
    commit_message: str,
    skip_flag: bool,
) -> int:
    """Evaluate the ADR gate. Returns 0 for pass, 1 for fail."""
    print("=" * 60)
    print("ADR GATE — checking library source changes")
    print("=" * 60)

    org_adr_offenders = list(
        dict.fromkeys(
            [f for f in changed_files if _is_org_adr(f)]
            + [f for f in new_files if _is_org_adr(f)]
        )
    )
    if org_adr_offenders:
        print("\n[FAIL] Organization ADR Modification Detected")
        print(
            "Organization ADRs (ORG-ADR-*.md) are strictly managed by the Knowledge Database (KDB)."
        )
        print("They are synchronized globally and cannot be overridden locally.")
        print(f"Offending files: {', '.join(org_adr_offenders)}")
        print(
            "\nFix: Use 'git restore' on these files and propose changes upstream in the cornerstone-kdb repository."
        )
        return 1

    guarded_changed = [f for f in changed_files if _is_guarded(f)]
    print(f"\nChanged files checked : {len(changed_files)}")
    print(f"Guarded files changed : {len(guarded_changed)}")

    if not guarded_changed:
        print("\n[PASS] No library source files were changed. Gate open.")
        return 0

    print("\nGuarded files that changed:")
    for f in guarded_changed:
        print(f"  - {f}")

    if skip_flag:
        print("\n[WARN] --skip-adr flag detected. Gate bypassed.")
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

    # Brownfield adoption: if the project is in a probationary stage, WARN not BLOCK.
    try:
        from cornerstone.runtime.adopt import is_in_warn_mode  # noqa: PLC0415

        if is_in_warn_mode(Path.cwd()):
            changed_list = "\n".join(f"  - {f}" for f in guarded_changed)
            print(
                f"\n[WARN] ADR gate running in WARN mode (brownfield adoption in progress).\n"
                f"Changed library files (no ADR found):\n{changed_list}\n"
                f"Gate will ENFORCE once adoption_stage reaches 'adr-enforced'.\n"
                f"Run 'cornerstone doctor' to track adoption progress."
            )
            return 0
    except ImportError:
        pass

    changed_list = "\n".join(f"  - {f}" for f in guarded_changed)
    print(
        f"\nADR-GATE FAILED: library source code was changed without a new ADR.\n\n"
        f"Changed library files:\n{changed_list}\n\n"
        f"Required action:\n"
        f"  1. Write an ADR in docs/adr/ADR-NNNN-<decision-title>.md\n"
        f"  2. Document the design decision, alternatives, and rationale\n"
        f"  3. Then commit the code change together with the ADR\n\n"
        f"To bypass (trivial fixes only): add [skip-adr] to your commit message."
    )
    return 1


def main(argv: list[str] | None = None) -> None:
    import argparse  # noqa: PLC0415

    parser = argparse.ArgumentParser(prog="cornerstone adr-gate")
    parser.add_argument("--changed-files", metavar="FILES", default="")
    parser.add_argument("--new-files", metavar="FILES", default="")
    parser.add_argument("--commit-message", metavar="MSG", default="")
    parser.add_argument("--skip-adr", action="store_true", default=False)
    args = parser.parse_args(argv)

    if args.changed_files.strip():
        changed = _split_file_list(args.changed_files)
    elif not sys.stdin.isatty():
        changed = _split_file_list(sys.stdin.read())
    else:
        changed = []

    new = _split_file_list(args.new_files) if args.new_files.strip() else []
    sys.exit(run_gate(changed, new, args.commit_message, args.skip_adr))
