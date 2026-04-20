"""Tests for tools/validate_skill.py."""

import sys
from pathlib import Path

import pytest

# Make tools/ importable
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import validate_skill  # noqa: E402


def _write_skill(tmp_path: Path, content: str) -> Path:
    skill_dir = tmp_path / "common" / "software" / "test-skill"
    skill_dir.mkdir(parents=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(content)
    return skill_file


VALID_SKILL = """
## Role
Test skill for validation purposes.

## Core Responsibilities
- Does something useful

## Activation Criteria
Invoke when testing.
"""


def test_valid_skill_passes(tmp_path):
    path = _write_skill(tmp_path, VALID_SKILL)
    assert validate_skill.validate(path) == []


def test_missing_role_section(tmp_path):
    content = VALID_SKILL.replace("## Role\n", "")
    path = _write_skill(tmp_path, content)
    errors = validate_skill.validate(path)
    assert any("## Role" in e for e in errors)


def test_missing_responsibilities_section(tmp_path):
    content = VALID_SKILL.replace("## Core Responsibilities\n", "")
    path = _write_skill(tmp_path, content)
    errors = validate_skill.validate(path)
    assert any("## Core Responsibilities" in e for e in errors)


def test_missing_activation_criteria(tmp_path):
    content = VALID_SKILL.replace("## Activation Criteria\n", "")
    path = _write_skill(tmp_path, content)
    errors = validate_skill.validate(path)
    assert any("## Activation Criteria" in e for e in errors)


def test_empty_file(tmp_path):
    path = _write_skill(tmp_path, "")
    errors = validate_skill.validate(path)
    assert any("empty" in e for e in errors)


def test_multiple_missing_sections(tmp_path):
    path = _write_skill(tmp_path, "# Just a title\n")
    errors = validate_skill.validate(path)
    assert len(errors) >= 3


def test_main_no_args_no_skills(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate_skill.py"])
    result = validate_skill.main([])
    assert result == 0


def test_main_with_valid_skill(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = _write_skill(tmp_path, VALID_SKILL)
    result = validate_skill.main([str(path)])
    assert result == 0


def test_main_with_invalid_skill(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = _write_skill(tmp_path, "# Missing sections")
    result = validate_skill.main([str(path)])
    assert result == 1
