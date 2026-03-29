"""Cornerstone CLI — dual-mode routing (ADR-0026 §3).

Factory mode  : scaffold new projects, list starters, start Factory MCP server.
Runtime mode  : project health, ADR gate, start Runtime MCP server.
"""

from __future__ import annotations

import argparse
import sys

from cornerstone.context import ContextError, ContextMode, detect_context


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cornerstone", description="Cornerstone CLI")
    parser.add_argument(
        "--mode", choices=["factory", "runtime"], help="Override context detection"
    )
    parser.add_argument("--version", action="store_true", help="Print version")
    subparsers = parser.add_subparsers(dest="command")

    new_p = subparsers.add_parser("new", help="Scaffold a new project or agent skill")
    new_p.add_argument(
        "subtype",
        nargs="?",
        default=None,
        help="'agent' to create/evolve a skill via LLM; omit for project scaffolding",
    )
    new_p.add_argument(
        "skill_name", nargs="?", default=None, help="Skill name (agent mode)"
    )
    new_p.add_argument(
        "--starter", default="base", help="Starter template name (default: base)"
    )
    new_p.add_argument("--name", default=None, help="Project name")
    new_p.add_argument(
        "--output-dir", default=".", help="Where to create the project (default: .)"
    )
    new_p.add_argument(
        "--list", action="store_true", help="List available starters and exit"
    )
    # agent sub-mode flags
    new_p.add_argument("--evolve", metavar="PATH", help="Path to proposed new SKILL.md")
    new_p.add_argument(
        "--eval-only",
        action="store_true",
        help="Generate evals only (no SKILL.md changes)",
    )
    new_p.add_argument(
        "--skills-root",
        metavar="PATH",
        help="Root of skills directory (default: .agents/skills/)",
    )

    subparsers.add_parser("starters", help="List available starters")
    subparsers.add_parser("mcp", help="Start MCP server (factory or runtime)")
    subparsers.add_parser("version", help="Print version")

    status_p = subparsers.add_parser("status", help="Check project readiness")
    status_p.add_argument("--json", action="store_true")
    subparsers.add_parser("init", help="Initialise .cornerstone marker")

    sync_p = subparsers.add_parser(
        "sync", help="Sync agent skills from cornerstone-agents repo"
    )
    sync_p.add_argument(
        "--upgrade", action="store_true", help="Bump agents_ref to latest tag then sync"
    )
    sync_p.add_argument(
        "--local", metavar="PATH", help="Sync from a local agents repo path (offline)"
    )
    sync_p.add_argument(
        "--capabilities",
        metavar="CAP,...",
        help="Override declared capabilities (comma-separated)",
    )
    sync_p.add_argument("--quiet", action="store_true", help="Suppress progress output")

    adr_p = subparsers.add_parser("adr-gate", help="Run the ADR gate check")
    adr_p.add_argument("--changed-files", metavar="FILES", default="")
    adr_p.add_argument("--new-files", metavar="FILES", default="")
    adr_p.add_argument("--commit-message", metavar="MSG", default="")
    adr_p.add_argument("--skip-adr", action="store_true", default=False)

    commit_p = subparsers.add_parser("check-commit", help="Check atomic commit gate")
    commit_p.add_argument("commit_msg_file", nargs="?")
    commit_p.add_argument("--message", "-m")

    emit_p = subparsers.add_parser("emit-event", help="Emit ci.run telemetry event")
    emit_p.add_argument("--adr-gate-passed", default="false")
    emit_p.add_argument("--tests-passed", default="false")
    emit_p.add_argument("--lint-passed", default="false")
    emit_p.add_argument("--run-id", default="")
    emit_p.add_argument("--ref", default="")
    emit_p.add_argument("--commit-sha", default="")
    emit_p.add_argument("--duration-ms", type=int, default=0)
    emit_p.add_argument("--workflow", default="CI")

    adr_mgmt_p = subparsers.add_parser(
        "adr", help="Manage ADRs (init, new, list, supersede)"
    )
    adr_mgmt_sub = adr_mgmt_p.add_subparsers(dest="adr_command")

    adr_mgmt_sub.add_parser("init", help="Initialise ADR directory and index.md")

    adr_new_p = adr_mgmt_sub.add_parser("new", help="Create a new ADR")
    adr_new_p.add_argument("title", help="ADR title")

    adr_mgmt_sub.add_parser("list", help="List all ADRs")

    adr_mgmt_sub.add_parser("refresh", help="Regenerate index.md from ADR files")

    adr_sup_p = adr_mgmt_sub.add_parser("supersede", help="Mark an ADR as superseded")
    adr_sup_p.add_argument(
        "old_id", type=int, help="Number of the old ADR to supersede"
    )
    adr_sup_p.add_argument("new_id", type=int, help="Number of the new ADR")

    return parser


# ---------------------------------------------------------------------------
# Version helper
# ---------------------------------------------------------------------------


def _print_version() -> None:
    from cornerstone import __version__  # noqa: PLC0415

    print(f"cornerstone {__version__}")


# ---------------------------------------------------------------------------
# Factory mode dispatch
# ---------------------------------------------------------------------------


def _factory_starters() -> int:
    from cornerstone.factory.new import list_starters_data  # noqa: PLC0415

    for s in list_starters_data():
        print(f"  {s['name']}: {s.get('description', '')}")
    return 0


def _factory_new_agent(args: argparse.Namespace) -> int:
    from pathlib import Path  # noqa: PLC0415

    from cornerstone.factory.agent_creator import run_agent_creator  # noqa: PLC0415

    skill_name = getattr(args, "skill_name", None)
    if not skill_name:
        print("cornerstone new agent: skill name required", file=sys.stderr)
        print(
            "  usage: cornerstone new agent <skill-name> [--evolve PATH]",
            file=sys.stderr,
        )
        return 1

    skills_root_arg = getattr(args, "skills_root", None)
    skills_root = (
        Path(skills_root_arg) if skills_root_arg else Path.cwd() / ".agents" / "skills"
    )

    evolve_path_arg = getattr(args, "evolve", None)
    evolve_path = Path(evolve_path_arg) if evolve_path_arg else None

    eval_only = getattr(args, "eval_only", False)
    if eval_only:
        mode = "eval-only"
    elif evolve_path:
        mode = "evolve"
    else:
        mode = "create"

    try:
        run_agent_creator(skill_name, skills_root, evolve_path, mode=mode)
    except Exception as exc:  # noqa: BLE001
        print(f"cornerstone new agent: {exc}", file=sys.stderr)
        return 1
    return 0


def _factory_new(args: argparse.Namespace) -> int:
    from pathlib import Path  # noqa: PLC0415
    from cornerstone.factory.new import list_starters_data, scaffold_project  # noqa: PLC0415

    if getattr(args, "subtype", None) == "agent":
        return _factory_new_agent(args)

    if getattr(args, "list", False):
        return _factory_starters()

    starter = getattr(args, "starter", "base") or "base"
    name = getattr(args, "name", None) or input("Project name: ").strip()
    output_dir = getattr(args, "output_dir", ".") or "."

    known = [s["name"] for s in list_starters_data()]
    if starter not in known:
        print(
            f"cornerstone: unknown starter {starter!r}. Known: {known}", file=sys.stderr
        )
        return 1

    try:
        result = scaffold_project(starter, name, output_dir=output_dir)
        print(f"  created: {result['path']} ({result['files_created']} files)")

        # Initial skill sync (ADR-0029 §4)
        from cornerstone.runtime.sync import sync_agents  # noqa: PLC0415

        sync_agents(project_root=Path(result["path"]), verbose=False)
    except Exception as exc:  # noqa: BLE001
        print(f"cornerstone new: {exc}", file=sys.stderr)
        return 1
    return 0


def _run_factory(command: str | None, args: argparse.Namespace) -> int:
    if command == "starters":
        return _factory_starters()
    if command == "new":
        return _factory_new(args)
    if command == "mcp":
        from cornerstone.factory.mcp import serve_mcp  # noqa: PLC0415

        serve_mcp()
        return 0
    if command in ("version", None) or getattr(args, "version", False):
        _print_version()
        return 0
    print(f"Unknown factory command: {command}", file=sys.stderr)
    return 1


# ---------------------------------------------------------------------------
# Runtime mode dispatch
# ---------------------------------------------------------------------------


def _runtime_status(args: argparse.Namespace) -> int:
    from cornerstone.runtime.status import check_status  # noqa: PLC0415

    return check_status(json_output=getattr(args, "json", False))


def _runtime_init() -> int:
    from cornerstone.runtime.init_cmd import init_project  # noqa: PLC0415

    return init_project()


def _runtime_sync(args: argparse.Namespace) -> int:
    from pathlib import Path  # noqa: PLC0415

    from cornerstone.runtime.sync import sync_agents, sync_local  # noqa: PLC0415

    verbose = not getattr(args, "quiet", False)
    caps_arg = getattr(args, "capabilities", None)
    capabilities = [c.strip() for c in caps_arg.split(",")] if caps_arg else None
    local_path = getattr(args, "local", None)

    if local_path:
        return sync_local(Path(local_path), capabilities or ["common"], verbose=verbose)
    return sync_agents(capabilities=capabilities, verbose=verbose)


def _runtime_adr_gate() -> int:
    from cornerstone.runtime.adr import main  # noqa: PLC0415

    idx = sys.argv.index("adr-gate")
    main(sys.argv[idx + 1 :])
    return 0


def _runtime_check_commit() -> int:
    from cornerstone.runtime.commit import main  # noqa: PLC0415

    idx = sys.argv.index("check-commit")
    main(sys.argv[idx + 1 :])
    return 0


def _runtime_emit_event() -> int:
    from cornerstone.runtime.emit import main  # noqa: PLC0415

    idx = sys.argv.index("emit-event")
    main(sys.argv[idx + 1 :])
    return 0


def _runtime_adr_mgmt(args: argparse.Namespace) -> int:
    from cornerstone.runtime.adr_mgmt import (
        init_adr,
        list_adrs,
        new_adr,
        supersede_adr,
        _refresh_index,  # noqa: PLC0415
    )
    from pathlib import Path  # noqa: PLC0415

    root = Path.cwd()
    cmd = args.adr_command

    if cmd == "init":
        return init_adr(root)
    if cmd == "new":
        return new_adr(root, args.title)
    if cmd == "list":
        entries = list_adrs(root)
        if not entries:
            print("No ADRs found.")
            return 0
        print(f"\n{'ID':<10} | {'Title':<40} | {'Status':<15} | {'Date':<10}")
        print("-" * 85)
        for e in entries:
            print(
                f"ADR-{e['number']:<6} | {e['title'][:40]:<40} | {e['status'][:15]:<15} | {e['date']:<10}"
            )
        print()
        return 0
    if cmd == "refresh":
        _refresh_index(root)
        return 0
    if cmd == "supersede":
        return supersede_adr(root, args.old_id, args.new_id)

    print(f"Unknown ADR command: {cmd}", file=sys.stderr)
    return 1


def _run_runtime(command: str | None, args: argparse.Namespace) -> int:
    if command == "mcp":
        from cornerstone.runtime.mcp import serve_mcp  # noqa: PLC0415

        serve_mcp()
        return 0
    if command == "status":
        return _runtime_status(args)
    if command == "init":
        return _runtime_init()
    if command == "sync":
        return _runtime_sync(args)
    if command == "adr-gate":
        return _runtime_adr_gate()
    if command == "check-commit":
        return _runtime_check_commit()
    if command == "emit-event":
        return _runtime_emit_event()
    if command == "adr":
        return _runtime_adr_mgmt(args)
    if command in ("version", None) or getattr(args, "version", False):
        _print_version()
        return 0
    print(f"Unknown runtime command: {command}", file=sys.stderr)
    return 1


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


_FACTORY_BOOTSTRAP_COMMANDS = {"new", "starters", "version"}


def _dispatch(args: argparse.Namespace) -> int:
    """Detect context and route to factory or runtime handler.

    Bootstrap commands (new, starters, version) always run as factory — they
    are the entry point for creating a project and must not require an existing
    .cornerstone marker or starters.yml to be present.
    """
    if args.command in _FACTORY_BOOTSTRAP_COMMANDS or getattr(args, "version", False):
        return _run_factory(args.command, args)

    try:
        mode, _root = detect_context(mode_override=args.mode)
    except ContextError as exc:
        print(f"cornerstone: {exc}", file=sys.stderr)
        return 1

    if mode == ContextMode.FACTORY:
        return _run_factory(args.command, args)
    return _run_runtime(args.command, args)


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if getattr(args, "version", False) or args.command == "version":
        _print_version()
        sys.exit(0)

    sys.exit(_dispatch(args))


if __name__ == "__main__":
    main()
