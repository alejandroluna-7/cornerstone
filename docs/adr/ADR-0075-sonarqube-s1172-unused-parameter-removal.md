# ADR-0075: SonarQube S1172 — Remove Unused Function Parameters

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6 (agentic session)
**Date:** 2026-05-13
**Technical Story:** SonarQube rule S1172 flagged four function parameters that are declared but never read inside their function bodies (GitHub issues #165, #166, #167, #170).

---

## Context and Problem Statement

Four functions carry parameters that are accepted in the signature but never referenced in the body. This creates a misleading API contract — callers believe the parameter influences the function's behaviour, but it does not. The `# pylint: disable=unused-argument` suppression on `runtime/eval.py` was masking the issue module-wide rather than targeting a legitimate case.

| Issue | File | Parameter |
|---|---|---|
| #170 | `cornerstone/runtime/eval.py:14` | `temp_dir` in `_scaffold_project()` |
| #165 | `cornerstone/runtime/eval_gate.py:411` | `skill_name` in the affected function |
| #166 | `cornerstone/runtime/eval_gate.py:412` | `skill_dir` in the affected function |
| #167 | `cornerstone/runtime/eval_gate.py:413` | `new_skill_path` in the affected function |

---

## Decision

Remove the unused parameters from each function signature and update all call sites and tests accordingly. Remove the module-level `# pylint: disable=unused-argument` suppression from `eval.py` since it was placed there solely to hide this pattern.

Where a function's signature is dictated by an external interface or callback contract that requires the parameter to exist (even if unused in this implementation), keep the parameter and add a targeted `# noqa: ARG001` or `# pylint: disable=unused-argument` inline comment with an explanatory note. No such case applies here — all four functions are internal helpers with no imposed signature.

---

## Consequences

- Call sites that passed the now-removed argument must be updated to drop it.
- Tests that called these functions with the unused argument are updated in the same commit.
- No behaviour change — the parameters were silently ignored before.
