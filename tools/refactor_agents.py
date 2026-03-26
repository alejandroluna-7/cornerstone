#!/usr/bin/env python3
"""
Inject a standard ## Collaboration & Learning Mandate section into every
SKILL.md file under .agents/skills/.

Insertion point: immediately before '## When You Don't Know Something'
if that heading exists; otherwise appended at the end of the file.

The script is idempotent: files that already contain the section are skipped.
"""

from __future__ import annotations

import sys
from pathlib import Path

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


def inject(path: Path) -> str:
    """Return the action taken: 'skipped', 'appended', or 'inserted'."""
    text = path.read_text(encoding="utf-8")

    if MANDATE_HEADING in text:
        return "skipped"

    if ANCHOR_HEADING in text:
        # Insert the block immediately before the anchor heading.
        # Preserve any trailing newline already before the anchor.
        idx = text.index(ANCHOR_HEADING)
        # Ensure there is exactly one blank line before the new section and
        # one blank line between it and the anchor.
        prefix = text[:idx].rstrip("\n") + "\n\n"
        suffix = text[idx:]
        new_text = prefix + MANDATE_BLOCK + "\n---\n\n" + suffix
        path.write_text(new_text, encoding="utf-8")
        return "inserted"

    # No anchor — just append.
    suffix = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
    path.write_text(text + suffix + MANDATE_BLOCK, encoding="utf-8")
    return "appended"


def main() -> None:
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
