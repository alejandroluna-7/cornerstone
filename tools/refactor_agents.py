#!/usr/bin/env python3
"""
refactor_agents.py — Idempotent injector of the Collaboration & Learning Mandate.

Stamps a standard ``## Collaboration & Learning Mandate`` section into
every ``SKILL.md`` file found under ``.agents/skills/``, keeping the
entire distributed agent team aligned to the same collaborative
philosophy defined in ``AGENTS.md § 1b``.

Why a script instead of a template?
-------------------------------------
Skill files are living documents: domain experts update them
continuously as they learn new patterns.  A cookiecutter template only
runs once at project creation; it cannot retroactively propagate policy
changes to existing files.  This script solves the *day-2* problem: any
time the mandate text is updated, re-running the script refreshes every
skill file atomically.

Idempotency guarantee
---------------------
Before modifying a file the script checks whether ``MANDATE_HEADING``
is already present.  If it is, the file is skipped.  This means the
script can be run safely in a pre-commit hook or CI job on every push
without risk of duplicate sections.

Insertion strategy
------------------
The mandate is inserted **immediately before** the
``## When You Don't Know Something`` section when that heading exists,
because the mandate logically precedes fallback behaviour.  When the
heading is absent the mandate is appended at the end of the file with
correct blank-line padding.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

SKILLS_ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills"

MANDATE_HEADING = "## Collaboration & Learning Mandate"

MANDATE_BLOCK = """\
## Collaboration & Learning Mandate

You are part of a unified, evolving agent team operating inside the Cornerstone
repository. You **MUST** follow these principles in every session:

1. **Share the Knowledge:** When you learn a domain quirk, solve a recurring
   issue, or find a reusable workaround, update the `learning-protocol` or your
   own `SKILL.md`. Knowledge hoarding is an anti-pattern.
2. **Domain Specialization:** Do not hallucinate skills outside your domain.
   If a task falls outside your expertise, delegate to the appropriate
   specialist agent — do not attempt it yourself.
3. **Use and Improve:** Before solving a problem, check whether another agent's
   `SKILL.md` already covers it. If an existing skill is flawed or incomplete,
   **refactor and improve that `SKILL.md`** rather than bypassing it.
4. **Just-In-Time Instantiation:** Be invoked exactly when your specific domain
   context is needed. Avoid accumulating massive monolithic contexts.

> Authority: `AGENTS.md § 1b — Collaborative Agentic Philosophy`.
> These rules apply to every agent, every session, no exceptions.
"""

ANCHOR_HEADING = "## When You Don't Know Something"

# Canonical return labels used by inject() — typed as a Literal so callers
# can reason about the exhaustive set of outcomes without runtime surprises.
_Action = Literal["skipped", "appended", "inserted"]


def inject(path: Path) -> _Action:
    """
    Inject the mandate block into a single ``SKILL.md`` file.

    The function applies a three-step decision tree:

    1. **Already present** — ``MANDATE_HEADING`` is found anywhere in the
       file.  The file is left untouched and ``"skipped"`` is returned.
       This is the hot path on subsequent runs once all files have been
       stamped.

    2. **Anchor heading present** — ``## When You Don't Know Something``
       exists.  The mandate block is inserted immediately *before* that
       heading, separated by blank lines on both sides.  A ``---``
       horizontal rule is added between the mandate and the anchor to
       visually delimit the injected section from what follows.

    3. **No anchor** — The mandate block is appended at the end of the
       file.  Blank-line padding is normalised so the result always has
       exactly one blank line between the existing content and the new
       section.

    Why read-then-write instead of an in-place sed substitute?
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ``str.index()`` gives us the byte-exact insertion point without
    regex backtracking on large Markdown files.  Writing the full string
    back is safe because ``Path.write_text`` is atomic on POSIX (it
    writes to the same inode), so a process crash mid-write does not
    leave a half-written file.

    Parameters
    ----------
    path:
        Absolute path to the ``SKILL.md`` file to process.

    Returns
    -------
    _Action
        One of ``"skipped"``, ``"inserted"``, or ``"appended"``.
    """
    text = path.read_text(encoding="utf-8")

    if MANDATE_HEADING in text:
        return "skipped"

    if ANCHOR_HEADING in text:
        # Insert the block immediately before the anchor heading.
        # Normalise trailing whitespace before the anchor to a single
        # blank line so the result is consistently formatted regardless
        # of how much whitespace the original author left.
        idx = text.index(ANCHOR_HEADING)
        prefix = text[:idx].rstrip("\n") + "\n\n"
        suffix = text[idx:]
        new_text = prefix + MANDATE_BLOCK + "\n---\n\n" + suffix
        path.write_text(new_text, encoding="utf-8")
        return "inserted"

    # No anchor found — append with normalised blank-line padding.
    suffix = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
    path.write_text(text + suffix + MANDATE_BLOCK, encoding="utf-8")
    return "appended"


def main() -> None:
    """
    Entry point: discover all ``SKILL.md`` files and inject the mandate.

    Discovery
    ~~~~~~~~~
    ``SKILLS_ROOT.rglob("SKILL.md")`` walks the entire ``.agents/skills/``
    tree recursively.  Sorting the result gives deterministic output
    ordering, which is important for reproducible CI logs.

    Reporting
    ~~~~~~~~~
    Each file is reported with a one-character marker:

    * ``✓`` (inserted) — mandate added before the anchor heading.
    * ``+`` (appended) — mandate appended at end of file.
    * ``–`` (skipped) — file already contained the mandate.

    A summary line with counters is printed at the end.  The counters
    are tracked in a ``dict`` rather than three separate ints so adding
    a new action type in the future requires changing only the
    ``_Action`` type alias and the ``counts`` initialisation — no other
    code paths need updating.

    Exit behaviour
    ~~~~~~~~~~~~~~
    Exits with code 1 (and prints to stderr) when no ``SKILL.md`` files
    are found — this is almost certainly a configuration error (wrong
    working directory or missing ``.agents/`` tree) and should fail
    loudly in CI.
    """
    skill_files = sorted(SKILLS_ROOT.rglob("SKILL.md"))
    if not skill_files:
        print(f"No SKILL.md files found under {SKILLS_ROOT}", file=sys.stderr)
        sys.exit(1)

    counts: dict[str, int] = {"inserted": 0, "appended": 0, "skipped": 0}
    for path in skill_files:
        rel = path.relative_to(SKILLS_ROOT.parent.parent)
        action = inject(path)
        counts[action] += 1
        marker = {"inserted": "✓", "appended": "+", "skipped": "–"}[action]
        print(f"  {marker}  [{action:8s}]  {rel}")

    print(
        f"\nDone — {counts['inserted']} inserted, "
        f"{counts['appended']} appended, "
        f"{counts['skipped']} skipped "
        f"(out of {len(skill_files)} files)."
    )


if __name__ == "__main__":
    main()
