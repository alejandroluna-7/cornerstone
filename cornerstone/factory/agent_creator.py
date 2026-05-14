"""Factory: cornerstone new agent — agentic skill creator and evolver (ADR-0030).

This module implements the LLM-driven skill authorship workflow:
  cornerstone new agent <skill-name>             # create from scratch
  cornerstone new agent <skill-name> --evolve    # evolve existing skill
  cornerstone new agent <skill-name> --eval-only # generate evals only (used by eval_gate)

The LLM (Claude by default, Gemini via CORNERSTONE_AGENT_PROVIDER=gemini) receives:
  - soul.md         : invariant specification
  - SKILL.md (old)  : current implementation (if evolving)
  - SKILL.md (new)  : proposed implementation (if --evolve)
  - evals.json      : existing test cases

And produces:
  - Outcome: accept | reject | speciate
  - new_skill.md         (if creating or merging)
  - specialized_old.md   (if speciating — old behaviors hardened)
  - specialized_new.md   (if speciating — new behaviors added)
  - new_evals.json       (covering evals for uncovered behaviors)
  - soul_violations      (list of violations found)
"""
# pylint: disable=too-many-arguments,subprocess-run-check,too-many-locals,too-many-positional-arguments

from __future__ import annotations

import json
import os
import subprocess  # nosec B404
import tempfile
from pathlib import Path

from cornerstone.context import get_llm_config

_SOUL_TEMPLATE = Path(__file__).parent.parent / "data" / "agents" / "soul_template.md"
_SKILL_MARKER = "SKILL.md"
_MD_CODE_FENCE = "```markdown"

# ---------------------------------------------------------------------------
# Context assembly
# ---------------------------------------------------------------------------


def _read_safe(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _build_context(
    skill_name: str,
    soul: str,
    old_skill: str,
    new_skill: str,
    evals: str,
    mode: str,
) -> str:
    """Assemble the full context string sent to the LLM agent."""
    parts = [
        f"# Cornerstone Agent Creator — mode: {mode}",
        f"## Skill: {skill_name}",
        "",
        "## soul.md (invariant specification — never changes without ADR)",
        _MD_CODE_FENCE,
        soul or "(no soul.md yet — derive invariants from skill content)",
        "```",
    ]

    if old_skill:
        parts += [
            "",
            "## Current SKILL.md (old implementation)",
            _MD_CODE_FENCE,
            old_skill,
            "```",
        ]

    if new_skill:
        parts += [
            "",
            "## Proposed SKILL.md (new implementation)",
            _MD_CODE_FENCE,
            new_skill,
            "```",
        ]

    if evals:
        parts += [
            "",
            "## Existing evals (evals/evals.json)",
            "```json",
            evals,
            "```",
        ]

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# System prompt by mode
# ---------------------------------------------------------------------------

_SYSTEM_CREATE = """\
You are an expert agent designer creating a new Cornerstone skill from scratch.

Given the soul.md specification, produce:
1. A complete SKILL.md following the Cornerstone skill format (YAML frontmatter + sections)
2. A comprehensive evals.json with at least 3 evals covering core behaviors
3. A soul.md if one was not provided (derive invariants from the skill's purpose)

Output strict JSON:
{
  "outcome": "created",
  "skill_md": "<full SKILL.md content>",
  "soul_md": "<full soul.md content>",
  "evals_json": { ...evals structure... },
  "notes": "<brief explanation>"
}
"""

_SYSTEM_EVOLVE = """\
You are an expert agent designer evaluating a proposed improvement to an existing skill.

Your task:
1. Check soul invariants: does the proposed SKILL.md satisfy all invariants in soul.md?
2. Identify behaviors in the proposed SKILL.md NOT covered by existing evals
3. Determine the outcome:
   - "accept": proposed skill wins on all existing evals, no new behaviors OR new behaviors
     are covered by existing evals
   - "reject": proposed skill violates soul invariants OR is clearly worse with no new behaviors
   - "speciate": old skill wins existing evals BUT proposed skill introduces genuinely new
     behaviors not covered by existing evals — create TWO specialized sub-agents

For "speciate" outcome:
- Analyze which evals the OLD skill owns (behaviors A, B, C)
- Analyze which new behaviors the NEW skill introduces (behavior D)
- Write a specialized SKILL.md for each sub-agent, each stripped to its domain
- Write new evals: old gets A+B+C hardened; new gets D + regression evals for A+B
- The old sub-agent keeps the original name; new sub-agent gets name + "-<specialization>"

Output strict JSON:
{
  "outcome": "accept" | "reject" | "speciate",
  "soul_violations": [{"invariant": str, "reason": str}],
  "uncovered_behaviors": ["<behavior description>"],
  "specialized_old_skill_md": "<content or null>",
  "specialized_old_name": "<name or null>",
  "specialized_new_skill_md": "<content or null>",
  "specialized_new_name": "<name-specialization or null>",
  "new_evals_json": { ...new evals to add... },
  "recommendation": "<one-line rationale>"
}
"""

_SYSTEM_EVAL_ONLY = """\
You are an expert agent designer generating evals for a skill.

Given the soul.md and SKILL.md, identify core behaviors not covered by existing evals
and write new evals for them.

Output strict JSON:
{
  "outcome": "evals_generated",
  "uncovered_behaviors": ["<behavior>"],
  "new_evals_json": { ...evals structure... },
  "notes": "<brief explanation>"
}
"""

_SYSTEM_BY_MODE = {
    "create": _SYSTEM_CREATE,
    "evolve": _SYSTEM_EVOLVE,
    "eval-only": _SYSTEM_EVAL_ONLY,
}


# ---------------------------------------------------------------------------
# LLM invocation
# ---------------------------------------------------------------------------


def _call_claude(system: str, context: str, model: str) -> dict:
    """Invoke claude CLI subprocess and parse JSON response."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(context)
        ctx_path = f.name

    try:
        result = subprocess.run(  # nosec B603, B607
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
        raw = result.stdout.strip()
        # claude --output-format json wraps in {"type":"result","result":...}
        outer = json.loads(raw)
        content = outer.get("result", raw)
        if isinstance(content, str):
            # Strip markdown code fences if present
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0]
            return json.loads(content)
        return content
    finally:
        os.unlink(ctx_path)


def _call_gemini(system: str, context: str, model: str) -> dict:
    """Invoke Gemini API via google-genai SDK."""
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
        context,
        generation_config={"response_mime_type": "application/json"},
    )
    return json.loads(response.text)


def _call_llm(system: str, context: str) -> dict:
    """Dispatch to the configured LLM provider."""
    provider, model, fallback = get_llm_config()

    def do_call(p: str, m: str) -> dict:
        if p == "gemini":
            return _call_gemini(system, context, m)
        return _call_claude(system, context, m)

    try:
        return do_call(provider, model)
    except Exception as e:
        if fallback:
            alt_provider = "claude" if provider == "gemini" else "gemini"
            print(
                f"[agent-creator] {provider} failed ({e}), falling back to {alt_provider}..."
            )
            return do_call(alt_provider, "")
        raise


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------


def _write_skill(skill_dir: Path, name: str, content: str) -> Path:
    target = skill_dir.parent / name / _SKILL_MARKER
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def _merge_evals(evals_path: Path, new_evals: dict) -> None:
    """Append new evals to existing evals.json, re-numbering IDs."""
    existing: dict = {"skill_name": "", "evals": []}
    if evals_path.exists():
        try:
            existing = json.loads(evals_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass

    next_id = max((e.get("id", 0) for e in existing["evals"]), default=0) + 1
    for eval_entry in new_evals.get("evals", []):
        eval_entry["id"] = next_id
        existing["evals"].append(eval_entry)
        next_id += 1

    evals_path.parent.mkdir(parents=True, exist_ok=True)
    evals_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_agent_creator(
    skill_name: str,
    skills_root: Path,
    proposed_skill_path: Path | None = None,
    mode: str = "create",
    verbose: bool = True,
) -> dict:
    """Run the agentic skill creator workflow.

    Parameters
    ----------
    skill_name:
        Name of the skill to create or evolve.
    skills_root:
        Root of the skills directory (e.g. .agents/skills/ or
        cornerstone/data/agents/common/software/quality/).
    proposed_skill_path:
        Path to the proposed new SKILL.md (required for evolve mode).
    mode:
        'create' | 'evolve' | 'eval-only'
    verbose:
        Print progress messages.

    Returns
    -------
    dict
        LLM response with outcome + generated artifacts.
    """
    skill_dir = skills_root / skill_name
    soul_path = skill_dir / "soul.md"
    old_skill_path = skill_dir / _SKILL_MARKER
    evals_path = skill_dir / "evals" / "evals.json"

    soul = _read_safe(soul_path)
    old_skill = _read_safe(old_skill_path)
    new_skill = _read_safe(proposed_skill_path)
    evals = _read_safe(evals_path)

    if verbose:
        provider, _, _ = get_llm_config()
        print(f"[agent-creator] mode     : {mode}")
        print(f"[agent-creator] skill    : {skill_name}")
        print(f"[agent-creator] provider : {provider}")

    system = _SYSTEM_BY_MODE.get(mode, _SYSTEM_CREATE)
    context = _build_context(skill_name, soul, old_skill, new_skill, evals, mode)

    if verbose:
        print("[agent-creator] calling LLM...")
    response = _call_llm(system, context)
    outcome = response.get("outcome", "unknown")

    if verbose:
        print(f"[agent-creator] outcome  : {outcome}")

    _apply_outcome(
        outcome,
        response,
        skill_name,
        skill_dir,
        soul_path,
        evals_path,
        proposed_skill_path,
        new_skill,
        verbose,
    )
    return response


def _apply_outcome(
    outcome: str,
    response: dict,
    skill_name: str,
    skill_dir: Path,
    soul_path: Path,
    evals_path: Path,
    proposed_skill_path: Path | None,
    new_skill: str,
    verbose: bool,
) -> None:
    if outcome == "created":
        _apply_created(response, skill_name, skill_dir, soul_path, evals_path, verbose)
    elif outcome == "accept":
        _apply_accept(
            response, skill_dir, evals_path, proposed_skill_path, new_skill, verbose
        )
    elif outcome == "speciate":
        _apply_speciate(response, skill_name, skill_dir, verbose)
    elif outcome == "reject":
        _apply_reject(response, verbose)


def _apply_created(
    response: dict,
    skill_name: str,
    skill_dir: Path,
    soul_path: Path,
    evals_path: Path,
    verbose: bool,
) -> None:
    if response.get("skill_md"):
        _write_skill(skill_dir, skill_name, response["skill_md"])
        if verbose:
            print(f"[agent-creator] wrote    : {skill_dir / 'SKILL.md'}")
    if response.get("soul_md") and not soul_path.exists():
        soul_path.write_text(response["soul_md"], encoding="utf-8")
    if response.get("evals_json"):
        _merge_evals(evals_path, response["evals_json"])


def _apply_accept(
    response: dict,
    skill_dir: Path,
    evals_path: Path,
    proposed_skill_path: Path | None,
    new_skill: str,
    verbose: bool,
) -> None:
    if proposed_skill_path:
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / _SKILL_MARKER).write_text(new_skill, encoding="utf-8")
        if verbose:
            print(f"[agent-creator] accepted : {proposed_skill_path.name}")
    if response.get("new_evals_json"):
        _merge_evals(evals_path, response["new_evals_json"])


def _write_speciated_skill(
    skill_dir: Path, key: str, name: str, response: dict, verbose: bool
) -> None:
    if response.get(key):
        p = _write_skill(skill_dir, name, response[key])
        if verbose:
            print(f"[agent-creator] speciated: {p}")


def _apply_speciate(
    response: dict, skill_name: str, skill_dir: Path, verbose: bool
) -> None:
    old_name = response.get("specialized_old_name") or skill_name
    new_name = response.get("specialized_new_name") or f"{skill_name}-extended"

    _write_speciated_skill(
        skill_dir, "specialized_old_skill_md", old_name, response, verbose
    )
    _write_speciated_skill(
        skill_dir, "specialized_new_skill_md", new_name, response, verbose
    )

    if response.get("new_evals_json"):
        for name in (old_name, new_name):
            _merge_evals(
                skill_dir.parent / name / "evals" / "evals.json",
                response["new_evals_json"],
            )

    if verbose:
        print(
            f"[agent-creator] speciation: {old_name} (existing) + {new_name} (new behaviors)"
        )


def _apply_reject(response: dict, verbose: bool) -> None:
    if not verbose:
        return
    violations = response.get("soul_violations", [])
    if violations:
        print("[agent-creator] REJECTED — soul violations:")
        for v in violations:
            print(f"  • {v.get('invariant')}: {v.get('reason')}")
    else:
        print(
            f"[agent-creator] REJECTED — {response.get('recommendation', 'no rationale')}"
        )
