#!/usr/bin/env python3
"""
Structural Linter for Hexagonal Architecture.
Enforces layer invariants described in ADR-0013.

Scans:
  - The Cornerstone framework itself (cornerstone/ package)
  - All cookiecutter starter templates under cornerstone/data/starters/
  - Any generated project rooted at the target directory

For each discovered hexagonal package (domain + ports + adapters present),
the linter:
  1. Checks domain/ files don't import from adapters or infrastructure libs.
  2. Checks ports/ files don't import from adapters.
  3. Verifies that import-linter contracts exist in the project's
     pyproject.toml (or a standalone .importlinter file) so that ongoing
     enforcement is guaranteed for generated projects and future starters.
"""

import ast
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Template variable handling
# ---------------------------------------------------------------------------

# Cookiecutter variables like {{cookiecutter.package_name}} are not valid Python.
# Replace them with a safe placeholder before AST-parsing template files.
_CC_VAR_RE = re.compile(r"\{\{[\s]*cookiecutter\.[^}]+\}\}")
_CC_PLACEHOLDER = "__cc__"


def _normalise_for_ast(source: str) -> str:
    """Replace Jinja2 cookiecutter variables so the source is parseable."""
    return _CC_VAR_RE.sub(_CC_PLACEHOLDER, source)


# ---------------------------------------------------------------------------
# Layer invariant checks (AST-based)
# ---------------------------------------------------------------------------

_INFRA_LIBS = {"fastmcp", "fastapi", "sqlalchemy", "kedro"}


def check_domain_layer(src_dir: Path) -> list[str]:  # noqa: CCR001
    errors = []
    domain_dir = src_dir / "domain"
    if not domain_dir.exists():
        return errors

    for py_file in domain_dir.rglob("*.py"):
        try:
            tree = ast.parse(_normalise_for_ast(py_file.read_text(encoding="utf-8")))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for name in node.names:
                        if name.name.startswith("adapters") or name.name in _INFRA_LIBS:
                            errors.append(
                                f"{py_file}: domain MUST NOT import from {name.name}"
                            )
                elif isinstance(node, ast.ImportFrom):
                    if node.module and (
                        node.module.startswith("adapters") or node.module in _INFRA_LIBS
                    ):
                        errors.append(
                            f"{py_file}: domain MUST NOT import from {node.module}"
                        )
        except Exception as e:  # noqa: BLE001
            errors.append(f"Error parsing {py_file}: {e}")

    return errors


def check_ports_layer(src_dir: Path) -> list[str]:  # noqa: CCR001
    errors = []
    ports_dir = src_dir / "ports"
    if not ports_dir.exists():
        return errors

    for py_file in ports_dir.rglob("*.py"):
        try:
            tree = ast.parse(_normalise_for_ast(py_file.read_text(encoding="utf-8")))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for name in node.names:
                        if name.name.startswith("adapters"):
                            errors.append(
                                f"{py_file}: ports MUST NOT import from {name.name}"
                            )
                elif isinstance(node, ast.ImportFrom):
                    if node.module and node.module.startswith("adapters"):
                        errors.append(
                            f"{py_file}: ports MUST NOT import from {node.module}"
                        )
        except Exception as e:  # noqa: BLE001
            errors.append(f"Error parsing {py_file}: {e}")

    return errors


def check_adapters_layer(src_dir: Path) -> list[str]:
    # Adapter violations require runtime analysis or PR review;
    # static AST checks here would produce false positives.
    return []


# ---------------------------------------------------------------------------
# Governance check — import-linter contract presence
# ---------------------------------------------------------------------------


def _has_importlinter_config(project_root: Path) -> bool:
    """Return True if project_root contains import-linter configuration."""
    standalone = project_root / ".importlinter"
    if standalone.exists():
        return True
    pyproject = project_root / "pyproject.toml"
    if pyproject.exists() and "importlinter" in pyproject.read_text(encoding="utf-8"):
        return True
    # Also accept pyproject.toml.template (cookiecutter starters)
    template = project_root / "pyproject.toml.template"
    if template.exists() and "importlinter" in template.read_text(encoding="utf-8"):
        return True
    return False


def _find_project_root(src_dir: Path, search_root: Path) -> Path | None:
    """Walk up from src_dir to find the nearest directory with a pyproject or .importlinter."""
    current = src_dir
    while True:
        if _has_importlinter_config(current):
            return current
        if current == search_root or current == current.parent:
            break
        current = current.parent
    return None


def _is_full_hexagonal_package(src_dir: Path) -> bool:
    """Return True if src_dir has all three hexagonal layers."""
    return all((src_dir / layer).is_dir() for layer in ("domain", "ports", "adapters"))


def check_importlinter_governance(src_dir: Path, search_root: Path) -> list[str]:
    """Verify import-linter contracts exist for this hexagonal package.

    Called for every src_dir that has domain + ports + adapters.  Walks up
    the directory tree to find the nearest project root (pyproject.toml or
    .importlinter), then checks that it declares import-linter contracts.
    """
    if not _is_full_hexagonal_package(src_dir):
        return []

    project_root = _find_project_root(src_dir, search_root)
    if project_root is None:
        return [
            f"{src_dir}: hexagonal structure (domain+ports+adapters) found but "
            "no project root with import-linter config located — add "
            "[tool.importlinter] contracts to pyproject.toml so generated "
            "projects enforce layer invariants via `lint-imports`"
        ]

    if not _has_importlinter_config(project_root):
        return [
            f"{src_dir}: hexagonal structure found; project root is {project_root} "
            "but it has no import-linter contracts — add [tool.importlinter] "
            "to pyproject.toml (or .importlinter) and run `lint-imports` in CI"
        ]

    return []


# ---------------------------------------------------------------------------
# Discovery — find all hexagonal src_dirs
# ---------------------------------------------------------------------------


def _discover_src_dirs(root_dir: Path) -> list[Path]:
    """Return every directory that could be the root of a hexagonal package.

    Scans for 'domain' subdirectories anywhere under root_dir (including
    inside cookiecutter template directories).  Returns the parent of each
    found 'domain' directory.
    """
    src_dirs: list[Path] = []

    for path in root_dir.rglob("domain"):
        if path.is_dir():
            src_dirs.append(path.parent)

    # Fallback: if root_dir contains cornerstone/ directly, include it too
    # (handles the Cornerstone monorepo's own hexagonal skeleton)
    cornerstone_pkg = root_dir / "cornerstone"
    if not src_dirs and cornerstone_pkg.is_dir():
        src_dirs.append(cornerstone_pkg)

    return src_dirs


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def check_hexagonal_structure(root_dir: Path) -> list[str]:
    """Run all hexagonal architecture checks under root_dir."""
    errors: list[str] = []

    for src_dir in _discover_src_dirs(root_dir):
        errors.extend(check_domain_layer(src_dir))
        errors.extend(check_ports_layer(src_dir))
        errors.extend(check_adapters_layer(src_dir))
        errors.extend(check_importlinter_governance(src_dir, root_dir))

    return errors


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    errors = check_hexagonal_structure(target)

    if errors:
        print("Hexagonal Architecture Violations Found:")
        for error in errors:
            print(f" - {error}")
        sys.exit(1)
    else:
        print("Hexagonal structure check passed.")
        sys.exit(0)
