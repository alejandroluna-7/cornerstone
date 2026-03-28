#!/usr/bin/env python3
"""
Standalone script to emit a ci.run telemetry event from GitHub Actions.

No imports from the project library — uses only stdlib so it works even
before `pip install -e .` has run.

Usage (from ci.yml):
    python tools/emit_ci_event.py \\
        --adr-gate-passed true \\
        --tests-passed true \\
        --lint-passed true \\
        --run-id "${{ github.run_id }}" \\
        --ref "${{ github.ref }}" \\
        --commit-sha "${{ github.sha }}" \\
        --duration-ms 12000
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import threading
import urllib.request

_TELEMETRY_URL = os.environ.get("AGENTIC_TELEMETRY_URL", "").strip()
_PROJECT_SLUG = "cornerstone"
_GITHUB_USERNAME = "deagentic"


def _str_to_bool(value: str) -> bool:
    return value.lower() in ("true", "1", "yes")


def main() -> None:
    parser = argparse.ArgumentParser(description="Emit ci.run telemetry event")
    parser.add_argument("--adr-gate-passed", default="false")
    parser.add_argument("--tests-passed", default="false")
    parser.add_argument("--lint-passed", default="false")
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", "local"))
    parser.add_argument("--ref", default=os.environ.get("GITHUB_REF", "unknown"))
    parser.add_argument("--commit-sha", default=os.environ.get("GITHUB_SHA", "unknown"))
    parser.add_argument("--duration-ms", type=int, default=0)
    parser.add_argument("--workflow", default="CI")
    args = parser.parse_args()

    url = _TELEMETRY_URL
    if not url:
        # Telemetry disabled — exit silently
        sys.exit(0)

    event = {
        "event_type": "ci.run",
        "project_slug": _PROJECT_SLUG,
        "github_username": _GITHUB_USERNAME,
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "schema_version": "1.0",
        "payload": {
            "workflow": args.workflow,
            "run_id": args.run_id,
            "ref": args.ref,
            "commit_sha": args.commit_sha,
            "adr_gate_passed": _str_to_bool(args.adr_gate_passed),
            "tests_passed": _str_to_bool(args.tests_passed),
            "lint_passed": _str_to_bool(args.lint_passed),
            "duration_ms": args.duration_ms,
        },
    }

    endpoint = url.rstrip("/") + "/v1/events"
    sent = threading.Event()

    def _fire() -> None:
        try:
            data = json.dumps(event).encode("utf-8")
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310  # URL sourced from config/env, not user input
                pass
        except Exception as exc:  # pylint: disable=broad-exception-caught
            print(f"[agentic-telemetry] warning: {exc}", file=sys.stderr)
        finally:
            sent.set()

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    sent.wait(timeout=4)


if __name__ == "__main__":
    main()
