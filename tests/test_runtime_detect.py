"""Tests for cornerstone.runtime.detect (ADR-0055)."""

from pathlib import Path

import pytest

from cornerstone.runtime.detect import (
    _detect_architecture_style,
    _detect_frameworks,
    _detect_has_adr,
    _detect_has_ci,
    _detect_has_tests,
    _detect_language,
    _recommend_starter,
    detect_project,
)


# ---------------------------------------------------------------------------
# _detect_language
# ---------------------------------------------------------------------------


def test_detect_language_python(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')")
    assert _detect_language(tmp_path) == "python"


def test_detect_language_typescript(tmp_path):
    (tmp_path / "app.ts").write_text("const x: number = 1;")
    assert _detect_language(tmp_path) == "typescript"


def test_detect_language_go(tmp_path):
    (tmp_path / "main.go").write_text("package main")
    assert _detect_language(tmp_path) == "go"


def test_detect_language_unknown(tmp_path):
    assert _detect_language(tmp_path) == "unknown"


# ---------------------------------------------------------------------------
# _detect_frameworks
# ---------------------------------------------------------------------------


def test_detect_frameworks_fastapi(tmp_path):
    (tmp_path / "app.py").write_text("from fastapi import FastAPI\napp = FastAPI()")
    assert "fastapi" in _detect_frameworks(tmp_path)


def test_detect_frameworks_typer(tmp_path):
    (tmp_path / "cli.py").write_text("import typer\napp = typer.Typer()")
    assert "typer" in _detect_frameworks(tmp_path)


def test_detect_frameworks_mcp(tmp_path):
    (tmp_path / "server.py").write_text("from mcp.server import Server\n")
    assert "mcp" in _detect_frameworks(tmp_path)


def test_detect_frameworks_none(tmp_path):
    (tmp_path / "plain.py").write_text("x = 1\n")
    assert _detect_frameworks(tmp_path) == []


# ---------------------------------------------------------------------------
# _detect_has_tests
# ---------------------------------------------------------------------------


def test_detect_has_tests_true(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_app.py").write_text("def test_nothing(): pass")
    assert _detect_has_tests(tmp_path) is True


def test_detect_has_tests_false(tmp_path):
    (tmp_path / "app.py").write_text("x = 1")
    assert _detect_has_tests(tmp_path) is False


def test_detect_has_tests_empty_tests_dir(tmp_path):
    (tmp_path / "tests").mkdir()
    assert _detect_has_tests(tmp_path) is False


# ---------------------------------------------------------------------------
# _detect_has_ci
# ---------------------------------------------------------------------------


def test_detect_has_ci_github(tmp_path):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    assert _detect_has_ci(tmp_path) is True


def test_detect_has_ci_gitlab(tmp_path):
    (tmp_path / ".gitlab-ci.yml").write_text("stages: [build]")
    assert _detect_has_ci(tmp_path) is True


def test_detect_has_ci_none(tmp_path):
    assert _detect_has_ci(tmp_path) is False


# ---------------------------------------------------------------------------
# _detect_has_adr
# ---------------------------------------------------------------------------


def test_detect_has_adr_true(tmp_path):
    adr_dir = tmp_path / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-0001-something.md").write_text("# ADR-0001")
    assert _detect_has_adr(tmp_path) is True


def test_detect_has_adr_empty_dir(tmp_path):
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    assert _detect_has_adr(tmp_path) is False


def test_detect_has_adr_missing(tmp_path):
    assert _detect_has_adr(tmp_path) is False


# ---------------------------------------------------------------------------
# _detect_architecture_style
# ---------------------------------------------------------------------------


def test_detect_architecture_style_hexagonal(tmp_path):
    (tmp_path / "ports").mkdir()
    (tmp_path / "domain").mkdir()
    assert _detect_architecture_style(tmp_path) == "hexagonal"


def test_detect_architecture_style_mvc(tmp_path):
    (tmp_path / "models.py").write_text("")
    (tmp_path / "views.py").write_text("")
    assert _detect_architecture_style(tmp_path) == "mvc"


def test_detect_architecture_style_flat(tmp_path):
    for i in range(5):
        (tmp_path / f"module{i}.py").write_text("x = 1")
    assert _detect_architecture_style(tmp_path) == "flat"


def test_detect_architecture_style_unknown(tmp_path):
    assert _detect_architecture_style(tmp_path) == "unknown"


# ---------------------------------------------------------------------------
# _recommend_starter
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "language,frameworks,style,expected",
    [
        ("python", ["mcp"], "unknown", "mcp"),
        ("python", ["fastapi"], "flat", "api"),
        ("python", ["flask"], "flat", "api"),
        ("python", ["django"], "mvc", "api"),
        ("python", ["typer"], "flat", "cli"),
        ("python", ["click"], "flat", "cli"),
        ("python", [], "hexagonal", "api"),
        ("python", [], "flat", "base"),
        ("go", [], "unknown", "base"),
    ],
)
def test_recommend_starter(language, frameworks, style, expected):
    assert _recommend_starter(language, frameworks, style) == expected


# ---------------------------------------------------------------------------
# detect_project — integration (brownfield fixture)
# ---------------------------------------------------------------------------


def test_detect_project_brownfield_fixture():
    fixture = Path(__file__).parent / "fixtures" / "brownfield_app"
    result = detect_project(fixture)

    assert result["language"] == "python"
    assert result["has_tests"] is False
    assert result["has_ci"] is False
    assert result["has_adr"] is False
    assert result["has_cornerstone"] is False
    assert result["recommended_starter"] in (
        "base",
        "cli",
        "api",
        "mcp",
        "pipeline",
        "agents",
    )


def test_detect_project_returns_all_keys(tmp_path):
    (tmp_path / "app.py").write_text("x = 1")
    result = detect_project(tmp_path)
    expected_keys = {
        "language",
        "frameworks",
        "has_tests",
        "has_ci",
        "has_adr",
        "has_rtk",
        "has_cornerstone",
        "architecture_style",
        "recommended_starter",
    }
    assert set(result.keys()) == expected_keys


def test_detect_project_cornerstoned_project(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "base"}')
    (tmp_path / "app.py").write_text("x = 1")
    result = detect_project(tmp_path)
    assert result["has_cornerstone"] is True
