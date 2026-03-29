"""Runtime: cornerstone doctor — diagnostic and self-healing tool (ADR-0033)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from cornerstone.runtime.status import REQUIRED_ENV_KEYS


def _check_python_version() -> bool:
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 11)
    print(f"{'✓' if ok else '✗'} Python version: Python {v.major}.{v.minor}.{v.micro}")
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
            print(f"{'✓' if ok else '✗'} Node.js version: {version}")
            if not ok:
                print("  ! Warning: Node.js 20+ is recommended.")
            return ok
        print("✗ Node.js version: Not found")
        return False
    except FileNotFoundError:
        print("✗ Node.js version: Not found")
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
        print(f"✗ Missing dependencies in pyproject.toml: {', '.join(missing)}")
        if fix:
            print(f"  -> Fixing: adding {missing} to pyproject.toml...")
            _fix_missing_deps(project_root, missing)
        return False
    print("✓ Dev dependencies (standard set)")
    return True


def _check_marker(project_root: Path, fix: bool) -> bool:
    marker_path = project_root / ".cornerstone"
    ok = marker_path.exists()
    print(f"{'✓' if ok else '✗'} .cornerstone marker")
    if not ok:
        if fix:
            print("  -> Fixing: initializing .cornerstone...")
            from cornerstone.runtime.init_cmd import init_marker

            init_marker(project_root)
        else:
            print("  ! Hint: run 'cornerstone init' to fix this.")
        return False
    return True


def _check_env(project_root: Path) -> bool:
    env_file = project_root / ".env"
    if not env_file.exists():
        print("! .env file missing (optional but recommended)")
        return True
    content = env_file.read_text(encoding="utf-8")
    missing_keys = [k for k in REQUIRED_ENV_KEYS if f"{k}=" not in content]
    if missing_keys:
        print(f"✗ Missing keys in .env: {', '.join(missing_keys)}")
        return False
    print("✓ .env configuration")
    return True


def run_doctor(project_root: Path, fix: bool = False) -> int:
    """Run diagnostics and optionally fix issues."""
    print("\n[doctor] Running diagnostics...")

    results = [
        _check_python_version(),
        _check_node_version(),
        _check_marker(project_root, fix),
        _check_dependencies(project_root, fix),
        _check_env(project_root),
    ]

    issues_found = results.count(False)
    if issues_found > 0:
        print(f"\n[doctor] Found {issues_found} issue(s).")
        if not fix:
            print(
                "[doctor] Run 'cornerstone doctor --fix' to attempt automated remediation."
            )
        return 1

    print("\n[doctor] All systems nominal.")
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
            in_dev = False  # Done

    pyproject.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
