"""Tests for cornerstone.runtime.eval_gate (ADR-0030 §2)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch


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


@patch("cornerstone.runtime.eval_gate._trigger_speciation")
@patch("cornerstone.runtime.eval_gate._call_llm")
def test_speciation_triggered_when_new_behaviors_found(
    mock_llm, mock_speciate, tmp_path
):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    mock_llm.return_value = {"new_behaviors": ["Handles COBOL"]}

    outcome = _check_speciation(
        "test-skill",
        skill_dir,
        proposed,
        OLD_SKILL,
        NEW_SKILL,
        EVALS,
        verbose=False,
    )
    assert outcome == SPECIATE
    mock_speciate.assert_called_once()


@patch("cornerstone.runtime.eval_gate._call_llm")
def test_reject_when_no_new_behaviors(mock_llm, tmp_path):
    skill_dir = _write_skill_dir(tmp_path)
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")

    mock_llm.return_value = {"new_behaviors": []}

    outcome = _check_speciation(
        "test-skill",
        skill_dir,
        proposed,
        OLD_SKILL,
        NEW_SKILL,
        EVALS,
        verbose=False,
    )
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
