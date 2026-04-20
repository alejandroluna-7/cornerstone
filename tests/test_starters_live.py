"""Live quality gate for Cornerstone starters.

Generates each starter into a temp directory, installs its runtime deps, and
runs the full pytest suite (unit + BDD). A starter that cannot generate a
project with 100% passing tests MUST NOT be merged.

Marked `slow` — excluded from the default fast-feedback run, included in CI
via `pytest -m slow` or `pytest tests/test_starters_live.py`.
"""

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
STARTERS_ROOT = REPO_ROOT / "cornerstone" / "data" / "starters"

# ──────────────────────────────────────────────────────────────────────────────
# Starter matrix — add new starters here to include them in the quality gate.
# Each entry: (starter_name, extra_pip_deps_not_in_pyproject)
# ──────────────────────────────────────────────────────────────────────────────
STARTERS_UNDER_TEST = [
    (
        "agents",
        ["pytest-cov", "bandit", "ruff"],
    ),
    (
        "mcp",
        ["fastmcp", "pytest-bdd"],
    ),
    (
        "api",
        [
            "fastapi",
            "uvicorn",
            "sqlalchemy",
            "asyncpg",
            "pydantic",
            "pydantic-settings",
            "starlette",
            "httpx",
            "pytest-bdd",
            "pytest-asyncio",
        ],
    ),
    (
        "cli",
        ["fastmcp", "pytest-bdd"],
    ),
]

pytestmark = pytest.mark.slow


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────


def _generate(starter: str, tmp_path: Path) -> Path:
    """Generate a starter project into tmp_path; return the project directory."""
    from cookiecutter.main import cookiecutter  # type: ignore[import]

    cookiecutter(
        str(STARTERS_ROOT / starter),
        no_input=True,
        output_dir=str(tmp_path),
    )
    dirs = [d for d in tmp_path.iterdir() if d.is_dir()]
    assert len(dirs) == 1, f"Expected 1 generated dir for {starter!r}, got: {dirs}"
    return dirs[0]


def _install(project_dir: Path, extra_deps: list[str]) -> None:
    """Install test dependencies without relying on pyproject build-backend."""
    if extra_deps:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--quiet"] + extra_deps,
            check=True,
            capture_output=True,
        )


def _run_tests(project_dir: Path) -> subprocess.CompletedProcess:
    """Run pytest for the generated project and return the CompletedProcess.

    Adds both the project root and src/ (for src-layout starters like mcp) to
    PYTHONPATH so packages are importable without a build step.
    """
    import os

    src_dir = project_dir / "src"
    pythonpath_parts = [str(project_dir)]
    if src_dir.is_dir():
        pythonpath_parts.append(str(src_dir))

    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(
        pythonpath_parts + ([existing] if existing else [])
    )

    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
        cwd=str(project_dir),
        env=env,
        capture_output=True,
        text=True,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Parametrised test
# ──────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("starter,extra_deps", STARTERS_UNDER_TEST)
def test_starter_tests_pass(starter, extra_deps, tmp_path):
    """Generate <starter>, install its deps, run pytest — must exit 0."""
    project_dir = _generate(starter, tmp_path)
    _install(project_dir, extra_deps)
    result = _run_tests(project_dir)

    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)

    assert result.returncode == 0, (
        f"Tests FAILED for starter '{starter}'.\n\n"
        f"--- stdout ---\n{result.stdout}\n"
        f"--- stderr ---\n{result.stderr}"
    )
