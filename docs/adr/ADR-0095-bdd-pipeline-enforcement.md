# ADR-0095 — BDD Pipeline Enforcement: Two-Layer Gate Strategy

**Status:** Accepted
**Date:** 2026-05-21
**Deciders:** Juan Jose Alban Ortiz
**Tags:** quality, bdd, ci, agent-skills

---

## Context

A project generated from the Cornerstone `base` starter ("LODGE") reached production with 59%
test coverage. The Cornerstone framework documents a mandatory development pipeline:

```
tech-lead → bdd-writer → tdd-developer → code-reviewer → qa-validator
```

Post-incident analysis revealed three categories of enforcement gap:

### Category 1 — CI Gaps

1. No starter CI workflow checks for BDD feature files or `pytest-bdd` scenario collection.
2. The `agents` starter uses `--cov-fail-under=80` (all others use 100%); intentional but undocumented.
3. The `agents` starter ships with no `.pre-commit-config.yaml`.
4. `pytest-bdd` is absent from the `agents` starter's CI install step.

### Category 2 — Agent Skill Gaps

5. `bdd-writer/SKILL.md` was written for archaeology/reverse-engineering workflows. Its output
   path (`output/bdd/`), input sources (`retro-report.md`), and domain tags (`@hardware`,
   `@windows-only`) are wrong for greenfield development. It ships in `common/` but is misrouted
   to greenfield projects.
6. `code-reviewer/SKILL.md` enforces ADRs and security but has no BDD coverage check. It is the
   highest-traffic gate (every diff passes through it) and currently the biggest blind spot.
7. `tdd-developer/SKILL.md` Step 0 blocks on missing BDD scenarios but gives no path anchor or
   machine-verifiable command to check.
8. `qa-validator/SKILL.md` asks "Is the scenario running in CI?" but the referenced CI wiring
   (pytest-bdd steps) does not exist in starter templates.
9. `tech-lead/SKILL.md` DoD template is missing step-definition and collect-only checkboxes.

### Root Cause

The BDD pipeline is enforced by documentation convention, not by machine contract. Agents that
skip `bdd-writer` or `tech-lead` face no automated gate. Coverage at 100% can be achieved by
writing tests after code — coverage is an outcome metric, not a process metric.

---

## Decision

Implement a two-layer enforcement strategy: CI gates and agent skill corrections.

### Layer 1 — CI: BDD Gate (all source-code starters)

Add a `bdd-gate` CI job to all source-code starters (`base`, `cli`, `mcp`, `pipeline`, `api`,
`rtk`). The gate is delivered as a template-script `tools/check_bdd_gate.py` in the `common/`
template (mirroring `tools/adr_gate.py`). It:

- Inspects `git diff` for new/modified `.py` files under `src/`
- Runs `pytest --collect-only tests/features/ -q` and counts collected scenarios
- Fails if source files changed but zero scenarios are collected
- Supports `[skip-bdd]` bypass token (logged to `.bdd-gate-bypasses.log`)
- Supports `--ci` flag for GitHub Actions invocation

**Rationale for template-script over CLI subcommand:** Adding a `cornerstone bdd-gate`
subcommand would require changes to `cornerstone/adapters/inbound/cli.py` and domain modules,
adding test coverage obligations to Cornerstone core. The template-script pattern (ADR-0049)
keeps governance delivery inside starter templates with zero core impact.

**Exception — `archaeology` starter:** Its BDD output is `output/bdd/features/` (written by
the archaeology `bdd-writer`). The gate receives `--features-dir output/bdd/features`.

**Exception — `agents` starter:** It validates Python tool scripts, not application source under
`src/`. The BDD gate does not apply.

### Layer 2 — Agent Skills: Pipeline-Order Enforcement

**2a. New skill: `bdd-writer-greenfield`**

A new skill in `common/.agents/skills/software/quality/bdd-writer-greenfield/` for greenfield
feature development. Distinct from the existing `bdd-writer` (which remains for archaeology).
Output path: `tests/features/`. Input: acceptance criteria, not retro-report. Tags: `@wip`,
`@smoke`, `@regression`.

Non-archaeology starter AGENTS.md routing tables are updated to point to `bdd-writer-greenfield`.
Archaeology starters retain `bdd-writer`.

**2b. `code-reviewer`: add Step 0.5 — BDD coverage check**

Mirrors the existing Step 0 ADR check. Flags `BDD-MISSING` as CRITICAL for any new `src/`
module without a corresponding `.feature` file. This is the highest-leverage change: it runs
on every diff.

**2c. `tdd-developer`: explicit path + machine-verifiable prerequisite**

Step 0 gains a path anchor (`tests/features/`) and a runnable check:
`pytest --collect-only tests/features/ -q`. Removes ambiguity about where to look.

**2d. `qa-validator`: concrete CI check**

Replace abstract "Is the scenario running in CI?" with a 3-point checklist:
(a) `pytest --collect-only tests/features/` collects the scenario,
(b) CI workflow includes a `pytest tests/features/` step,
(c) that step is not `continue-on-error`.

**2e. `tech-lead`: DoD completeness**

Add to Definition of Done: step definitions exist, `pytest --collect-only` passes, no
`NotImplementedError` stubs. Add "1.5 BDD collected and passing" to Merge Gate Review.

### `agents` Starter 80% Coverage — Explicit Policy

The `agents` starter tests Python validator tooling (`validate_skill.py`, `validate_evals.py`,
`validate_paths.py`) — imperative file-system scanning scripts. Reaching 100% would require
mocking filesystem operations in ways that reduce test validity. The 80% threshold is
intentional policy. It is now documented here to distinguish it from a gap.

---

## Consequences

### Positive

- Every source-code change in a generated project must demonstrate BDD coverage before merge.
- The agent swarm has machine-verifiable preconditions at every pipeline stage.
- `code-reviewer` becomes a dual-gate: ADR policy + BDD policy.
- Greenfield and archaeology BDD workflows are no longer conflated.

### Negative / Trade-offs

- Existing generated projects must add `tests/features/` structure and `check_bdd_gate.py` to
  adopt the gate (not retroactive).
- The `[skip-bdd]` bypass can be misused; it is logged but not rate-limited.

### Files Changed

**New files:**
- `cornerstone/data/starters/common/.../tools/check_bdd_gate.py`
- `cornerstone/data/starters/common/.../tests/features/.gitkeep`
- `cornerstone/data/starters/common/.../tests/features/steps/.gitkeep`
- `cornerstone/data/starters/common/.../.agents/skills/software/quality/bdd-writer-greenfield/SKILL.md`
- `cornerstone/data/starters/common/.../.agents/skills/software/quality/bdd-writer-greenfield/evals/evals.json`
- `cornerstone/data/starters/agents/.../.pre-commit-config.yaml`

**Modified files:**
- `common/.agents/skills/software/quality/code-reviewer/SKILL.md` — add Step 0.5
- `common/.agents/skills/software/quality/tdd-developer/SKILL.md` — Step 0 path anchor
- `common/.agents/skills/software/quality/qa-validator/SKILL.md` — concrete CI check
- `common/.agents/skills/software/quality/tech-lead/SKILL.md` — DoD + Merge Gate
- CI workflows: `base`, `cli`, `mcp`, `pipeline`, `api`, `rtk`, `archaeology`, `agents`
- AGENTS.md routing tables: `base`, `cli`, `mcp`, `pipeline`, `api`, `rtk`
