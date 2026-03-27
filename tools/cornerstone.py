#!/usr/bin/env python3
"""
cornerstone.py — Health-check CLI for the Cornerstone Agentic CI platform.

The ``cornerstone status`` command answers one question: "Is this project
ready for an agentic session?"  It aggregates four orthogonal readiness
checks into a single pass/fail verdict, either as a human-readable
table or as machine-readable JSON so CI jobs can act on the result.

Architecture note
-----------------
Each check is implemented as a private ``_check_*`` function that returns
a plain ``bool``.  This keeps the individual probe logic isolated and
testable in isolation.  ``check_status`` acts as the orchestrator,
collecting all results before deciding the final exit code — this means
ALL checks always run, even if an earlier one fails, which gives operators
a complete picture in a single invocation.

ADR reference
-------------
ADR-0016 — Cornerstone Status Command specifies the exact checks and
output contract that this module implements.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

try:
    import yaml as _yaml

    _HAS_YAML = True
except ImportError:
    _HAS_YAML = False

# ---------------------------------------------------------------------------
# Starters registry
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parent.parent
_STARTERS_FILE = _REPO_ROOT / "starters.yml"


def _parse_starters_yaml(path: Path) -> dict:
    """Minimal YAML parser for starters.yml when PyYAML is unavailable."""
    starters: dict = {}
    current_name: str | None = None
    current: dict = {}
    in_stack = False
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip()
            if not line or line.lstrip().startswith("#"):
                continue
            in_stack = _parse_starters_line(
                line, starters, current_name, current, in_stack
            )
            if line.startswith("  ") and not line.startswith("    "):
                current_name = line.strip().rstrip(":")
                current = {}
                in_stack = False
    if current_name:
        starters[current_name] = current
    return starters


def _apply_field(stripped: str, current: dict) -> bool:
    """Parse a 4-space-indented field line into current. Returns new in_stack."""
    if stripped == "stack:":
        current["stack"] = []
        return True
    if ":" in stripped:
        k, _, v = stripped.partition(":")
        current[k.strip()] = v.strip() or None
    return False


def _parse_starters_line(
    line: str, starters: dict, current_name, current: dict, in_stack: bool
) -> bool:
    """Process one line of starters.yml, mutating starters/current in-place. Returns new in_stack."""
    if line.startswith("  ") and not line.startswith("    "):
        if current_name:
            starters[current_name] = current
        return False
    if line.startswith("    ") and not line.startswith("      ") and current_name:
        return _apply_field(line.strip(), current)
    if line.startswith("      - ") and in_stack and current_name:
        current.setdefault("stack", []).append(line.strip().lstrip("- "))
    return in_stack


def _load_starters() -> dict:
    """Load the starters registry from starters.yml."""
    if not _STARTERS_FILE.exists():
        return {}
    if _HAS_YAML:
        with open(_STARTERS_FILE, encoding="utf-8") as f:
            data = _yaml.safe_load(f)
        return data.get("starters", {})
    return _parse_starters_yaml(_STARTERS_FILE)


def list_starters() -> int:
    """Print available starters from starters.yml."""
    starters = _load_starters()
    if not starters:
        print("[!] No starters found. Expected starters.yml at repo root.")
        return 1
    print("\nAvailable Cornerstone starters:\n")
    for name, spec in starters.items():
        desc = spec.get("description", "")
        ref = spec.get("reference") or ""
        ref_str = f"  (reference: {ref})" if ref else ""
        print(f"  {name:<15} {desc}")
        if ref_str:
            print(f"  {'':<15} {ref_str}")
    print()
    print("Usage:  cornerstone new --starter <name>")
    return 0


def _pick_starter_interactively(starters: dict) -> str | None:
    """Prompt the user to pick a starter by number or name. Returns name or None on abort."""
    print("\nSelect a Cornerstone starter:\n")
    names = list(starters.keys())
    for i, n in enumerate(names, 1):
        desc = starters[n].get("description", "")
        print(f"  [{i}] {n:<15} {desc}")
    print()
    try:
        choice = input("Enter number or name: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return None
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        return names[int(choice) - 1]
    if choice in starters:
        return choice
    print(f"[!] Unknown starter: {choice!r}")
    return None


def create_project(starter: str | None, name: str | None) -> int:
    """Scaffold a new project using the specified starter (or interactive picker)."""
    starters = _load_starters()
    if not starters:
        print(
            "[!] starters.yml not found or empty. Run from the Cornerstone repo root."
        )
        return 1

    if not starter:
        starter = _pick_starter_interactively(starters)
        if not starter:
            return 1

    if starter not in starters:
        print(f"[!] Unknown starter: {starter!r}")
        print(f"    Available: {', '.join(starters)}")
        return 1

    spec = starters[starter]
    template_path = _REPO_ROOT / spec.get("directory", f"starters/{starter}")

    if not template_path.exists():
        print(f"[!] Starter template not found: {template_path}")
        print(f"    The '{starter}' starter has not been implemented yet.")
        return 1

    try:
        from cookiecutter.main import cookiecutter  # pylint: disable=import-outside-toplevel
    except ImportError:
        print("[!] cookiecutter is not installed. Run: pip install cookiecutter")
        return 1

    extra_context: dict = {"project_name": name} if name else {}

    print(f"\n[cornerstone new] Using starter: {starter}")
    print(f"  Template: {template_path.relative_to(_REPO_ROOT)}")
    if spec.get("reference"):
        print(f"  Reference implementation: {spec['reference']}")
    print()

    cookiecutter(
        str(template_path),
        extra_context=extra_context or None,
        no_input=bool(extra_context),
    )
    return 0


REQUIRED_ENV_KEYS = ["AGENTIC_TELEMETRY_URL", "SQUIT_API_KEY"]
SYNC_MAX_AGE_HOURS = 24


def _get_env_value(base_dir: str, key: str) -> str | None:
    """
    Read a single variable's value from the ``.env`` file in *base_dir*.

    Why a dedicated parser instead of ``python-dotenv``?
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    Cornerstone must run inside a freshly cloned repo **before** any
    dependency installation.  Pulling in a third-party library for a
    six-line operation would create a chicken-and-egg problem.  The
    minimal parser here handles the 99 % case (``KEY=value`` lines,
    comment lines that start with ``#``) without external deps.

    Parameters
    ----------
    base_dir:
        Directory that should contain the ``.env`` file (typically the
        project root, i.e. ``"."``).
    key:
        The variable name to look up, e.g. ``"AGENTIC_TELEMETRY_URL"``.

    Returns
    -------
    str | None
        The raw string value if the key is found, or ``None`` when the
        file does not exist or the key is absent.
    """
    env_file = Path(base_dir) / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return None


def _check_env(base_dir: str = ".") -> bool:
    """
    Verify that the ``.env`` file exists and declares all required keys.

    Why this check matters
    ~~~~~~~~~~~~~~~~~~~~~~
    Agentic sessions depend on ``AGENTIC_TELEMETRY_URL`` (where the
    observability sink lives) and ``SQUIT_API_KEY`` (the credential for
    the SQUIT evaluation API).  If either key is missing, agents will
    fail at runtime with cryptic errors rather than a clean "not
    configured" message.  This check surfaces the gap *before* any agent
    is started.

    The check intentionally only validates *presence* of the keys, not
    their values — value validation is done lazily by the service that
    consumes each variable.

    Parameters
    ----------
    base_dir:
        Project root directory.  Defaults to the current working
        directory so the function is useful both from CLI invocations and
        from tests that pass a temp directory.

    Returns
    -------
    bool
        ``True`` when the ``.env`` file exists and every entry in
        ``REQUIRED_ENV_KEYS`` appears as a key.
    """
    env_file = Path(base_dir) / ".env"
    if not env_file.exists():
        return False
    keys = {
        line.split("=")[0].strip()
        for line in env_file.read_text().splitlines()
        if "=" in line and not line.strip().startswith("#")
    }
    return all(k in keys for k in REQUIRED_ENV_KEYS)


def _check_observability(base_dir: str = ".") -> bool:
    """
    Probe the observability service's ``/healthz`` endpoint.

    How it works
    ~~~~~~~~~~~~
    1. Resolve the base URL from the ``.env`` file (preferred) or from
       the process environment (fallback).  The fallback allows CI
       pipelines to inject the URL via a secret without a committed
       ``.env`` file.
    2. Issue an HTTP GET to ``{url}/healthz`` with a 5-second timeout.
    3. Return ``True`` only when the HTTP status code is exactly 200.

    Why a /healthz GET instead of a TCP ping?
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    A TCP connection proves the host is reachable, but not that the
    application is running and healthy.  ``/healthz`` is a lightweight,
    standardised endpoint that exercises the application layer and
    confirms the service can accept requests from the agent's network
    context.

    Parameters
    ----------
    base_dir:
        Project root directory used to locate the ``.env`` file.

    Returns
    -------
    bool
        ``True`` when ``/healthz`` responds with HTTP 200 within the
        5-second timeout; ``False`` on any error (network, timeout,
        non-200 status, missing URL).
    """
    url = _get_env_value(base_dir, "AGENTIC_TELEMETRY_URL") or os.environ.get(
        "AGENTIC_TELEMETRY_URL"
    )
    if not url:
        return False
    try:
        with urllib.request.urlopen(  # nosec B310  # URL sourced from config/env, not user input
            f"{url.rstrip('/')}/healthz", timeout=5
        ) as response:
            return response.status == 200
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def _check_github_auth() -> bool:
    """
    Confirm the GitHub CLI (``gh``) is authenticated in the current environment.

    Why ``gh auth status`` and not the REST API?
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ``gh auth status`` reads the local credential store managed by the
    ``gh`` binary — the same store that CI steps (``gh pr create``,
    ``gh issue comment``, etc.) use.  Querying the REST API directly
    would only prove that a token is present in an env var, not that the
    ``gh`` binary itself is properly configured.  Agents issue ``gh``
    commands, so we need to validate the binary's state.

    Returns
    -------
    bool
        ``True`` when ``gh auth status`` exits with code 0; ``False``
        when the binary is not found (``FileNotFoundError``) or the call
        times out (10 s).
    """
    try:
        result = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            timeout=10,
            check=False,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _check_skills_sync(base_dir: str = ".") -> bool:
    """
    Confirm the agent-skills bundle was synced within the last 24 hours.

    Background
    ~~~~~~~~~~
    Agent skills live in a centralised repository and are distributed
    to each project via a sync step (similar to ``git submodule update``
    or an ``rsync`` from the KDB).  The sync process touches the file
    ``.agents/.last_sync`` as its final action, so its ``mtime`` serves
    as a cheap, reliable signal of freshness without parsing any
    structured log.

    The 24-hour window (``SYNC_MAX_AGE_HOURS``) is a deliberate
    balance: short enough that agents always run with skills that
    include recent fixes, long enough that daily developer workflows
    don't require a sync before every session.

    Parameters
    ----------
    base_dir:
        Project root directory.

    Returns
    -------
    bool
        ``True`` when ``.agents/.last_sync`` exists and its modification
        time is within ``SYNC_MAX_AGE_HOURS`` of now.
    """
    sync_file = Path(base_dir) / ".agents" / ".last_sync"
    if not sync_file.exists():
        return False
    mtime = datetime.fromtimestamp(sync_file.stat().st_mtime)
    return datetime.now() - mtime < timedelta(hours=SYNC_MAX_AGE_HOURS)


def check_status(json_output: bool, base_dir: str = ".") -> int:
    """
    Run all health checks and report the aggregated result.

    Orchestration strategy
    ~~~~~~~~~~~~~~~~~~~~~~
    All four checks are executed unconditionally so the operator gets a
    complete picture in one call (short-circuit evaluation would hide
    downstream failures).  The results are stored in a dict keyed by a
    stable name so the JSON contract (ADR-0016) remains stable as new
    checks are added.

    Output modes
    ~~~~~~~~~~~~
    * **Human** (default): Prints a one-line symbol + label per check
      (``✓`` / ``✗``).  Designed for interactive ``cornerstone status``
      invocations in a terminal.
    * **JSON** (``--json``): Emits a structured object with a top-level
      ``status`` field (``"healthy"`` | ``"unhealthy"``) and a
      ``checks`` object with per-check booleans.  Designed for CI
      pipeline steps that need to parse the result.

    Parameters
    ----------
    json_output:
        When ``True``, print machine-readable JSON instead of the
        human-readable table.
    base_dir:
        Project root directory forwarded to each check function.

    Returns
    -------
    int
        ``0`` when every check passes; ``1`` otherwise.  Intended to be
        passed directly to ``sys.exit()``.
    """
    checks: dict[str, bool] = {
        "environment": _check_env(base_dir),
        "observability_service": _check_observability(base_dir),
        "github_auth": _check_github_auth(),
        "skills_sync": _check_skills_sync(base_dir),
    }

    all_ok = all(checks.values())

    if json_output:
        print(
            json.dumps(
                {"status": "healthy" if all_ok else "unhealthy", "checks": checks},
                indent=2,
            )
        )
    else:

        def sym(ok: bool) -> str:
            return "✓" if ok else "✗"

        print(f"{sym(checks['environment'])} Environment")
        print(f"{sym(checks['observability_service'])} Observability Service")
        print(f"{sym(checks['github_auth'])} GitHub Auth")
        print(f"{sym(checks['skills_sync'])} Agent Skills Sync")

    return 0 if all_ok else 1


def main() -> None:
    """
    Entry point for the ``cornerstone`` CLI.

    Parses command-line arguments and dispatches to the appropriate
    sub-command handler.  Currently only ``status`` is implemented;
    future sub-commands (``sync``, ``validate``, etc.) will be added as
    new ``add_parser`` blocks here.

    The function exits the process directly via ``sys.exit`` so that the
    return code is propagated correctly when the script is invoked from a
    shell or CI step.
    """
    parser = argparse.ArgumentParser(
        description="Cornerstone CLI — Agentic CI platform for DeAcero"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # cornerstone new
    new_parser = subparsers.add_parser(
        "new", help="Scaffold a new project from a Cornerstone starter"
    )
    new_parser.add_argument(
        "--starter",
        "-s",
        metavar="NAME",
        help="Starter name (base, mcp, api, …). Interactive picker if omitted.",
    )
    new_parser.add_argument(
        "--name",
        "-n",
        metavar="NAME",
        help="Project name (skips that prompt).",
    )
    new_parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        dest="list_starters",
        help="List available starters and exit.",
    )

    # cornerstone starters
    subparsers.add_parser("starters", help="List available Cornerstone starters")

    # cornerstone status
    status_parser = subparsers.add_parser(
        "status", help="Check the health of the agentic infrastructure"
    )
    status_parser.add_argument(
        "--json", action="store_true", help="Output machine-readable JSON"
    )

    eval_parser = subparsers.add_parser(
        "eval", help="Run the Polyglot E2E Swarm Evaluation Sandbox"
    )
    eval_parser.add_argument(
        "--legacy-app-path",
        type=str,
        default="tests/e2e_swarm/legacy_app",
        help="Path to the legacy app sandbox",
    )
    eval_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scaffold environment but do not invoke the LLM Swarm",
    )
    eval_parser.add_argument(
        "--model",
        type=str,
        choices=["claude", "gemini"],
        default="claude",
        help="LLM model to evaluate",
    )

    args = parser.parse_args()

    if args.command == "new":
        if args.list_starters:
            sys.exit(list_starters())
        sys.exit(create_project(args.starter, args.name))
    elif args.command == "starters":
        sys.exit(list_starters())
    elif args.command == "status":
        sys.exit(check_status(args.json))
    elif args.command == "eval":
        # Import dynamically so we don't slow down the `cornerstone status` command
        base_dir = Path(__file__).resolve().parent
        if str(base_dir) not in sys.path:
            sys.path.insert(0, str(base_dir))
        import run_swarm_eval  # pylint: disable=import-error

        run_swarm_eval.run_evaluation(args.legacy_app_path, args.dry_run, args.model)
        sys.exit(0)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
