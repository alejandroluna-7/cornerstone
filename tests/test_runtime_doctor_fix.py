"""Tests for cornerstone.runtime.doctor dependency fixing."""

from __future__ import annotations

from cornerstone.runtime.doctor import _fix_missing_deps


def test_fix_missing_deps_injects_into_existing_dev_deps(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    content = """[project.optional-dependencies]
dev = [
    "pytest>=8.0",
]
"""
    pyproject.write_text(content, encoding="utf-8")

    _fix_missing_deps(tmp_path, ["pytest-cov"])

    new_content = pyproject.read_text(encoding="utf-8")
    assert "pytest-cov" in new_content
    assert "[project.optional-dependencies]" in new_content
    assert "dev = [" in new_content
