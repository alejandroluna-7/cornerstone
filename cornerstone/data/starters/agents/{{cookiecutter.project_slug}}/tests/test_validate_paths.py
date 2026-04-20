"""Tests for tools/validate_paths.py."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import validate_paths  # noqa: E402


def _make_skill(root: Path, *parts: str) -> Path:
    skill_dir = root.joinpath(*parts)
    skill_dir.mkdir(parents=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text("# Skill")
    return skill_md


# ── common/ tests ─────────────────────────────────────────────────────────────

def test_common_valid_depth(tmp_path):
    """common/<domain>/<skill>/SKILL.md — depth 2 is valid."""
    _make_skill(tmp_path / "common", "software", "my-skill")
    errors = validate_paths.check_common(tmp_path / "common")
    assert errors == []


def test_common_flat_path_is_violation(tmp_path):
    """common/<skill>/SKILL.md — depth 1 is a violation."""
    _make_skill(tmp_path / "common", "my-skill")
    errors = validate_paths.check_common(tmp_path / "common")
    assert len(errors) == 1
    assert "flat path" in errors[0]


def test_common_over_nested_is_violation(tmp_path):
    """common/<domain>/<sub>/<skill>/SKILL.md — depth 3 is a violation."""
    _make_skill(tmp_path / "common", "software", "sub", "my-skill")
    errors = validate_paths.check_common(tmp_path / "common")
    assert len(errors) == 1
    assert "over-nested" in errors[0]


def test_common_multiple_valid_skills(tmp_path):
    _make_skill(tmp_path / "common", "software", "skill-a")
    _make_skill(tmp_path / "common", "infrastructure", "skill-b")
    _make_skill(tmp_path / "common", "security", "skill-c")
    errors = validate_paths.check_common(tmp_path / "common")
    assert errors == []


# ── capabilities/ tests ───────────────────────────────────────────────────────

def test_capabilities_valid_path(tmp_path):
    """capabilities/<cap>/<domain>/<skill>/SKILL.md — depth 2 from cap root is valid."""
    _make_skill(tmp_path / "capabilities" / "server", "infrastructure", "db-expert")
    errors = validate_paths.check_capabilities(tmp_path / "capabilities")
    assert errors == []


def test_capabilities_flat_path_is_violation(tmp_path):
    """capabilities/<cap>/<skill>/SKILL.md — depth 1 from cap is a violation."""
    _make_skill(tmp_path / "capabilities" / "server", "db-expert")
    errors = validate_paths.check_capabilities(tmp_path / "capabilities")
    assert len(errors) == 1
    assert "flat path" in errors[0]


def test_capabilities_multiple_caps(tmp_path):
    _make_skill(tmp_path / "capabilities" / "server", "infrastructure", "db-expert")
    _make_skill(tmp_path / "capabilities" / "cli", "core", "version-manager")
    errors = validate_paths.check_capabilities(tmp_path / "capabilities")
    assert errors == []


# ── main() integration ────────────────────────────────────────────────────────

def test_main_clean(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _make_skill(tmp_path / "common", "software", "my-skill")
    _make_skill(tmp_path / "capabilities" / "server", "infrastructure", "db-expert")
    result = validate_paths.main()
    assert result == 0


def test_main_with_violations(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _make_skill(tmp_path / "common", "flat-skill")  # violation
    result = validate_paths.main()
    assert result == 1


def test_main_no_dirs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = validate_paths.main()
    assert result == 0
