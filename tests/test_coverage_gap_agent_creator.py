import json
from unittest.mock import patch
from pathlib import Path
from cornerstone.factory.agent_creator import (
    _read_safe,
    _call_llm,
    run_agent_creator,
    _merge_evals,
    _write_skill,
)


def test_read_safe_not_exists():
    assert _read_safe(None) == ""
    assert _read_safe(Path("/nonexistent")) == ""


@patch("cornerstone.factory.agent_creator.get_llm_config")
@patch("cornerstone.factory.agent_creator._call_claude")
def test_call_llm_claude(mock_claude, mock_config):
    mock_config.return_value = ("claude", "claude-3-sonnet", False)
    mock_claude.return_value = {"outcome": "accept"}

    resp = _call_llm("system prompt", "context")
    assert resp == {"outcome": "accept"}
    mock_claude.assert_called_once_with("system prompt", "context", "claude-3-sonnet")


@patch("cornerstone.factory.agent_creator.get_llm_config")
@patch("cornerstone.factory.agent_creator._call_gemini")
@patch("cornerstone.factory.agent_creator._call_claude")
def test_call_llm_fallback(mock_claude, mock_gemini, mock_config, capsys):
    mock_config.return_value = ("gemini", "gemini-pro", True)
    mock_gemini.side_effect = Exception("gemini fail")
    mock_claude.return_value = {"outcome": "fallback-success"}

    resp = _call_llm("system", "ctx")
    assert resp == {"outcome": "fallback-success"}
    assert "gemini failed" in capsys.readouterr().out
    mock_claude.assert_called_once_with("system", "ctx", "")


def test_run_agent_creator_basic(tmp_path):
    skills_root = tmp_path / "skills"
    skills_root.mkdir()
    skill_dir = skills_root / "test_skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text("old")

    with patch("cornerstone.factory.agent_creator._call_llm") as mock_call:
        mock_call.return_value = {
            "outcome": "accept",
            "new_evals_json": {"evals": [{"input": "i", "output": "o"}]},
        }
        prop = tmp_path / "proposed.md"
        prop.write_text("proposed content")
        run_agent_creator(
            "test_skill", skills_root, proposed_skill_path=prop, mode="create"
        )
        assert (skill_dir / "SKILL.md").read_text() == "proposed content"


def test_run_agent_creator_speciate(tmp_path):
    skills_root = tmp_path / "skills"
    skills_root.mkdir()
    skill_dir = skills_root / "test_skill"
    skill_dir.mkdir()

    with patch("cornerstone.factory.agent_creator._call_llm") as mock_call:
        mock_call.return_value = {
            "outcome": "speciate",
            "specialized_old_skill_md": "old specialized",
            "specialized_new_skill_md": "new specialized",
            "new_evals_json": {"evals": [{"id": 1}]},
        }
        run_agent_creator(
            "test_skill", skills_root, proposed_skill_path=None, mode="create"
        )
        assert (skill_dir / "SKILL.md").read_text() == "old specialized"
        assert (
            skills_root / "test_skill-extended" / "SKILL.md"
        ).read_text() == "new specialized"


def test_run_agent_creator_reject(tmp_path, capsys):
    skills_root = tmp_path / "skills"
    skills_root.mkdir()
    with patch("cornerstone.factory.agent_creator._call_llm") as mock_call:
        # Test with rationale
        mock_call.return_value = {"outcome": "reject", "recommendation": "too bad"}
        run_agent_creator("test_skill", skills_root)
        out = capsys.readouterr().out
        assert "REJECTED — too bad" in out

        # Test with violations
        mock_call.return_value = {
            "outcome": "reject",
            "soul_violations": [{"invariant": "inv1", "reason": "r1"}],
        }
        run_agent_creator("test_skill", skills_root)
        out = capsys.readouterr().out
        assert "REJECTED — soul violations" in out
        assert "inv1: r1" in out


def test_merge_evals_corrupted(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text("corrupted", encoding="utf-8")
    _merge_evals(evals_path, {"evals": [{"id": 1, "input": "i", "output": "o"}]})
    data = json.loads(evals_path.read_text(encoding="utf-8"))
    assert len(data["evals"]) == 1


def test_run_agent_creator_created_with_soul(tmp_path):
    skills_root = tmp_path / "skills"
    skills_root.mkdir()
    skill_dir = skills_root / "test_skill"

    with patch("cornerstone.factory.agent_creator._call_llm") as mock_call:
        mock_call.return_value = {
            "outcome": "created",
            "skill_md": "new skill",
            "soul_md": "new soul",
            "evals_json": {"evals": [{"id": 1}]},
        }
        run_agent_creator("test_skill", skills_root, mode="create")
        assert (skill_dir / "SKILL.md").read_text() == "new skill"
        assert (skill_dir / "soul.md").read_text() == "new soul"


def test_write_skill_return_path(tmp_path):
    skill_dir = tmp_path / "subdir"
    skill_dir.mkdir()
    path = _write_skill(skill_dir, "test", "content")
    assert path == tmp_path / "test" / "SKILL.md"
    assert path.read_text() == "content"
