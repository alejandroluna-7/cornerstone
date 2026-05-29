"""Cornerstone CLI — dual-mode routing (ADR-0026 §3).

Factory mode: scaffold new projects, list starters, start Factory MCP server.
Runtime mode: project health, ADR gate, start Runtime MCP server.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _add_factory_commands(subparsers: argparse._SubParsersAction) -> None:
    new_p = subparsers.add_parser("new", help="Scaffold a new project or agent skill")
    new_p.add_argument(
        "subtype", nargs="?", choices=["agent", "rtk"], help="Subtype to create"
    )
    new_p.add_argument("skill_name", nargs="?", help="Name for the new agent skill")
    new_p.add_argument("--starter", "-s", help="Starter name (e.g. mcp, api)")
    new_p.add_argument("--name", "-n", help="Project display name")
    new_p.add_argument("--output-dir", "-o", help="Output directory")
    new_p.add_argument(
        "--list", "-l", action="store_true", help="List available starters"
    )
    new_p.add_argument(
        "--evolve",
        metavar="PATH",
        help="Base skill to evolve from (creates two sub-agents)",
    )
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


def _add_runtime_commands(subparsers: argparse._SubParsersAction) -> None:
    status_p = subparsers.add_parser("status", help="Check project readiness")
    status_p.add_argument("--json", action="store_true")
    subparsers.add_parser("init", help="Initialise .cornerstone marker")

    adopt_p = subparsers.add_parser(
        "adopt",
        help="Adopt a brownfield project into Cornerstone governance (ADR-0055)",
    )
    adopt_p.add_argument(
        "path", nargs="?", default=".", help="Path to the project to adopt"
    )
    adopt_p.add_argument(
        "--plan-only",
        action="store_true",
        help="Run Phases 1-2 only (archaeology + target design) and print the migration plan",
    )
    adopt_p.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Non-interactive: auto-approve checkpoints and apply Phase 5",
    )
    adopt_p.add_argument(
        "--branch",
        metavar="NAME",
        help="Git branch name for the adoption (default: adopt/<project-name>)",
    )

    register_p = subparsers.add_parser(
        "register", help="Register this project in Lodge (ADR-0112)"
    )
    register_p.add_argument(
        "--path", "-p", default="", help="Project path (default: current directory)"
    )
    register_p.add_argument("--slug", default="", help="Override project slug")
    register_p.add_argument("--starter", default="", help="Override starter name")
    register_p.add_argument(
        "--github-repo", default="", help="Override GitHub repo (owner/repo)"
    )

    config_p = subparsers.add_parser("config", help="Configure project settings")
    config_p.add_argument(
        "--provider", choices=["claude", "gemini"], help="Set the primary LLM provider"
    )
    config_p.add_argument("--model", help="Set the primary LLM model")
    config_p.add_argument(
        "--fallback",
        choices=["true", "false"],
        help="Enable/disable automatic provider fallback",
    )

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


def _add_governance_commands(subparsers: argparse._SubParsersAction) -> None:
    adr_p = subparsers.add_parser("adr-gate", help="Run the ADR gate check")
    adr_p.add_argument("--changed-files", metavar="FILES", default="")
    adr_p.add_argument("--new-files", metavar="FILES", default="")
    adr_p.add_argument("--commit-message", metavar="MSG", default="")
    adr_p.add_argument("--skip-adr", action="store_true", default=False)

    subparsers.add_parser("gitflow-gate", help="Run the Gitflow enforcement gate")
    subparsers.add_parser("semver-gate", help="Run the SemVer bump gate")

    commit_p = subparsers.add_parser(
        "commit-gate", aliases=["check-commit"], help="Check atomic commit gate"
    )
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

    eval_p = subparsers.add_parser("eval", help="Run E2E swarm evaluation")
    eval_p.add_argument(
        "--legacy-app",
        default="tests/fixtures/legacy_app",
        help="Path to legacy app sandbox (relative to repo root)",
    )
    eval_p.add_argument(
        "--dry-run", action="store_true", help="Print swarm command without executing"
    )
    eval_p.add_argument(
        "--model", default="", help="Override LLM model (default: from .cornerstone)"
    )
    eval_p.add_argument(
        "--starter",
        default="base",
        help="Starter to evaluate: base|api|cli|mcp|pipeline|archaeology|agents|all (default: base)",
    )

    subparsers.add_parser(
        "gitops-gate", help="Run the GitOps enforcement gate (ADR-0047)"
    )

    check_mermaid_p = subparsers.add_parser(
        "check-mermaid", help="Validate .mermaid file syntax (ADR-0084)"
    )
    check_mermaid_p.add_argument(
        "files", nargs="*", help="Files to check (default: auto-discover *.mermaid)"
    )
    check_mermaid_p.add_argument(
        "--full",
        action="store_true",
        help="Full validation via @mermaid-js/mermaid-cli (requires npx)",
    )

    rtk_p = subparsers.add_parser(
        "rtk", help="RTK token-compression integration (ADR-0058)"
    )
    rtk_sub = rtk_p.add_subparsers(dest="rtk_command", required=True)

    rtk_install_p = rtk_sub.add_parser("install", help="Install RTK binary")
    rtk_install_p.add_argument(
        "--method", choices=["binary", "cargo", "local"], default="binary"
    )
    rtk_install_p.add_argument("--version", default="latest")
    rtk_install_p.add_argument("--dest", default="")
    rtk_install_p.add_argument(
        "--source", default="", help="Local binary path (--method local)"
    )
    rtk_install_p.add_argument(
        "--verify-sha256",
        default="",
        dest="verify_sha256",
        help="Expected SHA-256 hex digest of the downloaded archive (--method binary)",
    )

    rtk_init_p = rtk_sub.add_parser("init", help="Activate RTK for the current session")
    rtk_init_p.add_argument("--scope", choices=["project", "global"], default="project")
    rtk_init_p.add_argument("--dry-run", action="store_true")
    rtk_init_p.add_argument("--shell", default="", help="bash|zsh|fish|powershell")
    rtk_init_p.add_argument("--yes", "-y", action="store_true")

    rtk_status_p = rtk_sub.add_parser("status", help="Show RTK integration state")
    rtk_status_p.add_argument("--json", action="store_true")

    rtk_uninstall_p = rtk_sub.add_parser("uninstall", help="Deactivate RTK")
    rtk_uninstall_p.add_argument(
        "--scope", choices=["project", "global"], default="project"
    )
    rtk_uninstall_p.add_argument("--remove-binary", action="store_true")
    rtk_uninstall_p.add_argument("--yes", "-y", action="store_true")


def _add_adr_mgmt_commands(subparsers: argparse._SubParsersAction) -> None:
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


def _add_flow_commands(subparsers: argparse._SubParsersAction) -> None:
    flow_p = subparsers.add_parser(
        "flow", help="Gitflow wrapper for the branch strategy in ADR-0036"
    )
    flow_sub = flow_p.add_subparsers(dest="flow_command", required=True)

    flow_sub.add_parser("init", help="Initialize Git Flow base branches")

    for target in ["feature", "release", "hotfix"]:
        target_p = flow_sub.add_parser(target, help=f"Manage {target} branches")
        target_sub = target_p.add_subparsers(dest="flow_action", required=True)

        start_p = target_sub.add_parser("start", help=f"Start a new {target}")
        if target in ["release", "hotfix"]:
            start_p.add_argument(
                "name",
                nargs="?",
                help=f"Version for the {target} (optional if --bump is used)",
            )
            start_p.add_argument(
                "--bump",
                choices=["major", "minor", "patch"],
                help="Automatically bump the latest git tag",
            )
        else:
            start_p.add_argument("name", help=f"Name for the {target}")

        finish_p = target_sub.add_parser("finish", help=f"Finish a {target} locally")
        finish_p.add_argument(
            "name",
            nargs="?",
            default=None,
            help=f"Name/version for the {target} (defaults to current branch · ADR-0077)",
        )

        publish_p = target_sub.add_parser(
            "publish", help=f"Publish a {target} to origin"
        )
        publish_p.add_argument(
            "name",
            nargs="?",
            default=None,
            help=f"Name/version for the {target} (defaults to current branch · ADR-0077)",
        )

    tag_p = flow_sub.add_parser("tag", help="Manage git tags and semantic versions")
    tag_sub = tag_p.add_subparsers(dest="flow_action", required=True)
    tag_sub.add_parser("latest", help="Show the latest semantic version tag")
    bump_p = tag_sub.add_parser("bump", help="Show the next bumped version")
    bump_p.add_argument("level", choices=["major", "minor", "patch"])


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cornerstone")
    parser.add_argument(
        "--mode",
        choices=["factory", "runtime"],
        help="Force CLI mode (default: auto-detect)",
    )
    parser.add_argument("--version", action="store_true", help="Print version")
    subparsers = parser.add_subparsers(dest="command")

    _add_factory_commands(subparsers)
    _add_runtime_commands(subparsers)
    _add_governance_commands(subparsers)
    _add_adr_mgmt_commands(subparsers)
    _add_flow_commands(subparsers)

    login_p = subparsers.add_parser(
        "login", help="Authenticate with a Cornerstone Server (device flow, FM-13)"
    )
    login_p.add_argument("--server-url", default="", help="Cornerstone Server URL")
    login_p.add_argument(
        "--no-browser",
        action="store_true",
        help="Skip browser redirect; use manual API key entry via secure prompt",
    )

    subparsers.add_parser("mcp", help="Start MCP server (factory or runtime)")
    subparsers.add_parser("version", help="Print version")

    doctor_p = subparsers.add_parser(
        "doctor", help="Run diagnostics and fix common issues"
    )
    doctor_p.add_argument(
        "--fix", action="store_true", help="Apply fixes automatically"
    )

    upgrade_p = subparsers.add_parser(
        "upgrade", help="Check for CLI updates and upgrade automatically"
    )
    upgrade_p.add_argument(
        "--branch",
        default="staging",
        help="Branch to upgrade from (default: staging for now)",
    )

    upgrade_p.add_argument(
        "--check",
        action="store_true",
        help="Only check for updates and print a warning if available",
    )
    upgrade_p.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip confirmation prompt (for non-interactive / CI use)",
    )

    update_p = subparsers.add_parser(
        "update", help="Update project to latest template version"
    )
    update_p.add_argument(
        "--dry-run", action="store_true", help="Show what would be updated"
    )

    return parser


def _print_version() -> None:
    from cornerstone import __version__  # noqa: PLC0415

    print(f"cornerstone {__version__}")


def _factory_starters() -> int:
    from cornerstone.domain.scaffold import list_starters_data  # noqa: PLC0415

    for s in list_starters_data():
        print(f"  {s['name']}: {s.get('description', '')}")
    return 0


def _factory_new_agent(args: argparse.Namespace) -> int:
    from cornerstone.domain.agent_creator import run_agent_creator  # noqa: PLC0415

    skill_name = getattr(args, "skill_name", None)
    if not skill_name:
        print("cornerstone new agent: skill name required", file=sys.stderr)
        return 1

    skills_root_arg = getattr(args, "skills_root", None)
    skills_root = (
        Path(skills_root_arg) if skills_root_arg else Path.cwd() / ".agents" / "skills"
    )
    evolve_path_arg = getattr(args, "evolve", None)
    evolve_path = Path(evolve_path_arg) if evolve_path_arg else None

    mode = "create"
    if getattr(args, "eval_only", False):
        mode = "eval-only"
    elif evolve_path:
        mode = "evolve"

    try:
        run_agent_creator(skill_name, skills_root, evolve_path, mode=mode)
    except Exception as exc:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        print(f"cornerstone new agent: {exc}", file=sys.stderr)
        return 1
    return 0


def _factory_new(args: argparse.Namespace) -> int:
    from cornerstone.domain.scaffold import list_starters_data, scaffold_project  # noqa: PLC0415

    subtype = getattr(args, "subtype", None)
    if subtype == "agent":
        return _factory_new_agent(args)
    if getattr(args, "list", False):
        return _factory_starters()

    starter = getattr(args, "starter", None)
    if not starter:
        if subtype == "rtk":
            starter = "rtk"
        else:
            starter = "base"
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
        from cornerstone.domain.sync import sync_agents  # noqa: PLC0415

        sync_agents(project_root=Path(result["path"]), verbose=False)
    except Exception as exc:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        print(f"cornerstone new: {exc}", file=sys.stderr)
        return 1
    return 0


def _runtime_status(args: argparse.Namespace) -> int:
    from cornerstone.domain.status import check_status  # noqa: PLC0415

    return check_status(json_output=getattr(args, "json", False))


def _runtime_init() -> int:
    from cornerstone.domain.init_cmd import init_project  # noqa: PLC0415

    return init_project(Path.cwd())


def _runtime_sync(args: argparse.Namespace) -> int:
    from cornerstone.domain.sync import sync_agents, sync_local  # noqa: PLC0415

    verbose = not getattr(args, "quiet", False)
    caps_arg = getattr(args, "capabilities", None)
    capabilities = [c.strip() for c in caps_arg.split(",")] if caps_arg else None
    local_path = getattr(args, "local", None)

    if local_path:
        return sync_local(Path(local_path), capabilities or ["common"], verbose=verbose)
    return sync_agents(capabilities=capabilities, verbose=verbose)


def _runtime_adr_gate() -> int:
    from cornerstone.domain.adr import main as _adr_main  # noqa: PLC0415

    idx = -1
    if "adr-gate" in sys.argv:
        idx = sys.argv.index("adr-gate")

    if idx != -1:
        _adr_main(sys.argv[idx + 1 :])
    else:
        _adr_main([])
    return 0


def _runtime_gitflow_gate() -> int:
    from cornerstone.domain.gitflow import main as _gitflow_main  # noqa: PLC0415

    idx = -1
    if "gitflow-gate" in sys.argv:
        idx = sys.argv.index("gitflow-gate")

    if idx != -1:
        _gitflow_main(sys.argv[idx + 1 :])
    else:
        _gitflow_main([])
    return 0


def _runtime_semver_gate() -> int:
    from cornerstone.domain.semver import main as _semver_main  # noqa: PLC0415

    idx = -1
    if "semver-gate" in sys.argv:
        idx = sys.argv.index("semver-gate")

    if idx != -1:
        _semver_main(sys.argv[idx + 1 :])
    else:
        _semver_main([])
    return 0


def _runtime_check_commit() -> int:
    from cornerstone.domain.commit import main as _commit_main  # noqa: PLC0415

    idx = -1
    if "commit-gate" in sys.argv:
        idx = sys.argv.index("commit-gate")
    elif "check-commit" in sys.argv:
        idx = sys.argv.index("check-commit")

    if idx != -1:
        _commit_main(sys.argv[idx + 1 :])
    else:
        _commit_main([])
    return 0


def _runtime_emit_event() -> int:
    from cornerstone.domain.emit import main as _emit_main  # noqa: PLC0415

    idx = sys.argv.index("emit-event")
    _emit_main(sys.argv[idx + 1 :])
    return 0


def _runtime_eval(args: argparse.Namespace) -> int:
    from cornerstone.domain.eval import run_evaluation  # noqa: PLC0415

    try:
        run_evaluation(
            legacy_app_path=getattr(args, "legacy_app", "tests/fixtures/legacy_app"),
            dry_run=getattr(args, "dry_run", False),
            model=getattr(args, "model", ""),
            starter=getattr(args, "starter", "base"),
        )
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


def _runtime_rtk(args: argparse.Namespace) -> int:
    from cornerstone.domain.rtk import (  # noqa: PLC0415
        install_rtk,
        init_rtk,
        status_rtk,
        uninstall_rtk,
    )

    cmd = getattr(args, "rtk_command", None)
    if cmd == "install":
        return install_rtk(
            method=getattr(args, "method", "binary"),
            version=getattr(args, "version", "latest"),
            dest=Path(args.dest) if getattr(args, "dest", "") else None,
            source=getattr(args, "source", ""),
            verify_sha256=getattr(args, "verify_sha256", ""),
        )
    if cmd == "init":
        return init_rtk(
            scope=getattr(args, "scope", "project"),
            dry_run=getattr(args, "dry_run", False),
            shell=getattr(args, "shell", ""),  # nosec B604
            yes=getattr(args, "yes", False),
        )
    if cmd == "status":
        return status_rtk(json_output=getattr(args, "json", False))
    if cmd == "uninstall":
        return uninstall_rtk(
            scope=getattr(args, "scope", "project"),
            remove_binary=getattr(args, "remove_binary", False),
            yes=getattr(args, "yes", False),
        )
    print(f"Unknown rtk subcommand: {cmd}", file=sys.stderr)
    return 1


def _runtime_check_mermaid(args: argparse.Namespace) -> int:
    from cornerstone.domain.check_mermaid import main as _mermaid_main  # noqa: PLC0415

    return _mermaid_main(
        files=getattr(args, "files", []),
        full=getattr(args, "full", False),
    )


def _runtime_gitops_gate() -> int:
    """Proxy to tools/gitops_gate.py — reads $ARGUMENTS from environment."""
    import subprocess  # noqa: PLC0415  # nosec B404

    gate = Path.cwd() / "tools" / "gitops_gate.py"
    if not gate.exists():
        gate = Path(__file__).resolve().parent.parent / "tools" / "gitops_gate.py"
    result = subprocess.run([sys.executable, str(gate)], check=False)  # nosec B603, B607
    return result.returncode


def _runtime_adr_mgmt(args: argparse.Namespace) -> int:  # pylint: disable=too-many-return-statements
    from cornerstone.domain.adr_mgmt import (  # noqa: PLC0415
        _refresh_index,
        init_adr,
        list_adrs,
        new_adr,
        supersede_adr,
    )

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
    return 1


def _dispatch(args: argparse.Namespace) -> int:
    from cornerstone.context import ContextMode, detect_context  # noqa: PLC0415

    if args.command in ("new", "starters"):
        return _run_factory(args.command, args)

    try:
        mode, _ = detect_context(Path.cwd(), args.mode)
    except Exception:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        mode = ContextMode.RUNTIME

    if mode == ContextMode.FACTORY:
        return _run_factory(args.command, args)
    return _run_runtime(args.command, args)


def _run_factory(command: str | None, args: argparse.Namespace) -> int:
    if command == "starters":
        return _factory_starters()
    if command == "new":
        return _factory_new(args)
    if command == "mcp":
        from cornerstone.adapters.inbound.mcp_factory import serve_mcp  # noqa: PLC0415

        serve_mcp()
        return 0
    if command in ("version", None) or getattr(args, "version", False) is True:
        _print_version()
        return 0
    print(f"Unknown factory command: {command}", file=sys.stderr)
    return 1


def _run_runtime_core(command: str, args: argparse.Namespace) -> int | None:  # pylint: disable=too-many-return-statements
    """Handle core runtime commands."""
    if command == "mcp":
        from cornerstone.adapters.inbound.mcp_runtime import serve_mcp  # noqa: PLC0415

        serve_mcp()
        return 0
    if command == "config":
        return _runtime_config(args)
    if command == "init":
        return _runtime_init()
    if command == "doctor":
        from cornerstone.domain.doctor import run_doctor  # noqa: PLC0415

        return run_doctor(Path.cwd(), fix=getattr(args, "fix", False))
    return None


def _runtime_register(args: argparse.Namespace) -> int:
    from cornerstone.domain.register import register_project  # noqa: PLC0415

    raw_path = getattr(args, "path", "")
    return register_project(
        path=Path(raw_path) if raw_path else None,
        slug=getattr(args, "slug", "") or None,
        starter=getattr(args, "starter", "") or None,
        github_repo=getattr(args, "github_repo", "") or None,
    )


def _run_runtime_extended(command: str, args: argparse.Namespace) -> int | None:  # pylint: disable=too-many-return-statements
    """Handle extended runtime commands."""
    if command == "status":
        return _runtime_status(args)
    if command == "sync":
        return _runtime_sync(args)
    if command == "emit-event":
        return _runtime_emit_event()
    if command == "upgrade":
        from cornerstone.domain.self_update import run_upgrade  # noqa: PLC0415

        return run_upgrade(
            branch=getattr(args, "branch", "staging"),
            check_only=getattr(args, "check", False),
            yes=getattr(args, "yes", False),
        )
    if command == "update":
        from cornerstone.domain.update import run_update  # noqa: PLC0415

        return run_update(Path.cwd(), dry_run=getattr(args, "dry_run", False))
    if command == "adopt":
        from cornerstone.domain.adopt import adopt_project  # noqa: PLC0415

        return adopt_project(
            Path(getattr(args, "path", ".")),
            plan_only=getattr(args, "plan_only", False),
            yes=getattr(args, "yes", False),
            branch=getattr(args, "branch", None),
        )
    if command == "eval":
        return _runtime_eval(args)
    if command == "rtk":
        return _runtime_rtk(args)
    if command == "flow":
        from cornerstone.domain.flow import main as flow_main  # noqa: PLC0415

        return flow_main(args)
    if command == "login":
        from cornerstone.domain.login import run_login  # noqa: PLC0415

        return run_login(
            server_url=getattr(args, "server_url", ""),
            no_browser=getattr(args, "no_browser", False),
        )
    if command == "register":
        return _runtime_register(args)
    return None


def _run_runtime_gates(command: str, args: argparse.Namespace) -> int | None:
    """Handle gate-related commands."""
    _no_arg_gates = {
        "adr-gate": _runtime_adr_gate,
        "gitflow-gate": _runtime_gitflow_gate,
        "semver-gate": _runtime_semver_gate,
        "gitops-gate": _runtime_gitops_gate,
    }
    if command in ("commit-gate", "check-commit"):
        return _runtime_check_commit()
    if command in _no_arg_gates:
        return _no_arg_gates[command]()
    if command == "adr":
        return _runtime_adr_mgmt(args)
    if command == "check-mermaid":
        return _runtime_check_mermaid(args)
    return None


def _run_runtime(command: str | None, args: argparse.Namespace) -> int:
    if command == "version" or (
        command is None and getattr(args, "version", False) is True
    ):
        _print_version()
        return 0

    if command is None:
        print(
            "No command specified. Use 'cornerstone --help' for usage.", file=sys.stderr
        )
        return 1

    res = _run_runtime_core(command, args)
    if res is not None:
        return res

    res = _run_runtime_extended(command, args)
    if res is not None:
        return res

    res = _run_runtime_gates(command, args)
    if res is not None:
        return res

    print(f"Unknown runtime command: {command}", file=sys.stderr)
    return 1


def _runtime_config(args: argparse.Namespace) -> int:
    import json
    from cornerstone.context import find_project_root

    root = find_project_root()
    if not root:
        print("Error: Not inside a Cornerstone project (.cornerstone missing)")
        return 1

    marker = root / ".cornerstone"
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"Error reading .cornerstone: {e}")
        return 1

    updated = False
    if args.provider is not None:
        data["agent_provider"] = args.provider
        updated = True
        print(f"Set agent_provider = {args.provider}")
    if args.model is not None:
        data["agent_model"] = args.model
        updated = True
        print(f"Set agent_model = {args.model}")
    if args.fallback is not None:
        val = args.fallback == "true"
        data["agent_fallback_enabled"] = val
        updated = True
        print(f"Set agent_fallback_enabled = {val}")

    if updated:
        marker.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("Updated .cornerstone successfully.")
    else:
        print(
            "No configuration changes requested. Provide --provider, --model, or --fallback."
        )

    return 0


def main(argv: list[str] | None = None) -> None:
    from cornerstone.logger import setup_logging  # noqa: PLC0415

    setup_logging()

    parser = _build_parser()
    args = parser.parse_args(argv)
    if (
        args.command is None and getattr(args, "version", False) is True
    ) or args.command == "version":
        _print_version()
        sys.exit(0)
    sys.exit(_dispatch(args))


if __name__ == "__main__":
    main()
