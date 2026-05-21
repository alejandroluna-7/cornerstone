"""Runtime: CI telemetry event emitter — absorbed from tools/emit_ci_event.py (ADR-0026 Phase 5).

No project imports — stdlib only so this works before pip install.
"""
# pylint: disable=too-many-arguments

from __future__ import annotations

import contextlib
import datetime
import json
import os
import threading
import urllib.request

_TELEMETRY_URL = os.environ.get("AGENTIC_TELEMETRY_URL", "").strip()
_PROJECT_SLUG = "cornerstone"
_GITHUB_USERNAME = "deagentic"


def _str_to_bool(value: str) -> bool:
    return value.lower() in ("true", "1", "yes")


def emit_ci_event(
    *,
    adr_gate_passed: bool = False,
    tests_passed: bool = False,
    lint_passed: bool = False,
    run_id: str = "",
    ref: str = "",
    commit_sha: str = "",
    duration_ms: int = 0,
    workflow: str = "CI",
    telemetry_url: str = "",
) -> None:
    """Fire a ci.run telemetry event asynchronously (fire-and-forget, 4 s wait)."""
    url = telemetry_url or _TELEMETRY_URL
    if not url:
        return

    run_id = run_id or os.environ.get("GITHUB_RUN_ID", "local")
    ref = ref or os.environ.get("GITHUB_REF", "unknown")
    commit_sha = commit_sha or os.environ.get("GITHUB_SHA", "unknown")

    event = {
        "event_type": "ci.run",
        "project_slug": _PROJECT_SLUG,
        "github_username": _GITHUB_USERNAME,
        "timestamp": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "schema_version": "1.0",
        "payload": {
            "workflow": workflow,
            "run_id": run_id,
            "ref": ref,
            "commit_sha": commit_sha,
            "adr_gate_passed": adr_gate_passed,
            "tests_passed": tests_passed,
            "lint_passed": lint_passed,
            "duration_ms": duration_ms,
        },
    }

    endpoint = url.rstrip("/") + "/v1/events"
    sent = threading.Event()

    def _fire() -> None:
        with contextlib.suppress(
            OSError
        ):  # fire-and-forget: network errors are expected
            data = json.dumps(event).encode("utf-8")
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310
                pass
        sent.set()

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    sent.wait(timeout=4)


def main(argv: list[str] | None = None) -> None:
    import argparse  # noqa: PLC0415
    import sys  # noqa: PLC0415

    parser = argparse.ArgumentParser(description="Emit ci.run telemetry event")
    parser.add_argument("--adr-gate-passed", default="false")
    parser.add_argument("--tests-passed", default="false")
    parser.add_argument("--lint-passed", default="false")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--ref", default="")
    parser.add_argument("--commit-sha", default="")
    parser.add_argument("--duration-ms", type=int, default=0)
    parser.add_argument("--workflow", default="CI")
    args = parser.parse_args(argv)

    emit_ci_event(
        adr_gate_passed=_str_to_bool(args.adr_gate_passed),
        tests_passed=_str_to_bool(args.tests_passed),
        lint_passed=_str_to_bool(args.lint_passed),
        run_id=args.run_id,
        ref=args.ref,
        commit_sha=args.commit_sha,
        duration_ms=args.duration_ms,
        workflow=args.workflow,
    )
    sys.exit(0)
