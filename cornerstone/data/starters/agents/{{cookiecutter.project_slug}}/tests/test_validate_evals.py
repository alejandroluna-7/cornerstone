"""Tests for tools/validate_evals.py."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import validate_evals  # noqa: E402


def _make_skill(tmp_path: Path, rel: str, evals_content=None) -> Path:
    skill_dir = tmp_path / Path(rel)
    skill_dir.mkdir(parents=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text("## Role\nTest\n## Core Responsibilities\n- x\n## Activation Criteria\nAlways\n")
    if evals_content is not None:
        evals_dir = skill_dir / "evals"
        evals_dir.mkdir()
        (evals_dir / "evals.json").write_text(json.dumps(evals_content))
    return skill_md


def test_valid_eval_list_format(tmp_path):
    skill = _make_skill(tmp_path, "common/software/my-skill", [{"prompt": "x", "expected_keywords": ["y"]}])
    errors = validate_evals.validate_evals_for(skill)
    assert errors == []


def test_valid_eval_dict_format(tmp_path):
    skill = _make_skill(tmp_path, "common/software/my-skill", {"eval_cases": [{"prompt": "x"}]})
    errors = validate_evals.validate_evals_for(skill)
    assert errors == []


def test_missing_evals_file(tmp_path):
    skill = _make_skill(tmp_path, "common/software/my-skill", evals_content=None)
    errors = validate_evals.validate_evals_for(skill)
    assert any("missing" in e for e in errors)


def test_empty_eval_cases(tmp_path):
    skill = _make_skill(tmp_path, "common/software/my-skill", [])
    errors = validate_evals.validate_evals_for(skill)
    assert any("0 eval case" in e for e in errors)


def test_invalid_json(tmp_path):
    skill_dir = tmp_path / "common" / "software" / "bad-skill"
    skill_dir.mkdir(parents=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text("## Role\nTest\n## Core Responsibilities\n- x\n## Activation Criteria\nAlways\n")
    evals_dir = skill_dir / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text("{not valid json")
    errors = validate_evals.validate_evals_for(skill_md)
    assert any("invalid JSON" in e or "JSON" in e for e in errors)


def test_main_clean(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _make_skill(tmp_path, "common/software/my-skill", [{"prompt": "x"}])
    result = validate_evals.main()
    assert result == 0


def test_main_missing_evals(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _make_skill(tmp_path, "common/software/my-skill", evals_content=None)
    result = validate_evals.main()
    assert result == 1
