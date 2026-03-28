"""Runtime: eval-gated sync — soul check, A/B scoring, speciation (ADR-0030 §2).

Orchestrates the three-outcome eval gate for cornerstone sync:

  1. Soul invariant check  — LLM reads soul.md + new SKILL.md; violation → REJECT
  2. A/B eval scoring      — LLM scores old and new skill on each existing eval
  3. Outcome dispatch:
       new wins all evals  → ACCEPT (overwrite local skill)
       old wins, no new    → REJECT (keep old, log suggestion)
       old wins + new bhvs → SPECIATE (call agent_creator to produce two sub-agents)

All LLM calls use the same provider dispatch as agent_creator
(CORNERSTONE_AGENT_PROVIDER=claude|gemini, default: claude).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

_PROVIDER_ENV = "CORNERSTONE_AGENT_PROVIDER"
_DEFAULT_PROVIDER = "claude"
_DEFAULT_MODEL = "claude-opus-4-6"

# ---------------------------------------------------------------------------
# Outcome constants
# ---------------------------------------------------------------------------

ACCEPT = "accept"
REJECT = "reject"
SPECIATE = "speciate"

# ---------------------------------------------------------------------------
# LLM dispatch (mirrors agent_creator — kept local to avoid coupling)
# ---------------------------------------------------------------------------


def _call_claude(system: str, prompt: str, model: str) -> dict:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(prompt)
        ctx_path = f.name
    try:
        result = subprocess.run(
            [
                "claude",
                "--output-format",
                "json",
                "--model",
                model,
                "--system",
                system,
                "--print",
                f"@{ctx_path}",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"claude exited {result.returncode}: {result.stderr[:200]}"
            )
        outer = json.loads(result.stdout.strip())
        content = outer.get("result", result.stdout.strip())
        if isinstance(content, str):
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0]
            return json.loads(content)
        return content
    finally:
        os.unlink(ctx_path)


def _call_gemini(system: str, prompt: str, model: str) -> dict:
    try:
        import google.generativeai as genai  # type: ignore[import]
    except ImportError as e:
        raise RuntimeError(
            "google-generativeai not installed. Run: pip install google-generativeai"
        ) from e
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY environment variable not set")
    genai.configure(api_key=api_key)
    client = genai.GenerativeModel(
        model_name=model or "gemini-2.0-flash",
        system_instruction=system,
    )
    response = client.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"},
    )
    return json.loads(response.text)


def _call_llm(system: str, prompt: str) -> dict:
    provider = os.environ.get(_PROVIDER_ENV, _DEFAULT_PROVIDER).lower()
    model = os.environ.get("CORNERSTONE_AGENT_MODEL", "")
    if provider == "gemini":
        return _call_gemini(system, prompt, model)
    return _call_claude(system, prompt, model or _DEFAULT_MODEL)


# ---------------------------------------------------------------------------
# Soul invariant check
# ---------------------------------------------------------------------------

_SOUL_CHECK_SYSTEM = """\
You are checking whether a proposed SKILL.md satisfies all invariants in soul.md.

Return strict JSON:
{
  "satisfied": true | false,
  "violations": [{"invariant": "<text>", "reason": "<why violated>"}]
}
Return an empty violations list when satisfied is true.
"""


def check_soul_invariants(soul_md: str, new_skill_md: str) -> dict:
    """LLM soul invariant check. Returns {satisfied: bool, violations: [...]}."""
    prompt = (
        "## soul.md\n```markdown\n"
        + soul_md
        + "\n```\n\n## Proposed SKILL.md\n```markdown\n"
        + new_skill_md
        + "\n```"
    )
    return _call_llm(_SOUL_CHECK_SYSTEM, prompt)


# ---------------------------------------------------------------------------
# Per-eval scoring (LLM-as-judge)
# ---------------------------------------------------------------------------

_SCORE_SYSTEM = """\
You are an expert evaluator. Given a skill specification (SKILL.md) and a test case,
estimate how well an agent following the skill would perform on the test.

Return strict JSON:
{
  "score": <float 0.0–1.0>,
  "rationale": "<one sentence>"
}

Scoring guide:
1.0 = skill fully covers this behavior; expected output and assertions would clearly pass
0.5 = skill partially covers the behavior; some assertions might fail
0.0 = skill does not address this behavior at all
"""


def _score_one_eval(skill_md: str, eval_entry: dict) -> float:
    """Ask LLM: how well would an agent following skill_md perform on this eval?"""
    assertions_text = "\n".join(
        f"- {a['text']}" for a in eval_entry.get("assertions", [])
    )
    prompt = (
        "## SKILL.md\n```markdown\n"
        + skill_md
        + "\n```\n\n"
        + f"## Eval #{eval_entry.get('id', '?')}: {eval_entry.get('prompt', '')}\n"
        + f"**Expected output:** {eval_entry.get('expected_output', '')}\n"
        + f"**Assertions:**\n{assertions_text}"
    )
    try:
        result = _call_llm(_SCORE_SYSTEM, prompt)
        return float(result.get("score", 0.0))
    except Exception:  # noqa: BLE001
        return 0.0


def score_skill(skill_md: str, evals: list[dict]) -> list[float]:
    """Score all evals for a skill. Returns list of 0.0–1.0 floats."""
    return [_score_one_eval(skill_md, e) for e in evals]


# ---------------------------------------------------------------------------
# New behavior detection
# ---------------------------------------------------------------------------

_BEHAVIOR_SYSTEM = """\
You are comparing two skill implementations to identify NEW behaviors.

Given the old SKILL.md, the new SKILL.md, and the existing evals, list behaviors
that are present in the NEW skill but NOT covered by any existing eval.

Return strict JSON:
{
  "new_behaviors": ["<behavior description>", ...]
}
Return an empty list if all new-skill behaviors are already covered by existing evals.
"""


def detect_new_behaviors(
    old_skill_md: str,
    new_skill_md: str,
    evals: list[dict],
) -> list[str]:
    """Returns behaviors in new_skill not covered by existing evals."""
    evals_summary = "\n".join(
        f"- Eval {e.get('id', '?')}: {e.get('prompt', '')[:120]}" for e in evals
    )
    prompt = (
        "## Old SKILL.md\n```markdown\n"
        + old_skill_md
        + "\n```\n\n## New SKILL.md\n```markdown\n"
        + new_skill_md
        + "\n```\n\n## Existing evals\n"
        + evals_summary
    )
    try:
        result = _call_llm(_BEHAVIOR_SYSTEM, prompt)
        return result.get("new_behaviors", [])
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------------------
# Score comparison helpers
# ---------------------------------------------------------------------------


def _new_wins_all(old_scores: list[float], new_scores: list[float]) -> bool:
    """True if new skill scores >= old on every eval."""
    if not old_scores:
        return True
    return all(n >= o for o, n in zip(old_scores, new_scores))


def _load_evals(evals_path: Path) -> list[dict]:
    if not evals_path.exists():
        return []
    try:
        data = json.loads(evals_path.read_text(encoding="utf-8"))
        return data.get("evals", [])
    except json.JSONDecodeError:
        return []


def _read_safe(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Critical-eval enforcement
# ---------------------------------------------------------------------------


def _critical_evals_pass(
    scores: list[float],
    evals: list[dict],
    critical_ids: list[int],
) -> bool:
    """All critical evals must score >= 0.5."""
    id_to_score = {e.get("id"): s for e, s in zip(evals, scores)}
    return all(id_to_score.get(cid, 0.0) >= 0.5 for cid in critical_ids)


def _parse_pass_rate(line: str, default: float) -> float:
    try:
        return float(line.split(":", 1)[1].strip())
    except ValueError:
        return default


def _parse_critical_ids(line: str) -> list[int]:
    raw = line.split(":", 1)[1].strip().strip("[]")
    if not raw:
        return []
    try:
        return [int(x.strip()) for x in raw.split(",")]
    except ValueError:
        return []


def _parse_soul_baseline(soul_md: str) -> tuple[float, list[int]]:
    """Extract min_pass_rate and critical_evals from soul.md text."""
    min_pass_rate = 0.8
    critical_evals: list[int] = []
    for line in soul_md.splitlines():
        stripped = line.strip()
        if stripped.startswith("min_pass_rate:"):
            min_pass_rate = _parse_pass_rate(stripped, min_pass_rate)
        elif stripped.startswith("critical_evals:"):
            critical_evals = _parse_critical_ids(stripped)
    return min_pass_rate, critical_evals


# ---------------------------------------------------------------------------
# Speciation helper
# ---------------------------------------------------------------------------


def _trigger_speciation(
    skill_name: str,
    skill_dir: Path,
    new_skill_path: Path,
    verbose: bool,
) -> None:
    """Call agent_creator to produce two specialized sub-agents."""
    from cornerstone.factory.agent_creator import run_agent_creator  # noqa: PLC0415

    run_agent_creator(
        skill_name=skill_name,
        skills_root=skill_dir.parent,
        proposed_skill_path=new_skill_path,
        mode="evolve",
        verbose=verbose,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_eval_gate(
    skill_name: str,
    skill_dir: Path,
    new_skill_path: Path,
    verbose: bool = True,
) -> str:
    """Run the full eval gate for a proposed skill update.

    Parameters
    ----------
    skill_name:
        Name of the skill being updated.
    skill_dir:
        Directory of the existing skill (e.g. .agents/skills/bdd-writer/).
    new_skill_path:
        Path to the proposed new SKILL.md.
    verbose:
        Print progress messages.

    Returns
    -------
    str
        'accept' | 'reject' | 'speciate'
    """
    soul_md = _read_safe(skill_dir / "soul.md")
    old_skill_md = _read_safe(skill_dir / "SKILL.md")
    new_skill_md = _read_safe(new_skill_path)
    evals = _load_evals(skill_dir / "evals" / "evals.json")
    min_pass_rate, critical_ids = _parse_soul_baseline(soul_md)

    if verbose:
        print(f"[eval-gate] skill    : {skill_name}")
        print(f"[eval-gate] evals    : {len(evals)}")

    outcome = _evaluate(
        skill_name,
        skill_dir,
        new_skill_path,
        soul_md,
        old_skill_md,
        new_skill_md,
        evals,
        min_pass_rate,
        critical_ids,
        verbose,
    )

    if verbose:
        print(f"[eval-gate] outcome  : {outcome}")
    return outcome


def _evaluate(
    skill_name: str,
    skill_dir: Path,
    new_skill_path: Path,
    soul_md: str,
    old_skill_md: str,
    new_skill_md: str,
    evals: list[dict],
    min_pass_rate: float,
    critical_ids: list[int],
    verbose: bool,
) -> str:
    if soul_md:
        soul_result = check_soul_invariants(soul_md, new_skill_md)
        if not soul_result.get("satisfied", True):
            _log_violations(soul_result.get("violations", []), verbose)
            return REJECT

    if not evals:
        return ACCEPT

    return _score_and_dispatch(
        skill_name,
        skill_dir,
        new_skill_path,
        old_skill_md,
        new_skill_md,
        evals,
        min_pass_rate,
        critical_ids,
        verbose,
    )


def _log_violations(violations: list[dict], verbose: bool) -> None:
    if not verbose:
        return
    print("[eval-gate] REJECTED — soul violations:")
    for v in violations:
        print(f"  • {v.get('invariant')}: {v.get('reason')}")


def _score_and_dispatch(
    skill_name: str,
    skill_dir: Path,
    new_skill_path: Path,
    old_skill_md: str,
    new_skill_md: str,
    evals: list[dict],
    min_pass_rate: float,
    critical_ids: list[int],
    verbose: bool,
) -> str:
    if verbose:
        print("[eval-gate] scoring old skill...")
    old_scores = score_skill(old_skill_md, evals)
    if verbose:
        print("[eval-gate] scoring new skill...")
    new_scores = score_skill(new_skill_md, evals)

    old_avg = sum(old_scores) / len(old_scores)
    new_avg = sum(new_scores) / len(new_scores)
    if verbose:
        print(f"[eval-gate] scores   : old={old_avg:.2f}  new={new_avg:.2f}")

    if not _critical_evals_pass(new_scores, evals, critical_ids):
        if verbose:
            print("[eval-gate] REJECTED — critical evals failed")
        return REJECT

    if new_avg < min_pass_rate:
        if verbose:
            print(
                f"[eval-gate] REJECTED — new score {new_avg:.2f} < min_pass_rate {min_pass_rate}"
            )
        return REJECT

    if _new_wins_all(old_scores, new_scores):
        return ACCEPT

    return _check_speciation(
        skill_name,
        skill_dir,
        new_skill_path,
        old_skill_md,
        new_skill_md,
        evals,
        verbose,
    )


def _check_speciation(
    skill_name: str,
    skill_dir: Path,
    new_skill_path: Path,
    old_skill_md: str,
    new_skill_md: str,
    evals: list[dict],
    verbose: bool,
) -> str:
    if verbose:
        print("[eval-gate] old wins some evals — checking for new behaviors...")
    new_behaviors = detect_new_behaviors(old_skill_md, new_skill_md, evals)
    if not new_behaviors:
        if verbose:
            print("[eval-gate] no new behaviors — REJECT")
        return REJECT
    if verbose:
        print(f"[eval-gate] {len(new_behaviors)} new behavior(s) — SPECIATE")
        for b in new_behaviors:
            print(f"  + {b}")
    _trigger_speciation(skill_name, skill_dir, new_skill_path, verbose)
    return SPECIATE
