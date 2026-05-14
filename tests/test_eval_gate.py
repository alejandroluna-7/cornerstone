"""Tests for cornerstone.runtime.eval_gate (ADR-0030 §2)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch


from cornerstone.runtime.eval_gate import (
    ACCEPT,
    REJECT,
    SPECIATE,
    _check_speciation,
    _critical_evals_pass,
    _load_evals,
    _new_wins_all,
    _parse_critical_ids,
    _parse_pass_rate,
    _parse_soul_baseline,
    _score_and_dispatch,
    check_soul_invariants,
    detect_new_behaviors,
    run_eval_gate,
    score_skill,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SOUL_MD = """\
---
name: test-skill
version: "1.0.0"
---
## Invariants
- MUST always write an ADR before recommending code changes

## Eval baseline
min_pass_rate: 0.80
critical_evals: [1]
"""

OLD_SKILL = "# Old Skill\nDo the old thing."
NEW_SKILL = "# New Skill\nDo the new thing."

EVALS = [
    {
        "id": 1,
        "prompt": "Write an ADR",
        "expected_output": "A complete MADR ADR",
        "assertions": [{"text": "ADR created", "passed": None, "evidence": ""}],
    },
    {
        "id": 2,
        "prompt": "Review code",
        "expected_output": "A code review",
        "assertions": [{"text": "Review produced", "passed": None, "evidence": ""}],
    },
]


def _write_skill_dir(
    tmp_path: Path, soul: str = SOUL_MD, skill: str = OLD_SKILL
) -> Path:
    skill_dir = tmp_path / "test-skill"
    skill_dir.mkdir()
    (skill_dir / "soul.md").write_text(soul, encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(skill, encoding="utf-8")
    evals_dir = skill_dir / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps({"skill_name": "test-skill", "evals": EVALS}), encoding="utf-8"
    )
    return skill_dir


# ---------------------------------------------------------------------------
# _parse_pass_rate / _parse_critical_ids
# ---------------------------------------------------------------------------


def test_parse_pass_rate_valid():
    assert _parse_pass_rate("min_pass_rate: 0.75", 0.8) == 0.75


def test_parse_pass_rate_invalid_falls_back_to_default():
    assert _parse_pass_rate("min_pass_rate: not_a_number", 0.8) == 0.8


def test_parse_critical_ids_empty():
    assert _parse_critical_ids("critical_evals: []") == []


def test_parse_critical_ids_populated():
    assert _parse_critical_ids("critical_evals: [1, 3, 5]") == [1, 3, 5]


def test_parse_critical_ids_invalid_returns_empty():
    assert _parse_critical_ids("critical_evals: [a, b]") == []


# ---------------------------------------------------------------------------
# _parse_soul_baseline
# ---------------------------------------------------------------------------


def test_parse_soul_baseline_extracts_values():
    min_rate, critical = _parse_soul_baseline(SOUL_MD)
    assert min_rate == 0.80
    assert critical == [1]


def test_parse_soul_baseline_defaults_when_absent():
    min_rate, critical = _parse_soul_baseline("## Invariants\n- MUST do X")
    assert min_rate == 0.8
    assert critical == []


# ---------------------------------------------------------------------------
# _load_evals
# ---------------------------------------------------------------------------


def test_load_evals_returns_evals(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(json.dumps({"evals": EVALS}), encoding="utf-8")
    result = _load_evals(evals_path)
    assert len(result) == 2
    assert result[0]["id"] == 1


def test_load_evals_missing_file_returns_empty(tmp_path):
    assert _load_evals(tmp_path / "nonexistent.json") == []


def test_load_evals_malformed_json_returns_empty(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text("not json", encoding="utf-8")
    assert _load_evals(evals_path) == []


# ---------------------------------------------------------------------------
# _new_wins_all
# ---------------------------------------------------------------------------


def test_new_wins_all_true_when_new_beats_old():
    assert _new_wins_all([0.6, 0.7], [0.8, 0.9]) is True


def test_new_wins_all_true_when_tied():
    assert _new_wins_all([0.8, 0.8], [0.8, 0.8]) is True


def test_new_wins_all_false_when_old_wins_one():
    assert _new_wins_all([0.9, 0.5], [0.8, 0.9]) is False


def test_new_wins_all_true_when_no_evals():
    assert _new_wins_all([], []) is True


# ---------------------------------------------------------------------------
# _critical_evals_pass
# ---------------------------------------------------------------------------


def test_critical_evals_pass_when_all_above_threshold():
    scores = [0.9, 0.8]
    assert _critical_evals_pass(scores, EVALS, [1, 2]) is True


def test_critical_evals_fail_when_one_below_threshold():
    scores = [0.3, 0.9]
    assert _critical_evals_pass(scores, EVALS, [1]) is False


def test_critical_evals_pass_when_no_critical_ids():
    assert _critical_evals_pass([0.0], EVALS[:1], []) is True


def test_critical_evals_missing_id_treated_as_zero():
    assert _critical_evals_pass([0.9], EVALS[:1], [99]) is False


# ---------------------------------------------------------------------------
# check_soul_invariants (mocked LLM)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_soul_invariants_satisfied(mock_llm):
    mock_llm.return_value = {"satisfied": True, "violations": []}
    result = check_soul_invariants(SOUL_MD, NEW_SKILL)
    assert result["satisfied"] is True
    assert result["violations"] == []


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_soul_invariants_violated(mock_llm):
    mock_llm.return_value = {
        "satisfied": False,
        "violations": [
            {"invariant": "MUST always write ADR", "reason": "No ADR found"}
        ],
    }
    result = check_soul_invariants(SOUL_MD, NEW_SKILL)
    assert result["satisfied"] is False
    assert len(result["violations"]) == 1


# ---------------------------------------------------------------------------
# score_skill (mocked LLM)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_score_skill_returns_floats(mock_llm):
    mock_llm.return_value = {"score": 0.85, "rationale": "Looks good"}
    scores = score_skill(OLD_SKILL, EVALS)
    assert len(scores) == 2
    assert all(0.0 <= s <= 1.0 for s in scores)


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_score_skill_llm_error_returns_zero(mock_llm):
    mock_llm.side_effect = RuntimeError("LLM unavailable")
    scores = score_skill(OLD_SKILL, EVALS)
    assert scores == [0.0, 0.0]


# ---------------------------------------------------------------------------
# detect_new_behaviors (mocked LLM)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_detect_new_behaviors_returns_list(mock_llm):
    mock_llm.return_value = {"new_behaviors": ["Handles COBOL", "Supports RS-485"]}
    result = detect_new_behaviors(OLD_SKILL, NEW_SKILL, EVALS)
    assert result == ["Handles COBOL", "Supports RS-485"]


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_detect_new_behaviors_empty_when_none(mock_llm):
    mock_llm.return_value = {"new_behaviors": []}
    result = detect_new_behaviors(OLD_SKILL, NEW_SKILL, EVALS)
    assert result == []


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_detect_new_behaviors_llm_error_returns_empty(mock_llm):
    mock_llm.side_effect = RuntimeError("LLM unavailable")
    result = detect_new_behaviors(OLD_SKILL, NEW_SKILL, EVALS)
    assert result == []


# ---------------------------------------------------------------------------
# _score_and_dispatch outcomes
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_dispatch_accept_when_new_wins_all(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    # new scores > old scores on all evals, critical eval passes
    call_count = [0]

    def side_effect(system, prompt):
        call_count[0] += 1
        return {"score": 0.9 if call_count[0] > 2 else 0.6, "rationale": "ok"}

    mock_llm.side_effect = side_effect

    outcome = _score_and_dispatch(
        "test-skill",
        skill_dir,
        proposed,
        OLD_SKILL,
        NEW_SKILL,
        EVALS,
        min_pass_rate=0.80,
        critical_ids=[1],
        verbose=False,
    )
    assert outcome == ACCEPT


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_dispatch_reject_when_critical_eval_fails(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    # new scores all low (critical eval fails)
    mock_llm.return_value = {"score": 0.2, "rationale": "poor"}

    outcome = _score_and_dispatch(
        "test-skill",
        skill_dir,
        proposed,
        OLD_SKILL,
        NEW_SKILL,
        EVALS,
        min_pass_rate=0.80,
        critical_ids=[1],
        verbose=False,
    )
    assert outcome == REJECT


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_dispatch_reject_below_min_pass_rate(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    # old scores fine, new scores all 0.4 (below 0.80 min)
    call_count = [0]

    def side_effect(system, prompt):
        call_count[0] += 1
        return {"score": 0.9 if call_count[0] <= 2 else 0.4, "rationale": "ok"}

    mock_llm.side_effect = side_effect

    outcome = _score_and_dispatch(
        "test-skill",
        skill_dir,
        proposed,
        OLD_SKILL,
        NEW_SKILL,
        EVALS,
        min_pass_rate=0.80,
        critical_ids=[],
        verbose=False,
    )
    assert outcome == REJECT


# ---------------------------------------------------------------------------
# _check_speciation
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_speciation_triggered_when_new_behaviors_found(mock_llm, tmp_path):
    mock_llm.return_value = {"new_behaviors": ["Handles COBOL"]}
    outcome = _check_speciation(OLD_SKILL, NEW_SKILL, EVALS, verbose=False)
    assert outcome == SPECIATE


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_reject_when_no_new_behaviors(mock_llm, tmp_path):
    mock_llm.return_value = {"new_behaviors": []}
    outcome = _check_speciation(OLD_SKILL, NEW_SKILL, EVALS, verbose=False)
    assert outcome == REJECT


# ---------------------------------------------------------------------------
# run_eval_gate — integration (all LLM calls mocked)
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_run_eval_gate_accept(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    call_count = [0]

    def side_effect(system, prompt):
        call_count[0] += 1
        if call_count[0] == 1:
            return {"satisfied": True, "violations": []}
        return {"score": 0.9, "rationale": "ok"}

    mock_llm.side_effect = side_effect
    outcome = run_eval_gate("test-skill", skill_dir, proposed, verbose=False)
    assert outcome == ACCEPT


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_run_eval_gate_reject_on_soul_violation(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    mock_llm.return_value = {
        "satisfied": False,
        "violations": [{"invariant": "MUST write ADR", "reason": "no ADR"}],
    }
    outcome = run_eval_gate("test-skill", skill_dir, proposed, verbose=False)
    assert outcome == REJECT


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_run_eval_gate_accept_when_no_evals(mock_llm, tmp_path):
    """No evals → no A/B test → accept (new skill on a clean slate)."""
    skill_dir = tmp_path / "test-skill"
    skill_dir.mkdir()
    (skill_dir / "soul.md").write_text(SOUL_MD, encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(OLD_SKILL, encoding="utf-8")
    (skill_dir / "evals").mkdir()
    (skill_dir / "evals" / "evals.json").write_text(
        json.dumps({"skill_name": "test-skill", "evals": []}), encoding="utf-8"
    )

    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    mock_llm.return_value = {"satisfied": True, "violations": []}
    outcome = run_eval_gate("test-skill", skill_dir, proposed, verbose=False)
    assert outcome == ACCEPT
    # soul check was called, but no scoring calls
    mock_llm.assert_called_once()


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_run_eval_gate_no_soul_file(mock_llm, tmp_path):
    """Skill without soul.md skips soul check and goes straight to scoring."""
    skill_dir = tmp_path / "test-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(OLD_SKILL, encoding="utf-8")
    evals_dir = skill_dir / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps({"skill_name": "test-skill", "evals": EVALS}), encoding="utf-8"
    )

    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    # All scoring calls return 0.9 (new wins)
    mock_llm.return_value = {"score": 0.9, "rationale": "ok"}
    outcome = run_eval_gate("test-skill", skill_dir, proposed, verbose=False)
    assert outcome == ACCEPT
    # Soul check NOT called (no soul.md)
    assert mock_llm.call_count == len(EVALS) * 2


# ---------------------------------------------------------------------------
# _call_claude — various paths
# ---------------------------------------------------------------------------


def test_call_claude_success():
    from cornerstone.runtime.eval_gate import _call_claude

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = '{"result": "{\\"satisfied\\": true, \\"violations\\": []}"}'
    with patch("subprocess.run", return_value=mock_result):
        result = _call_claude("sys", "prompt", "claude-opus-4-6")
    assert result.get("satisfied") is True


def test_call_claude_result_not_string():
    from cornerstone.runtime.eval_gate import _call_claude

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = '{"result": {"satisfied": true, "violations": []}}'
    with patch("subprocess.run", return_value=mock_result):
        result = _call_claude("sys", "prompt", "claude-opus-4-6")
    assert result["satisfied"] is True


def test_call_claude_with_code_fence():
    from cornerstone.runtime.eval_gate import _call_claude
    import json as _json

    mock_result = MagicMock()
    mock_result.returncode = 0
    inner_json = '{"satisfied": true, "violations": []}'
    # The outer JSON wraps the code-fenced string
    fenced = f"```\n{inner_json}\n```"
    mock_result.stdout = _json.dumps({"result": fenced})
    with patch("subprocess.run", return_value=mock_result):
        result = _call_claude("sys", "prompt", "claude-opus-4-6")
    assert result["satisfied"] is True


def test_call_claude_nonzero_exit():
    from cornerstone.runtime.eval_gate import _call_claude
    import pytest

    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stderr = "error"
    with patch("subprocess.run", return_value=mock_result):
        with pytest.raises(RuntimeError, match="claude exited"):
            _call_claude("sys", "prompt", "model")


# ---------------------------------------------------------------------------
# _call_gemini — import error and missing API key
# ---------------------------------------------------------------------------


def test_call_gemini_import_error():
    from cornerstone.runtime.eval_gate import _call_gemini
    import pytest

    with patch.dict("sys.modules", {"google.generativeai": None}):
        with pytest.raises(RuntimeError, match="google-generativeai"):
            _call_gemini("sys", "prompt", "model")


def test_call_gemini_missing_api_key(monkeypatch):
    from cornerstone.runtime.eval_gate import _call_gemini
    import pytest

    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.generativeai = mock_genai
    with patch.dict(
        "sys.modules", {"google": mock_google, "google.generativeai": mock_genai}
    ):
        with pytest.raises(RuntimeError, match="GOOGLE_API_KEY"):
            _call_gemini("sys", "prompt", "model")


# ---------------------------------------------------------------------------
# _call_llm — provider dispatch
# ---------------------------------------------------------------------------


def test_call_llm_defaults_to_gemini(monkeypatch):
    from cornerstone.runtime.eval_gate import _call_llm

    monkeypatch.delenv("CORNERSTONE_AGENT_PROVIDER", raising=False)
    with patch(
        "cornerstone.runtime.eval_gate._call_gemini", return_value={"ok": True}
    ) as mock_gemini:
        result = _call_llm("sys", "prompt")
    mock_gemini.assert_called_once()
    assert result["ok"] is True


def test_call_llm_gemini_provider(monkeypatch):
    from cornerstone.runtime.eval_gate import _call_llm

    monkeypatch.setenv("CORNERSTONE_AGENT_PROVIDER", "gemini")
    with patch(
        "cornerstone.runtime.eval_gate._call_gemini", return_value={"ok": True}
    ) as mock_gem:
        _call_llm("sys", "prompt")
    mock_gem.assert_called_once()


# ---------------------------------------------------------------------------
# _score_one_eval — verbose path and exception path
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_score_one_eval_verbose(mock_llm, capsys):
    from cornerstone.runtime.eval_gate import _score_one_eval

    mock_llm.return_value = {"score": 0.9, "rationale": "good"}
    eval_entry = {"id": 1, "prompt": "do x", "expected_output": "y", "assertions": []}
    score = _score_one_eval("## skill", eval_entry, verbose=True)
    assert score == 0.9
    assert "0.90" in capsys.readouterr().out


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_score_one_eval_exception_verbose(mock_llm, capsys):
    from cornerstone.runtime.eval_gate import _score_one_eval

    mock_llm.side_effect = RuntimeError("fail")
    eval_entry = {"id": 1, "prompt": "do x", "expected_output": "y", "assertions": []}
    score = _score_one_eval("## skill", eval_entry, verbose=True)
    assert score == 0.0
    assert "FAILED" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# detect_new_behaviors — exception path
# ---------------------------------------------------------------------------


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_detect_new_behaviors_exception(mock_llm):
    from cornerstone.runtime.eval_gate import detect_new_behaviors

    mock_llm.side_effect = RuntimeError("fail")
    result = detect_new_behaviors("old", "new", [])
    assert result == []


# ---------------------------------------------------------------------------
# run_eval_gate — all paths via mocked LLM
# ---------------------------------------------------------------------------


def test_run_eval_gate_accept_no_evals(tmp_path):
    from cornerstone.runtime.eval_gate import ACCEPT, run_eval_gate

    (tmp_path / "SKILL.md").write_text("# Old skill")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New skill")
    with patch(
        "cornerstone.runtime.eval_gate.check_soul_invariants",
        return_value={"satisfied": True, "violations": []},
    ):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == ACCEPT


def test_run_eval_gate_reject_soul_violation(tmp_path):
    from cornerstone.runtime.eval_gate import REJECT, run_eval_gate

    (tmp_path / "SKILL.md").write_text("# Old")
    (tmp_path / "soul.md").write_text("# soul")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# Bad skill")
    with patch(
        "cornerstone.runtime.eval_gate.check_soul_invariants",
        return_value={
            "satisfied": False,
            "violations": [{"invariant": "rule1", "reason": "bad"}],
        },
    ):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == REJECT


def test_run_eval_gate_accept_new_wins_all(tmp_path):
    from cornerstone.runtime.eval_gate import ACCEPT, run_eval_gate

    evals_dir = tmp_path / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps(
            {
                "evals": [
                    {
                        "id": 1,
                        "prompt": "do x",
                        "expected_output": "y",
                        "assertions": [],
                    }
                ]
            }
        )
    )
    (tmp_path / "SKILL.md").write_text("# Old")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New")
    with patch("cornerstone.runtime.eval_gate.score_skill", side_effect=[[0.5], [0.9]]):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=False)
    assert result == ACCEPT


def test_run_eval_gate_reject_low_score(tmp_path):
    from cornerstone.runtime.eval_gate import REJECT, run_eval_gate

    evals_dir = tmp_path / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps(
            {
                "evals": [
                    {"id": 1, "prompt": "x", "expected_output": "y", "assertions": []}
                ]
            }
        )
    )
    (tmp_path / "SKILL.md").write_text("# Old")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New")
    with patch("cornerstone.runtime.eval_gate.score_skill", side_effect=[[0.9], [0.3]]):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == REJECT


def test_run_eval_gate_speciate(tmp_path):
    from cornerstone.runtime.eval_gate import SPECIATE, run_eval_gate

    evals_dir = tmp_path / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps(
            {
                "evals": [
                    {"id": 1, "prompt": "x", "expected_output": "y", "assertions": []}
                ]
            }
        )
    )
    (tmp_path / "SKILL.md").write_text("# Old")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New")
    with (
        patch("cornerstone.runtime.eval_gate.score_skill", side_effect=[[0.9], [0.9]]),
        patch("cornerstone.runtime.eval_gate._new_wins_all", return_value=False),
        patch(
            "cornerstone.runtime.eval_gate.detect_new_behaviors",
            return_value=["new behavior"],
        ),
    ):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == SPECIATE


def test_run_eval_gate_reject_no_new_behaviors(tmp_path):
    from cornerstone.runtime.eval_gate import REJECT, run_eval_gate

    evals_dir = tmp_path / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps(
            {
                "evals": [
                    {"id": 1, "prompt": "x", "expected_output": "y", "assertions": []}
                ]
            }
        )
    )
    (tmp_path / "SKILL.md").write_text("# Old")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New")
    with (
        patch("cornerstone.runtime.eval_gate.score_skill", side_effect=[[0.9], [0.9]]),
        patch("cornerstone.runtime.eval_gate._new_wins_all", return_value=False),
        patch("cornerstone.runtime.eval_gate.detect_new_behaviors", return_value=[]),
    ):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == REJECT


def test_run_eval_gate_reject_critical_fails(tmp_path):
    from cornerstone.runtime.eval_gate import REJECT, run_eval_gate

    evals_dir = tmp_path / "evals"
    evals_dir.mkdir()
    (evals_dir / "evals.json").write_text(
        json.dumps(
            {
                "evals": [
                    {"id": 1, "prompt": "x", "expected_output": "y", "assertions": []}
                ]
            }
        )
    )
    (tmp_path / "soul.md").write_text("critical_evals: [1]\nmin_pass_rate: 0.8")
    (tmp_path / "SKILL.md").write_text("# Old")
    new_skill = tmp_path / "new_SKILL.md"
    new_skill.write_text("# New")
    # New skill gets 0.0 on critical eval 1
    with (
        patch(
            "cornerstone.runtime.eval_gate.check_soul_invariants",
            return_value={"satisfied": True, "violations": []},
        ),
        patch("cornerstone.runtime.eval_gate.score_skill", side_effect=[[0.9], [0.0]]),
    ):
        result = run_eval_gate("test-skill", tmp_path, new_skill, verbose=True)
    assert result == REJECT
