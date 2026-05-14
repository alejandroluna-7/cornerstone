import pytest
from unittest.mock import patch
import os

from cornerstone.factory.agent_creator import run_agent_creator


@patch("cornerstone.factory.agent_creator._call_llm")
def test_run_agent_creator_create(mock_call_llm, tmp_path):
    mock_call_llm.return_value = {
        "outcome": "created",
        "skill_md": "# Test Skill",
        "soul_md": "# Soul",
        "evals_json": {"evals": [{"id": 1, "test": "test"}]},
    }

    result = run_agent_creator("test_skill", tmp_path, mode="create", verbose=False)

    assert result["outcome"] == "created"
    assert (tmp_path / "test_skill" / "SKILL.md").exists()
    assert (tmp_path / "test_skill" / "soul.md").exists()
    assert (tmp_path / "test_skill" / "evals" / "evals.json").exists()


@patch("cornerstone.factory.agent_creator._call_llm")
def test_run_agent_creator_evolve_accept(mock_call_llm, tmp_path):
    skill_dir = tmp_path / "test_skill"
    skill_dir.mkdir()
    (skill_dir / "soul.md").write_text("# Soul")
    (skill_dir / "SKILL.md").write_text("# Old")
    proposed = tmp_path / "proposed.md"
    proposed.write_text("# New")

    mock_call_llm.return_value = {
        "outcome": "accept",
        "new_evals_json": {"evals": [{"id": 1, "test": "test2"}]},
    }

    result = run_agent_creator(
        "test_skill",
        tmp_path,
        proposed_skill_path=proposed,
        mode="evolve",
        verbose=False,
    )

    assert result["outcome"] == "accept"
    assert (skill_dir / "SKILL.md").read_text() == "# New"


@patch("cornerstone.factory.agent_creator._call_llm")
def test_run_agent_creator_evolve_speciate(mock_call_llm, tmp_path):
    mock_call_llm.return_value = {
        "outcome": "speciate",
        "specialized_old_skill_md": "# Old specialized",
        "specialized_new_skill_md": "# New specialized",
        "new_evals_json": {"evals": []},
    }

    result = run_agent_creator("test_skill", tmp_path, mode="evolve", verbose=False)
    assert result["outcome"] == "speciate"
    assert (tmp_path / "test_skill" / "SKILL.md").exists()
    assert (tmp_path / "test_skill-extended" / "SKILL.md").exists()


@patch("cornerstone.factory.agent_creator._call_llm")
def test_run_agent_creator_reject(mock_call_llm, tmp_path):
    mock_call_llm.return_value = {
        "outcome": "reject",
        "soul_violations": [{"invariant": "test", "reason": "test"}],
    }
    result = run_agent_creator("test_skill", tmp_path, mode="evolve", verbose=True)
    assert result["outcome"] == "reject"


@patch("cornerstone.factory.agent_creator.subprocess.run")
def test_call_claude(mock_run):
    from cornerstone.factory.agent_creator import _call_claude

    mock_run.return_value.returncode = 0
    mock_run.return_value.stdout = '{"type":"result","result":{"outcome": "test"}}'

    res = _call_claude("system", "context", "model")
    assert res == {"outcome": "test"}

    mock_run.return_value.stdout = (
        '{"type":"result","result":"```json\\n{\\"outcome\\": \\"test2\\"}\\n```"}'
    )
    res = _call_claude("system", "context", "model")
    assert res == {"outcome": "test2"}

    mock_run.return_value.stdout = '{"type":"result","result":{"outcome": "test3"}}'
    res = _call_claude("system", "context", "model")
    assert res == {"outcome": "test3"}


@patch("cornerstone.factory.agent_creator.subprocess.run")
def test_call_claude_error(mock_run):
    from cornerstone.factory.agent_creator import _call_claude

    mock_run.return_value.returncode = 1
    mock_run.return_value.stderr = "error"
    with pytest.raises(RuntimeError):
        _call_claude("system", "context", "model")


def test_call_gemini_no_api_key():
    from cornerstone.factory.agent_creator import _call_gemini

    if "GOOGLE_API_KEY" in os.environ:
        del os.environ["GOOGLE_API_KEY"]
    with pytest.raises(
        RuntimeError, match="(GOOGLE_API_KEY|google-generativeai not installed)"
    ):
        _call_gemini("sys", "ctx", "model")


@patch("cornerstone.factory.agent_creator._call_gemini")
def test_call_llm_dispatch(mock_gemini):
    from cornerstone.factory.agent_creator import _call_llm

    if "CORNERSTONE_AGENT_PROVIDER" in os.environ:
        del os.environ["CORNERSTONE_AGENT_PROVIDER"]

    mock_gemini.return_value = {"ok": True}
    _call_llm("sys", "ctx")
    mock_gemini.assert_called_once()
