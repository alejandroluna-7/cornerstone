# ADR-0041: cookiecutter-creator Skill — Governed Starter Authoring

**Status:** Accepted
**Deciders:** Claude, Karim (ElCuboNegro)
**Date:** 2026-04-05
**Technical Story:** During the creation of the `pipeline` starter (ADR-0040), the agent began implementing without first writing BDD scenarios or an ADR — violating the ADR-first and BDD-first mandates. This revealed that CORNERSTONE has no skill governing the process of creating new starters themselves. The framework "eats its own dog food" for every project it generates, but not for its own evolution.

---

## Context and Problem Statement

When a developer or agent needs to create a new CORNERSTONE starter, there is no single source of truth for what "done" means. The agent must remember to: write an ADR, write BDD scenarios, implement the starter files, add tests to the existing test suite (`test_starters_roundtrip.py`, `test_starters_live.py`), register in `starters.yml`, update the ADR index, and create the corresponding skill/integration in cornerstone-agents. Without a skill encoding this checklist, steps get skipped — as happened during ADR-0040 creation.

---

## Decision Drivers

- The ADR-first mandate applies to CORNERSTONE itself, not just to generated projects
- The BDD-first mandate applies to CORNERSTONE itself — new starters need Gherkin scenarios
- Every new starter must ship with observability, quality gates (SonarQube, ruff, mypy, import-linter), and the TDD+BDD dream team skills (ADR-0039)
- The continuous growth loop (cornerstone-agents README) requires new knowledge to be captured in skills
- Agents (Claude, Gemini) should be able to create new starters autonomously, without missing steps

---

## Considered Options

1. **Document the process in AGENTS.md** as a "when creating a new starter" section
2. **New `cookiecutter-creator` skill** in `common/software/architecture/` in cornerstone-agents
3. **New `cornerstone add-starter` CLI command** that scaffolds the starter scaffolding

---

## Decision Outcome

**Chosen option: New `cookiecutter-creator` skill** (option 2), as a skill in `common/software/architecture/`. A skill is the right abstraction: it's executable prompt logic (ADR-0021), it ships to every project via `cornerstone sync`, and it can encode both the checklist AND the quality invariants. Option 1 (AGENTS.md note) is too informal — agents ignore inline notes in large files. Option 3 (CLI command) is premature generalization; we only have one new starter creation event per quarter.

### Positive Consequences

- Any agent can invoke `cookiecutter-creator` and get a governed, reproducible process
- The checklist is machine-readable: BDD → ADR → implement → register → test → skill
- Future starters (e.g., `streaming`, `ml-training`) will automatically follow the same quality bar
- The skill itself demonstrates dogfooding: the pipeline starter was created WITH this skill active

### Negative Consequences

- The skill adds ~200 lines to the common skills that every project inherits via sync
- It must be kept in sync with any changes to the starter system (e.g., if starters.yml schema changes)

---

## Skill Location and Invocation

```
cornerstone-agents/common/software/architecture/cookiecutter-creator/SKILL.md
```

Invocation triggers:
- User says "create a new starter for X"
- User says "add a new cookiecutter"
- Agent identifies a project archetype not covered by existing starters
- `starter-selector` skill recommends "create new starter"

---

## Links

- Related: ADR-0040 (pipeline starter — first use of this skill)
- Related: ADR-0021 (skill files as executable prompt logic)
- Related: ADR-0024 (starters system)
- Related: ADR-0029 (composable capabilities)
- Related: ADR-0039 (TDD+BDD dream team — quality invariant for all starters)
