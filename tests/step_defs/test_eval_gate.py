"""BDD step definitions for tests/features/eval_gate.feature."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pytest_bdd import given, scenarios, then, when

from cornerstone.runtime.eval_gate import (
    ACCEPT,
    REJECT,
    SPECIATE,
    run_eval_gate,
)

scenarios("../features/eval_gate.feature")

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SOUL_MD = """\
---
name: bdd-writer
version: "1.0.0"
---
## Invariants
- MUST always produce a .feature file

## Eval baseline
min_pass_rate: 0.80
critical_evals: [1]
"""

OLD_SKILL = "# bdd-writer\nWrite BDD feature files."
NEW_SKILL = "# bdd-writer v2\nWrite BDD feature files with better coverage."

EVALS = [
    {
        "id": 1,
        "prompt": "Write a feature for login",
        "expected_output": "A login.feature file",
        "assertions": [
            {"text": "Feature file produced", "passed": None, "evidence": ""}
        ],
    },
    {
        "id": 2,
        "prompt": "Write a feature for logout",
        "expected_output": "A logout.feature file",
        "assertions": [
            {"text": "Feature file produced", "passed": None, "evidence": ""}
        ],
    },
]


@pytest.fixture
def ctx(tmp_path):
    """Mutable context shared across steps in a scenario."""
    skill_dir = tmp_path / "bdd-writer"
    skill_dir.mkdir()
    proposed = tmp_path / "proposed.md"
    proposed.write_text(NEW_SKILL, encoding="utf-8")
    return {
        "skill_dir": skill_dir,
        "proposed_path": proposed,
        "outcome": None,
        "llm_calls": 0,
        "soul_calls": 0,
        "speciate_called": False,
        "patches": [],
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_soul(skill_dir: Path, content: str = SOUL_MD) -> None:
    (skill_dir / "soul.md").write_text(content, encoding="utf-8")


def _write_skill(skill_dir: Path, content: str = OLD_SKILL) -> None:
    (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")


def _write_evals(skill_dir: Path, evals: list[dict] = EVALS) -> None:
    evals_dir = skill_dir / "evals"
    evals_dir.mkdir(exist_ok=True)
    (evals_dir / "evals.json").write_text(
        json.dumps({"skill_name": "bdd-writer", "evals": evals}), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# Background
# ---------------------------------------------------------------------------


@given('an existing skill "bdd-writer" with a soul.md and two evals')
def existing_skill_with_evals(ctx):
    _write_soul(ctx["skill_dir"])
    _write_skill(ctx["skill_dir"])
    _write_evals(ctx["skill_dir"])


# ---------------------------------------------------------------------------
# Given steps — scoring scenarios
# ---------------------------------------------------------------------------


@given("the new skill scores higher than the old skill on all evals")
def new_skill_wins_all(ctx):
    """LLM returns lower score for old, higher for new."""
    call_num = [0]

    def side_effect(system, prompt):
        call_num[0] += 1
        if call_num[0] == 1:
            return {"satisfied": True, "violations": []}
        # old scored first (calls 2,3), new scored after (calls 4,5)
        return {"score": 0.9 if call_num[0] > 3 else 0.6, "rationale": "ok"}

    ctx["llm_side_effect"] = side_effect


@given("the new skill violates a soul invariant")
def soul_violation(ctx):
    ctx["llm_side_effect"] = lambda system, prompt: {
        "satisfied": False,
        "violations": [
            {"invariant": "MUST produce .feature file", "reason": "No .feature found"}
        ],
    }


@given("the old skill scores higher on at least one eval")
def old_wins_one(ctx):
    """Old wins eval 1; new wins eval 2. New avg 0.85 ≥ min_pass_rate 0.80."""
    call_num = [0]

    def side_effect(system, prompt):
        call_num[0] += 1
        if call_num[0] == 1:
            return {"satisfied": True, "violations": []}
        # old: 0.9, 0.6 → avg 0.75  |  new: 0.8, 0.9 → avg 0.85
        # new does NOT win eval 1 (0.8 < 0.9) → triggers speciation path
        scores = [0.9, 0.6, 0.8, 0.9]
        idx = max(0, min(call_num[0] - 2, len(scores) - 1))
        return {"score": scores[idx], "rationale": "ok"}

    ctx["llm_side_effect"] = side_effect


@given("the new skill introduces no new behaviors")
def no_new_behaviors(ctx):
    ctx["behavior_response"] = {"new_behaviors": []}


@given('the new skill introduces a new behavior "handles legacy COBOL"')
def new_behavior_found(ctx):
    ctx["behavior_response"] = {"new_behaviors": ["handles legacy COBOL"]}
    ctx["speciate_expected"] = True


@given("the existing skill has no evals")
def no_evals(ctx):
    evals_dir = ctx["skill_dir"] / "evals"
    evals_dir.mkdir(exist_ok=True)
    (evals_dir / "evals.json").write_text(
        json.dumps({"skill_name": "bdd-writer", "evals": []}), encoding="utf-8"
    )


@given("the soul invariants are satisfied")
def soul_satisfied(ctx):
    ctx.setdefault("llm_side_effect", None)
    if ctx["llm_side_effect"] is None:
        ctx["llm_side_effect"] = lambda system, prompt: {
            "satisfied": True,
            "violations": [],
        }


@given("the existing skill has no soul.md")
def no_soul_file(ctx):
    # Background may have written soul.md — remove it
    soul_path = ctx["skill_dir"] / "soul.md"
    if soul_path.exists():
        soul_path.unlink()
    _write_skill(ctx["skill_dir"])
    _write_evals(ctx["skill_dir"])
    ctx["no_soul"] = True


@given("the new skill average score is below the minimum pass rate")
def below_min_pass_rate(ctx):
    call_num = [0]

    def side_effect(system, prompt):
        call_num[0] += 1
        if call_num[0] == 1:
            return {"satisfied": True, "violations": []}
        # old scores high; new scores 0.4 (below 0.80 min)
        return {"score": 0.9 if call_num[0] <= 3 else 0.4, "rationale": "ok"}

    ctx["llm_side_effect"] = side_effect


@given("the new skill fails eval 1 which is a critical eval")
def fails_critical_eval(ctx):
    call_num = [0]

    def side_effect(system, prompt):
        call_num[0] += 1
        if call_num[0] == 1:
            return {"satisfied": True, "violations": []}
        # new skill scores 0.2 on all evals → critical eval 1 fails (<0.5)
        return {"score": 0.9 if call_num[0] <= 3 else 0.2, "rationale": "ok"}

    ctx["llm_side_effect"] = side_effect


# ---------------------------------------------------------------------------
# When
# ---------------------------------------------------------------------------


@when("I run the eval gate")
def run_gate(ctx):
    skill_dir = ctx["skill_dir"]
    proposed = ctx["proposed_path"]
    side_effect = ctx.get("llm_side_effect")
    behavior_response = ctx.get("behavior_response")

    # Patch _trigger_speciation always; patch detect_new_behaviors when behavior
    # response is configured (avoids fragile system-prompt string detection).
    patches = [
        patch("cornerstone.runtime.eval_gate._trigger_speciation"),
    ]
    if behavior_response is not None:
        patches.append(
            patch(
                "cornerstone.runtime.eval_gate.detect_new_behaviors",
                return_value=behavior_response.get("new_behaviors", []),
            )
        )

    with patch("cornerstone.runtime.eval_gate._call_llm") as mock_llm:
        mock_speciate = MagicMock()
        with patch("cornerstone.runtime.eval_gate._trigger_speciation", mock_speciate):
            if ctx.get("no_soul"):
                # No soul.md: only scoring calls, no soul-check call
                mock_llm.return_value = {"score": 0.9, "rationale": "ok"}
            elif side_effect:
                mock_llm.side_effect = side_effect
            if behavior_response is not None:
                with patch(
                    "cornerstone.runtime.eval_gate.detect_new_behaviors",
                    return_value=behavior_response.get("new_behaviors", []),
                ):
                    ctx["outcome"] = run_eval_gate(
                        "bdd-writer", skill_dir, proposed, verbose=False
                    )
            else:
                ctx["outcome"] = run_eval_gate(
                    "bdd-writer", skill_dir, proposed, verbose=False
                )

        ctx["llm_call_count"] = mock_llm.call_count
        ctx["speciate_called"] = mock_speciate.called

        soul_check_calls = [
            c for c in mock_llm.call_args_list if "invariant" in c.args[0].lower()
        ]
        ctx["soul_calls"] = len(soul_check_calls)


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then('the outcome should be "accept"')
def outcome_accept(ctx):
    assert ctx["outcome"] == ACCEPT


@then('the outcome should be "reject"')
def outcome_reject(ctx):
    assert ctx["outcome"] == REJECT


@then('the outcome should be "speciate"')
def outcome_speciate(ctx):
    assert ctx["outcome"] == SPECIATE


@then("the old skill is preserved")
def old_skill_preserved(ctx):
    content = (ctx["skill_dir"] / "SKILL.md").read_text(encoding="utf-8")
    assert content == OLD_SKILL


@then("the agent creator is invoked to produce two specialized sub-agents")
def agent_creator_invoked(ctx):
    assert ctx["speciate_called"] is True


@then("no A/B scoring LLM calls are made")
def no_scoring_calls(ctx):
    # Only the soul check call should have been made (or zero if no soul)
    assert ctx["llm_call_count"] <= 1


@then("no soul invariant LLM call is made")
def no_soul_call(ctx):
    assert ctx["soul_calls"] == 0
