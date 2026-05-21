#!/usr/bin/env python3
"""tools/triage_issue.py — Classify a GitHub issue into priority tiers T1–T5.

Reads ISSUE_NUMBER, ISSUE_TITLE, ISSUE_BODY from environment.
Applies a priority:tN label and posts a rationale comment via gh CLI.
Requires: VERTEX_PROJECT_ID, VERTEX_REGION (default us-east5),
          GOOGLE_APPLICATION_CREDENTIALS (set by GH Actions GCP auth step).
"""

import json
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

from anthropic import AnthropicVertex

_PRIORITIES_PATH = Path(__file__).parent.parent / "docs" / "priorities.md"
_MODEL = "claude-haiku@20241022"  # Vertex AI model ID format
_LABEL_MAP = {
    1: "priority:t1",
    2: "priority:t2",
    3: "priority:t3",
    4: "priority:t4",
    5: "priority:t5",
}

_SYSTEM_PROMPT = """\
You are the Cornerstone issue triage agent. Classify GitHub issues using the framework below.

{priorities}

Respond with valid JSON only — no markdown, no code fences, no explanation.
Schema: {{"tier": <integer 1-5>, "rationale": "<max 160 chars>"}}
"""

_USER_PROMPT = """\
Issue #{number}: {title}

{body}

Classify this issue. Return JSON only."""


def _gh(*args: str) -> None:  # nosec B603, B607
    subprocess.run(["gh", *args], check=True)


def main() -> int:
    number = os.environ["ISSUE_NUMBER"]
    title = os.environ["ISSUE_TITLE"]
    body = os.environ.get("ISSUE_BODY", "")[:2000]

    priorities = _PRIORITIES_PATH.read_text(encoding="utf-8")

    project_id = os.environ["VERTEX_PROJECT_ID"]
    region = os.environ.get("VERTEX_REGION", "us-east5")
    client = AnthropicVertex(project_id=project_id, region=region)
    message = client.messages.create(
        model=_MODEL,
        max_tokens=256,
        system=_SYSTEM_PROMPT.format(priorities=priorities),
        messages=[
            {
                "role": "user",
                "content": _USER_PROMPT.format(number=number, title=title, body=body),
            }
        ],
    )

    raw = message.content[0].text.strip()
    result = json.loads(raw)
    tier = int(result["tier"])
    rationale = result["rationale"]

    if tier not in _LABEL_MAP:
        print(f"Invalid tier {tier} from model; defaulting to T5", file=sys.stderr)
        tier = 5

    label = _LABEL_MAP[tier]

    _gh("issue", "edit", number, "--add-label", label)
    _gh(
        "issue",
        "comment",
        number,
        "--body",
        f"**Auto-triage:** `{label}`\n\n{rationale}\n\n"
        f"*Classified by Cornerstone triage heartbeat (ADR-0101). Override by editing the label.*",
    )

    print(
        json.dumps(
            {"issue": number, "tier": tier, "label": label, "rationale": rationale}
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
