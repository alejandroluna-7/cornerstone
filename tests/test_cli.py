"""Tests for cornerstone.cli — uses subprocess to exercise the real entry point."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from cornerstone.factory.new import scaffold_project

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run(*args, cwd=None):
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "cornerstone.cli", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
    )


# ---------------------------------------------------------------------------
# version command
# ---------------------------------------------------------------------------


def test_cli_version_prints_version():
    result = _run("--version")
    assert result.returncode == 0
    assert "0." in result.stdout


# ---------------------------------------------------------------------------
# factory mode (force via --mode factory so no starters.yml walk is needed)
# ---------------------------------------------------------------------------


def test_cli_starters_lists_starters():
    result = _run("--mode", "factory", "starters", cwd=str(REPO_ROOT))
    assert result.returncode == 0
    assert "base" in result.stdout


def test_cli_factory_mcp_importable():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from cornerstone.factory.mcp import serve_mcp; print('ok')",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "ok" in result.stdout


# ---------------------------------------------------------------------------
# runtime mode — tests run from inside a generated project
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def generated_base_project(tmp_path_factory):
    out = tmp_path_factory.mktemp("projects")
    result = scaffold_project("base", "test-proj", str(out))
    return Path(result["path"])


def test_cli_runtime_mcp_importable():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from cornerstone.runtime.mcp import serve_mcp; print('ok')",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "ok" in result.stdout


def test_cli_runtime_version_from_project(generated_base_project):
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    result = subprocess.run(
        [sys.executable, "-m", "cornerstone.cli", "--version"],
        capture_output=True,
        text=True,
        cwd=str(generated_base_project),
        env=env,
    )
    assert result.returncode == 0
    assert "0." in result.stdout


# ---------------------------------------------------------------------------
# ContextError — bare directory with no markers
# ---------------------------------------------------------------------------


def test_starters_works_without_context(tmp_path):
    """starters and new are bootstrap commands — they work from any directory."""
    result = _run("starters", cwd=str(tmp_path))
    assert result.returncode == 0
    assert "base" in result.stdout


def test_runtime_command_errors_without_context(tmp_path):
    """Runtime-only commands (status) still require a .cornerstone marker."""
    result = _run("status", cwd=str(tmp_path))
    assert result.returncode != 0


# ---------------------------------------------------------------------------
# check-mermaid command (ADR-0084)
# ---------------------------------------------------------------------------


def test_cli_check_mermaid_no_files(tmp_path):
    """check-mermaid exits 0 when no .mermaid files are present."""
    result = _run("check-mermaid", cwd=str(tmp_path))
    assert result.returncode == 0


def test_cli_check_mermaid_valid_file(tmp_path):
    """check-mermaid exits 0 for a syntactically clean .mermaid file."""
    (tmp_path / "arch.mermaid").write_text("graph LR\n  A --> B\n")
    result = _run("check-mermaid", cwd=str(tmp_path))
    assert result.returncode == 0
    assert "OK" in result.stdout


def test_cli_check_mermaid_backtick_error(tmp_path):
    """check-mermaid exits 1 when a file contains backticks."""
    (tmp_path / "bad.mermaid").write_text("graph LR\n  A[`node`] --> B\n")
    result = _run("check-mermaid", cwd=str(tmp_path))
    assert result.returncode == 1
    assert "FAILED" in result.stdout


def test_cli_check_mermaid_explicit_file(tmp_path):
    """check-mermaid accepts explicit file paths as positional arguments."""
    good = tmp_path / "ok.mermaid"
    good.write_text("graph TD\n  X --> Y\n")
    result = _run("check-mermaid", str(good), cwd=str(tmp_path))
    assert result.returncode == 0
    assert "OK" in result.stdout
