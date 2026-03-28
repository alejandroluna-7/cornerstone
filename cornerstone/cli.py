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

    subparsers.add_parser("new", help="Scaffold a new project")
    subparsers.add_parser("starters", help="List available starters")
    subparsers.add_parser("mcp", help="Start MCP server (factory or runtime)")
    subparsers.add_parser("version", help="Print version")

    status_p = subparsers.add_parser("status", help="Check project readiness")
    status_p.add_argument("--json", action="store_true")
    subparsers.add_parser("init", help="Initialise .cornerstone marker")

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


def _factory_new(args: argparse.Namespace) -> int:
    from cornerstone.factory.new import scaffold_project  # noqa: PLC0415

    name = getattr(args, "name", None) or input("Project name: ").strip()
    scaffold_project("base", name)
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


def _run_runtime(command: str | None, args: argparse.Namespace) -> int:
    if command == "mcp":
        from cornerstone.runtime.mcp import serve_mcp  # noqa: PLC0415

        serve_mcp()
        return 0
    if command == "status":
        return _runtime_status(args)
    if command == "init":
        return _runtime_init()
    if command in ("version", None) or getattr(args, "version", False):
        _print_version()
        return 0
    print(f"Unknown runtime command: {command}", file=sys.stderr)
    return 1


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _dispatch(args: argparse.Namespace) -> int:
    """Detect context and route to factory or runtime handler."""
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
