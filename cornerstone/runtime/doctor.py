"""Runtime: cornerstone doctor — diagnostic and self-healing tool (ADR-0033)."""
# pylint: disable=logging-fstring-interpolation

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from cornerstone.logger import get_logger
from cornerstone.runtime.status import REQUIRED_ENV_KEYS

_SETTINGS_FILENAME = "settings.json"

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
        result = subprocess.run(
            ["node", "--version"], capture_output=True, text=True, check=False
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
            from cornerstone.runtime.init_cmd import init_project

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
            from cornerstone.runtime.sync import sync_agents

            sync_agents(project_root=project_root, verbose=False)
            return True
        logger.warning("  ! Hint: run 'cornerstone sync' to download skills.")
        return False
    return True


def _check_gh_auth() -> bool:
    try:
        result = subprocess.run(
            ["gh", "auth", "status"], capture_output=True, check=False
        )
        ok = result.returncode == 0
        logger.info(f"{'✓' if ok else '✗'} GitHub CLI Auth")
        if not ok:
            logger.warning("  ! Hint: run 'gh auth login' to fix this.")
        return ok
    except FileNotFoundError:
        logger.error("✗ GitHub CLI: Not found")
        return False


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
