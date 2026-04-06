# TDD+BDD Pipeline — The Dream Development Team

## Overview

Every Cornerstone-generated project comes pre-configured with a **TDD+BDD quality team** in `.agents/skills/software/quality/`. This pipeline enforces quality from the first moment a story is conceived.

## The Invariant

> No implementation without prior failing tests. A PR containing implementation code without test evidence predating it is automatically rejected.

## The Workflow

```
Story
 ├── 1. tech-lead      → define ACs and DoD (BLOCK if ACs are vague)
 ├── 2. bdd-writer     → write Gherkin scenarios (BEFORE any code)
 ├── 3. tdd-developer  → write failing unit tests (RED phase)
 ├── 4. tdd-developer  → implement until green (GREEN + REFACTOR)
 ├── 5. code-reviewer  → review diff + TDD discipline check
 └── 6. qa-validator   → scenario coverage audit + exploratory testing
```

## Each Role

### tech-lead
- Story intake gate: 6-item checklist (binary ACs, edge cases named, ADR required?, security implications?)
- BLOCKS if any item is NO
- Owns the Definition of Done
- Final merge gate: every AC must have a passing BDD scenario

### bdd-writer (forward mode)
- Writes Gherkin scenarios from acceptance criteria — NOT from existing code
- Anti-pattern: writing `When SCardConnect is called` (implementation). Correct: `When an authorized card is detected` (behavior)
- Scenarios are the behavioral contract — do not modify without tech-lead approval

### tdd-developer
- Enforces RED → GREEN → REFACTOR. One cycle per behavior. No batching.
- RED: writes failing test first. If it passes, the test is wrong.
- GREEN: minimum code to make the test pass (ugly is OK)
- REFACTOR: clean without changing behavior (tests must stay green after every change)
- 100% coverage is a byproduct of following this cycle, not a goal

### code-reviewer
- Checks TDD discipline: were tests written before implementation?
- Reviews for bugs, security holes, and ADR violations
- Not a style linter — ruff/mypy handle style

### qa-validator
- Scenario coverage audit: every AC must have a BDD scenario
- Exploratory testing with specific charters
- BLOCKS merge if: any AC missing, HIGH/CRITICAL findings, coverage dropped, TDD was bypassed

## Why This Works

The pipeline creates three overlapping safety nets:
1. **bdd-writer** ensures the requirement is understood before writing a single line
2. **tdd-developer** ensures the code satisfies the requirement by construction
3. **qa-validator** finds what the developer couldn't see (they were too close to the code)

## Skill Locations

All skills are in `.agents/skills/software/quality/`:
- `tech-lead/SKILL.md`
- `bdd-writer/SKILL.md`
- `tdd-developer/SKILL.md`
- `code-reviewer/SKILL.md`
- `qa-validator/SKILL.md`
