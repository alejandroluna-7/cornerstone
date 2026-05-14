"""Runtime: cornerstone detect — map project signals to a Cornerstone archetype (ADR-0055)."""

from __future__ import annotations

from pathlib import Path

_FRAMEWORK_PATTERNS: dict[str, list[str]] = {
    "fastapi": ["fastapi", "from fastapi", "import fastapi"],
    "flask": ["from flask", "import flask"],
    "django": ["from django", "import django", "django.conf"],
    "typer": ["import typer", "from typer", "typer.command", "typer.run"],
    "click": ["import click", "from click", "@click."],
    "mcp": ["mcp", "modelcontextprotocol", "mcp.server"],
}

_CI_FILES = (
    ".github/workflows",
    ".gitlab-ci.yml",
    "Jenkinsfile",
    ".circleci/config.yml",
    "azure-pipelines.yml",
    ".travis.yml",
    "buildkite.yml",
)


def _detect_language(root: Path) -> str:
    patterns = {
        "*.py": "python",
        "*.ts": "typescript",
        "*.js": "javascript",
        "*.go": "go",
        "*.java": "java",
        "*.rs": "rust",
    }
    for pattern, lang in patterns.items():
        if list(root.rglob(pattern)):
            return lang
    return "unknown"


def _detect_frameworks(root: Path) -> list[str]:
    source_content = ""
    for py_file in list(root.rglob("*.py"))[:50]:
        try:
            source_content += py_file.read_text(
                encoding="utf-8", errors="ignore"
            ).lower()
        except OSError:
            pass
    for js_file in list(root.rglob("*.ts"))[:25] + list(root.rglob("*.js"))[:25]:
        try:
            source_content += js_file.read_text(
                encoding="utf-8", errors="ignore"
            ).lower()
        except OSError:
            pass
    return [
        fw
        for fw, patterns in _FRAMEWORK_PATTERNS.items()
        if any(p in source_content for p in patterns)
    ]


def _detect_has_tests(root: Path) -> bool:
    tests_dir = root / "tests"
    if tests_dir.exists():
        return bool(
            list(tests_dir.rglob("test_*.py")) + list(tests_dir.rglob("*_test.py"))
        )
    return bool(list(root.rglob("test_*.py"))[:5] + list(root.rglob("*_test.py"))[:5])


def _detect_has_ci(root: Path) -> bool:
    return any((root / ci).exists() for ci in _CI_FILES)


def _detect_has_adr(root: Path) -> bool:
    adr_dir = root / "docs" / "adr"
    return adr_dir.exists() and bool(list(adr_dir.glob("ADR-*.md")))


def _detect_architecture_style(root: Path) -> str:
    has_ports = any(root.rglob("ports")) or any(root.rglob("adapters"))
    has_domain = any(root.rglob("domain"))
    if has_ports and has_domain:
        return "hexagonal"
    has_models = any(root.rglob("models")) or (root / "models.py").exists()
    has_views = any(root.rglob("views")) or (root / "views.py").exists()
    if has_models and has_views:
        return "mvc"
    if len(list(root.glob("*.py"))) > 3:
        return "flat"
    return "unknown"


def _recommend_starter(
    language: str, frameworks: list[str], architecture_style: str
) -> str:
    if "mcp" in frameworks:
        return "mcp"
    if "fastapi" in frameworks or "flask" in frameworks or "django" in frameworks:
        return "api"
    if "typer" in frameworks or "click" in frameworks:
        return "cli"
    if language == "python" and architecture_style in ("hexagonal", "mvc"):
        return "api"
    return "base"


def _detect_has_rtk(root: Path) -> bool:
    import json  # noqa: PLC0415

    marker_path = root / ".cornerstone"
    if not marker_path.exists():
        return False
    try:
        data = json.loads(marker_path.read_text(encoding="utf-8"))
        return data.get("rtk", {}).get("enabled", False)
    except (json.JSONDecodeError, OSError):
        return False


def detect_project(root: Path) -> dict:
    """Analyze a project directory and return a structured findings dict."""
    language = _detect_language(root)
    frameworks = _detect_frameworks(root)
    has_tests = _detect_has_tests(root)
    has_ci = _detect_has_ci(root)
    has_adr = _detect_has_adr(root)
    has_rtk = _detect_has_rtk(root)
    has_cornerstone = (root / ".cornerstone").exists()
    architecture_style = _detect_architecture_style(root)
    recommended_starter = _recommend_starter(language, frameworks, architecture_style)

    return {
        "language": language,
        "frameworks": frameworks,
        "has_tests": has_tests,
        "has_ci": has_ci,
        "has_adr": has_adr,
        "has_rtk": has_rtk,
        "has_cornerstone": has_cornerstone,
        "architecture_style": architecture_style,
        "recommended_starter": recommended_starter,
    }
