"""Runtime: cornerstone doctor — diagnostic and self-healing tool (ADR-0033, extended by ADR-0044).  # [skip-adr]"""
# pylint: disable=logging-fstring-interpolation

from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import subprocess  # nosec B404
import sys
import urllib.request  # [skip-adr] governed by ADR-0089 — Lodge reachability check
from pathlib import Path
from urllib.parse import urlparse

from cornerstone.logger import get_logger
from cornerstone.domain.status import REQUIRED_ENV_KEYS

_SETTINGS_FILENAME = "settings.json"

_BOOTSTRAP_AGENT_HOOK = {
    "type": "agent",
    "statusMessage": "Bootstrap — loading agent context...",
    "timeout": 60,
    "prompt": (
        "You are the Bootstrap Agent. Your sole purpose is to execute the mandatory "
        "session initialization protocol. Complete every step — do not skip any.\n\n"
        "## Step 1 — Read AGENTS.md\n"
        "Read `AGENTS.md` using the Read tool. This is the Supreme Mandate and contains "
        "the project's context routing table.\n\n"
        "## Step 2 — Verify environment\n"
        "Run: `ls .venv 2>/dev/null && echo EXISTS || echo MISSING`\n"
        "If MISSING, run the bootstrap sequence:\n"
        '```\npython3 -m venv .venv\n.venv/bin/pip install -e ".[dev]"\n'
        ".venv/bin/cornerstone --mode runtime init\n"
        ".venv/bin/cornerstone --mode runtime sync\n```\n\n"
        "## Step 3 — Determine active context\n"
        "Run: `git status --porcelain | awk '{print $2}' | head -20`\n"
        "Apply the routing table from the AGENTS.md you just read to identify which "
        "context file to load.\n\n"
        "## Step 4 — Load the context file\n"
        "Read the context file identified in Step 3 using the Read tool.\n\n"
        "## Step 5 — Emit initialization report\n"
        "Output ONLY this JSON and nothing else:\n"
        '```json\n{"hookSpecificOutput":{"hookEventName":"SessionStart",'
        '"status":"bootstrap_complete","venv":"<exists|bootstrapped>",'
        '"context":"<context-file-loaded>",'
        '"mandate":"Read AGENTS.md + context file before acting. '
        'ADR-First. Batch parallel ops. Route models by tier."}}\n```'
    ),
}

logger = get_logger("cornerstone.doctor")


def _check_python_version() -> bool:
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 11)
    logger.info(
        f"{'✓' if ok else '✗'} Python version: Python {v.major}.{v.minor}.{v.micro}"
    )
    return ok


def _check_node_version() -> bool:
    try:
        node_path = shutil.which("node")
        if not node_path:
            logger.error("✗ Node.js (not found in PATH)")
            return False
        result = subprocess.run(  # nosec B603
            [node_path, "--version"], capture_output=True, text=True, check=False
        )
        if result.returncode == 0:
            version = result.stdout.strip()
            major = int(version.lstrip("v").split(".")[0])
            ok = major >= 20
            logger.info(f"{'✓' if ok else '✗'} Node.js version: {version}")
            if not ok:
                logger.warning("  ! Warning: Node.js 20+ is recommended.")
            return ok
        logger.error("✗ Node.js version: Not found")
        return False
    except FileNotFoundError:
        logger.error("✗ Node.js version: Not found")
        return False


def _check_dependencies(project_root: Path, fix: bool) -> bool:
    missing = []
    pyproject = project_root / "pyproject.toml"
    if pyproject.exists():
        content = pyproject.read_text(encoding="utf-8")
        for dep in ["pytest-cov", "import-linter", "ruff"]:
            if dep not in content:
                missing.append(dep)

    if missing:
        logger.error(f"✗ Missing dependencies in pyproject.toml: {', '.join(missing)}")
        if fix:
            logger.info(f"  -> Fixing: adding {missing} to pyproject.toml...")
            _fix_missing_deps(project_root, missing)
        return False
    logger.info("✓ Dev dependencies (standard set)")
    return True


def _check_marker(project_root: Path, fix: bool) -> bool:
    marker_path = project_root / ".cornerstone"
    ok = marker_path.exists()
    logger.info(f"{'✓' if ok else '✗'} .cornerstone marker")
    if not ok:
        if fix:
            logger.info("  -> Fixing: initializing .cornerstone...")
            from cornerstone.domain.init_cmd import init_project

            init_project(project_root)
        else:
            logger.warning("  ! Hint: run 'cornerstone init' to fix this.")
        return False
    return True


def _prompt_for_key(env_file: Path, key: str) -> None:
    # Check if it's already in environment
    val = os.environ.get(key)
    if not val:
        val = input(f"  Enter value for {key}: ").strip()

    if val:
        with open(env_file, "a", encoding="utf-8") as f:
            f.write(f"{key}={val}\n")
        logger.info(f"  -> Fixed: added {key} to .env")


def _check_env(project_root: Path, fix: bool) -> bool:
    env_file = project_root / ".env"
    if not env_file.exists():
        if fix:
            logger.info("  -> Fixing: creating .env file...")
            env_file.touch()
        else:
            logger.warning("! .env file missing (optional but recommended)")
            return True

    content = env_file.read_text(encoding="utf-8")
    missing_keys = [k for k in REQUIRED_ENV_KEYS if f"{k}=" not in content]

    if missing_keys:
        logger.error(f"✗ Missing keys in .env: {', '.join(missing_keys)}")
        if fix:
            for key in missing_keys:
                _prompt_for_key(env_file, key)
            return True
        return False
    logger.info("✓ .env configuration")
    return True


def _check_skills_sync(project_root: Path, fix: bool) -> bool:
    skills_dir = project_root / ".agents" / "skills"
    # Check if there are any SKILL.md files
    has_skills = any(skills_dir.rglob("SKILL.md")) if skills_dir.exists() else False

    logger.info(f"{'✓' if has_skills else '✗'} Agent skills available")
    if not has_skills:
        if fix:
            logger.info("  -> Fixing: running cornerstone sync...")
            from cornerstone.domain.sync import sync_agents

            sync_agents(project_root=project_root, verbose=False)
            return True
        logger.warning("  ! Hint: run 'cornerstone sync' to download skills.")
        return False
    return True


def _check_gh_auth() -> bool:
    try:
        gh_path = shutil.which("gh")
        if not gh_path:
            logger.error("✗ GitHub CLI Auth (gh not found in PATH)")
            return False
        result = subprocess.run(  # nosec B603
            [gh_path, "auth", "status"], capture_output=True, check=False
        )
        ok = result.returncode == 0
        logger.info(f"{'✓' if ok else '✗'} GitHub CLI Auth")
        if not ok:
            logger.warning("  ! Hint: run 'gh auth login' to fix this.")
        return ok
    except FileNotFoundError:
        logger.error("✗ GitHub CLI: Not found")
        return False


def _check_settings_file(settings_path: Path, label: str, fix: bool) -> bool:
    """Check that one agent settings file exists and has the bootstrap agent hook."""
    if not settings_path.exists():
        logger.error(f"✗ {settings_path}: missing")
        if fix:
            logger.info(
                f"  -> Fixing: creating {settings_path} with bootstrap hooks..."
            )
            _fix_settings_file(settings_path, settings=None)
            return True
        logger.warning("  ! Hint: run 'cornerstone doctor --fix' to create it.")
        return False

    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        logger.error(f"✗ {settings_path}: invalid JSON ({exc})")
        return False

    session_hooks: list[dict] = []
    for entry in settings.get("hooks", {}).get("SessionStart", []):
        session_hooks.extend(entry.get("hooks", []))

    has_agent_hook = any(h.get("type") == "agent" for h in session_hooks)
    has_bash_type = any(h.get("type") == "bash" for h in session_hooks)

    issues = []
    if not has_agent_hook:
        issues.append("missing SessionStart bootstrap agent hook")
    if has_bash_type:
        issues.append('invalid hook type "bash" detected (must be "command")')

    if issues:
        logger.error(f"✗ {settings_path}: {'; '.join(issues)}")
        if fix:
            logger.info(f"  -> Fixing: patching {settings_path}...")
            _fix_settings_file(settings_path, settings=settings)
            return True
        logger.warning("  ! Hint: run 'cornerstone doctor --fix' to patch it.")
        return False

    logger.info(f"✓ {label} hooks ({settings_path})")
    return True


def _fix_settings_file(settings_path: Path, settings: dict | None) -> None:
    """Create or patch an agent settings file with the bootstrap agent hook."""
    settings_path.parent.mkdir(exist_ok=True)

    data: dict = settings if settings is not None else {}
    hooks = data.setdefault("hooks", {})
    session_start: list[dict] = hooks.setdefault("SessionStart", [])

    # Fix any invalid "bash" → "command" entries
    for entry in session_start:
        for h in entry.get("hooks", []):
            if h.get("type") == "bash":
                h["type"] = "command"

    # Find or create the catch-all matcher entry
    catch_all = next((e for e in session_start if e.get("matcher") == "*"), None)
    if catch_all is None:
        catch_all = {"matcher": "*", "hooks": []}
        session_start.append(catch_all)

    # Inject bootstrap agent hook if absent
    entry_hooks: list[dict] = catch_all.setdefault("hooks", [])
    if not any(h.get("type") == "agent" for h in entry_hooks):
        entry_hooks.append(_BOOTSTRAP_AGENT_HOOK)

    settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _fix_hooks(project_root: Path, settings: dict | None) -> None:
    """Fix .claude/settings.json (backwards-compat entry point)."""
    _fix_settings_file(project_root / ".claude" / _SETTINGS_FILENAME, settings)


def _check_hooks(project_root: Path, fix: bool) -> bool:
    """Check both Claude and Gemini settings files for the bootstrap agent hook."""
    claude_ok = _check_settings_file(
        project_root / ".claude" / _SETTINGS_FILENAME, "Claude", fix
    )
    gemini_ok = _check_settings_file(
        project_root / ".gemini" / _SETTINGS_FILENAME, "Gemini", fix
    )
    return claude_ok and gemini_ok


def _check_adoption_stage(project_root: Path) -> bool:
    """Report brownfield adoption stage and warn-mode gates (ADR-0055)."""
    from cornerstone.domain.adopt import gates_in_warn_mode, get_adoption_stage  # noqa: PLC0415

    stage = get_adoption_stage(project_root)
    if stage is None:
        return True  # not an adopted project — nothing to report

    warn_gates = gates_in_warn_mode(project_root)
    if warn_gates:
        logger.warning(
            f"⚠ Adoption stage: {stage!r} — "
            f"{len(warn_gates)} gate(s) still in WARN mode: {', '.join(warn_gates)}"
        )
        logger.info(
            "  ! Hint: complete Phase 4 and run 'cornerstone adopt <path> --yes' "
            "to graduate gates to ENFORCE."
        )
        return False
    logger.info(f"✓ Adoption stage: {stage!r} (no gates in WARN mode)")
    return True


def _check_rtk(
    project_root: Path, fix: bool
) -> bool:  # [skip-adr] advisory-only change, not architecture
    """RTK advisory check — warns when not installed but never blocks.

    RTK requires a Rust binary and is opt-in per project. Absence is expected on
    developer machines that haven't run 'cornerstone rtk install'; failing hard
    would make Rust a transitive prerequisite for every Cornerstone user.
    """
    from cornerstone.domain.rtk import (  # noqa: PLC0415
        _check_rtk_health,
        _read_rtk_marker,
        install_rtk,
    )

    rtk = _read_rtk_marker(project_root)
    if not rtk.get("enabled", False):
        logger.warning(
            "  ! RTK: not enabled (run 'cornerstone rtk install' to activate)"
        )
        return True  # advisory only — do not block

    ok = _check_rtk_health(project_root)
    if ok:
        logger.info("✓ RTK: enabled")
    elif fix:
        logger.info("  -> Fixing: running 'cornerstone rtk install'...")
        method = rtk.get("install_method", "cargo")
        version = rtk.get("pinned_version", "latest") or "latest"
        result = install_rtk(method=method, version=version)
        return result == 0
    else:
        logger.warning(
            "  ! RTK: enabled in config but binary not healthy — run 'cornerstone rtk install'"
        )
    return True  # binary issues are also advisory — Rust may not be available


def _check_mcp_config(project_root: Path, fix: bool) -> bool:
    mcp_json = project_root / ".mcp.json"
    ok = mcp_json.exists()
    logger.info(f"{'✓' if ok else '✗'} .mcp.json configuration")
    if not ok:
        if fix:
            logger.info("  -> Fixing: generating .mcp.json...")
            # Simple fallback generation
            config = {
                "mcpServers": {
                    "runtime": {
                        "command": "python3",
                        "args": ["-m", "cornerstone.cli", "--mode", "runtime", "mcp"],
                    }
                }
            }
            mcp_json.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
            return True
        logger.warning(
            "  ! Hint: .mcp.json is required for agent-runtime connectivity."
        )
        return False

    try:
        json.loads(mcp_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        logger.error("✗ .mcp.json: invalid JSON")
        return False
    return True


def _check_infra_dir(project_root: Path, fix: bool) -> bool:
    # Check if this is a service archetype (api, mcp, or archaeology)
    marker_path = project_root / ".cornerstone"
    is_service = False
    if marker_path.exists():
        try:
            content = marker_path.read_text(encoding="utf-8")
            if any(x in content for x in ["api", "mcp", "archaeology", "pipeline"]):
                is_service = True
        except (OSError, UnicodeDecodeError):
            pass

    if not is_service:
        return True

    infra_dir = project_root / "infra"
    ok = infra_dir.is_dir()
    logger.info(
        f"{'✓' if ok else '✗'} Mandatory 'infra/' directory (service archetype)"
    )
    if not ok:
        if fix:
            logger.info("  -> Fixing: creating infra/ directory...")
            infra_dir.mkdir(exist_ok=True)
            (infra_dir / ".gitkeep").touch()
            return True
        logger.warning("  ! Hint: services must own their IaC in 'infra/'.")
        return False
    return True


def _run_pre_commit_install(project_root: Path) -> bool:
    pre_commit_path = shutil.which("pre-commit")
    if not pre_commit_path:
        logger.warning(
            "  ! pre-commit not found — run: pip install pre-commit && pre-commit install"
        )
        return False
    try:
        subprocess.run(
            [pre_commit_path, "install"],
            check=True,
            capture_output=True,
            cwd=project_root,
        )  # nosec B603, B607
        subprocess.run(
            [pre_commit_path, "install", "--hook-type", "commit-msg"],
            check=True,
            capture_output=True,
            cwd=project_root,
        )  # nosec B603, B607
        logger.info("  -> Fixed: pre-commit hooks installed.")
        return True
    except subprocess.CalledProcessError as exc:
        logger.error(f"  -> Failed to install pre-commit hooks: {exc}")
        return False


def _check_pre_commit(project_root: Path, fix: bool) -> bool:
    pre_commit_hook = project_root / ".git" / "hooks" / "pre-commit"
    installed = (
        pre_commit_hook.exists()
        and "generated by pre-commit"
        in pre_commit_hook.read_text(encoding="utf-8", errors="ignore")
    )
    logger.info(f"{'✓' if installed else '✗'} pre-commit hooks installed")
    if installed:
        return True
    if fix:
        return _run_pre_commit_install(project_root)
    logger.warning("  ! Hint: run 'pre-commit install' or 'cornerstone doctor --fix'.")
    return False


def _extract_https_urls(config: dict) -> list[str]:
    return [
        v.get("url", "")
        for v in config.get("mcpServers", {}).values()
        if isinstance(v, dict) and v.get("url", "").startswith("https://")
    ]


def _verify_tls_host(ctx: ssl.SSLContext, host: str, port: int) -> bool | None:
    """Connect and verify TLS chain. Returns True=ok, False=fail, None=network skip."""
    import socket  # noqa: PLC0415

    try:
        with socket.create_connection((host, port), timeout=5) as raw:  # lgtm[py/insecure-protocol] TLS applied at wrap_socket; min TLSv1.2 set on ctx
            with ctx.wrap_socket(raw, server_hostname=host):
                logger.info(f"✓ TLS chain complete: {host}:{port}")
                return True
    except ssl.SSLCertVerificationError as exc:
        logger.error(f"✗ TLS chain incomplete: {host}:{port} — {exc}")
        logger.warning("  ! Hint: server must send leaf + all intermediate certs.")
        return False
    except OSError as exc:
        logger.warning(f"  ! TLS check skipped (network): {host}:{port} — {exc}")
        return None


def _check_tls_chain(project_root: Path) -> bool:
    """Verify TLS chain completeness for HTTPS MCP server URLs in .mcp.json (FM-17 / #350)."""
    mcp_file = project_root / ".mcp.json"
    if not mcp_file.exists():
        return True
    try:
        config = json.loads(mcp_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return True

    https_urls = _extract_https_urls(config)
    if not https_urls:
        return True

    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2  # [skip-adr] explicit TLS floor; CWE-326 / CodeQL py/insecure-protocol
    results = []
    for url in https_urls:
        parsed = urlparse(url)
        if not parsed.hostname:
            continue
        result = _verify_tls_host(ctx, parsed.hostname, parsed.port or 443)
        if result is not None:
            results.append(result)
    return all(results) if results else True


def _check_server_reachability(_project_root: Path) -> bool:  # [skip-adr] governed by ADR-0089
    """Check if the configured Lodge server is reachable via GET /v1/healthz (ADR-0089)."""
    from cornerstone.domain.login import load_credentials  # noqa: PLC0415

    server_url = os.environ.get("CORNERSTONE_SERVER_URL", "")
    if not server_url:
        creds = load_credentials()
        if creds:
            server_url = creds[0]

    if not server_url:
        logger.warning(
            "  ! Lodge server not configured — run 'cornerstone login --server-url <url>'"
        )
        return True  # advisory only — not all projects need a server configured

    healthz_url = f"{server_url.rstrip('/')}/v1/healthz"
    try:
        with urllib.request.urlopen(healthz_url, timeout=2) as resp:  # nosec B310
            ok = resp.status == 200
            logger.info(f"{'✓' if ok else '✗'} Lodge server reachable ({server_url})")
            return ok
    except Exception:  # pylint: disable=broad-exception-caught
        logger.error(f"✗ Lodge server unreachable: {server_url}")
        logger.warning(
            "  ! Hint: verify Lodge is running. "
            "See 'services/cornerstone-server/' or https://github.com/deagentic/lodge"
        )
        return False


def _check_provision_workflow(
    project_root: Path,
) -> bool:  # [skip-adr] governed by ADR-0104
    """Verify branch-protection-as-code workflow exists and ci.yml SonarQube pattern is correct (ADR-0104)."""
    workflows_dir = project_root / ".github" / "workflows"
    issues: list[str] = []

    provision_wf = workflows_dir / "provision-github.yml"
    if not provision_wf.exists():
        issues.append("provision-github.yml")
        logger.error(
            "✗ provision-github.yml: missing (branch protection not enforced as code)"
        )
        logger.warning(
            "  ! Copy provision-github.yml from the Cornerstone starter for your archetype "
            "and trigger it via 'workflow_dispatch' to apply branch protection on master."
        )
    else:
        logger.info("✓ provision-github.yml (branch protection as code)")

    ci_wf = workflows_dir / "ci.yml"
    if ci_wf.exists():
        content = ci_wf.read_text(encoding="utf-8")

        if re.search(r"^\s+if:.*secrets\.SONAR_TOKEN", content, re.MULTILINE):
            issues.append("ci.yml sonarqube job-level secrets condition")
            logger.error(
                "✗ ci.yml: SonarQube job uses 'secrets.*' in a job-level 'if:' — "
                "GitHub silently treats secrets as empty in job conditions"
            )
            logger.warning(
                "  ! Fix: use 'if: ${{ vars.SONAR_HOST_URL != \"\" }}' at job level "
                "and gate scan steps with a step-level '$GITHUB_OUTPUT' flag."
            )

        has_gitflow_dep = re.search(
            r"needs:[^\n]*gitflow.gate", content, re.MULTILINE
        ) or re.search(r"^\s+-\s+gitflow.gate", content, re.MULTILINE)
        if has_gitflow_dep:
            issues.append("ci.yml job depends on gitflow-gate (cascade skip)")
            logger.error(
                "✗ ci.yml: a job lists 'gitflow-gate' in 'needs:' — "
                "gitflow-gate is skipped on push events, which cascades to dependent jobs"
            )
            logger.warning(
                "  ! Fix: remove 'gitflow-gate' from the dependent job's 'needs:' list."
            )

    if not issues:
        logger.info(
            "✓ CI workflow patterns (provision-github.yml, SonarQube condition)"
        )

    return len(issues) == 0


def run_doctor(project_root: Path, fix: bool = False) -> int:
    """Run diagnostics and optionally fix issues."""
    logger.info("\n[doctor] Running diagnostics...")

    results = [
        _check_python_version(),
        _check_node_version(),
        _check_gh_auth(),
        _check_marker(project_root, fix),
        _check_dependencies(project_root, fix),
        _check_env(project_root, fix),
        _check_skills_sync(project_root, fix),
        _check_hooks(project_root, fix),
        _check_adoption_stage(project_root),
        _check_rtk(project_root, fix),
        _check_pre_commit(project_root, fix),
        _check_mcp_config(project_root, fix),
        _check_infra_dir(project_root, fix),
        _check_tls_chain(project_root),
        _check_provision_workflow(project_root),
        _check_server_reachability(project_root),  # ADR-0089  # [skip-adr]
    ]

    issues_found = results.count(False)
    if issues_found > 0:
        logger.info(f"\n[doctor] Found {issues_found} issue(s).")
        if not fix:
            logger.info(
                "[doctor] Run 'cornerstone doctor --fix' to attempt remediation."
            )
        return 1

    logger.info("\n[doctor] All systems nominal.")
    return 0


def _fix_missing_deps(project_root: Path, deps: list[str]) -> None:
    pyproject = project_root / "pyproject.toml"
    if not pyproject.exists():
        return

    content = pyproject.read_text(encoding="utf-8")
    lines = content.splitlines()
    new_lines = []

    # Try to find 'dev = [' line and insert after it
    in_dev = False
    for line in lines:
        new_lines.append(line)
        if "[project.optional-dependencies]" in line:
            in_dev = True
        elif in_dev and "dev = [" in line:
            for dep in deps:
                new_lines.append(f'    "{dep}",')
            in_dev = False

    pyproject.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
