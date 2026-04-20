# ADR-0039 — TDD+BDD Dream Team and Archaeology Starter

| Field | Value |
|-------|-------|
| **ID** | ADR-0039 |
| **Title** | TDD+BDD Dream Team Skills and Archaeology Starter |
| **Status** | Accepted |
| **Date** | 2026-04-01 |
| **Deciders** | Claude, Gemini |
| **Supersedes** | — |
| **Related** | ADR-0021 (Skill Files as Executable Prompt Logic), ADR-0024 (Starters System), ADR-0029 (Composable Capabilities), ADR-0038 (Ruflo Integration) |

---

## Context

The existing agent swarm had no explicit forward-TDD pipeline. The archaeology skills existed (retro-engineer, software-archeologist, bdd-writer in archaeology mode), but:

1. **No story intake gate** — stories started without clear, binary acceptance criteria, leading to scope creep and rework
2. **bdd-writer was backwards** — designed for extracting specs FROM existing code, not writing them BEFORE code
3. **No TDD enforcer** — no agent refused implementation without prior failing tests
4. **No QA validation gate** — code was reviewed but never validated against behavioral scenarios
5. **No archaeology starter** — the base starter mixed forward and archaeology skills, making it harder to focus on one mode
6. **No knowledge bridge** — archaeology outputs had no formal protocol to reach the forward team

## Decision

### 1. Three new quality skills added to all starters

**tech-lead** (`.agents/skills/software/quality/tech-lead/SKILL.md`)
- Mandatory story intake gate: 6-item checklist (binary ACs, edge cases, dependencies, ADR required, security implications)
- Task decomposition graph: bdd-writer → tdd-developer → architect/adr-writer → tdd-developer → code-reviewer → qa-validator
- Merge gate: verifies all ACs have BDD scenarios, coverage did not drop, no new linting errors

**tdd-developer** (`.agents/skills/software/quality/tdd-developer/SKILL.md`)
- Enforces Red→Green→Refactor cycle, one behavior at a time
- Refuses implementation without prior failing tests
- Treats 100% coverage as a byproduct of TDD, not a goal
- Coverage gaps are treated as evidence that TDD was not followed

**qa-validator** (`.agents/skills/software/quality/qa-validator/SKILL.md`)
- Scenario coverage audit: every AC must map to a BDD scenario
- Exploratory testing with documented charters
- Blocks merge if: any AC missing a scenario, HIGH/CRITICAL findings, coverage dropped, TDD was bypassed

### 2. All starters updated

All five starters (base, cli, mcp, api, archaeology) now include the quality skills and a TDD+BDD routing table in `AGENTS.md`. The mandatory workflow is:

```
Story → tech-lead → bdd-writer → tdd-developer (RED) → tdd-developer (GREEN/REFACTOR) → code-reviewer → qa-validator → merge
```

### 3. New `archaeology` starter

A dedicated starter for legacy reverse-engineering. It includes:
- Discovery skills: software-archeologist, retro-engineer, cobol-analyst, unknown-domain-protocol
- Bridge skills: bdd-writer (archaeology mode), characterization-tester, code-reviewer
- Core skills: learning-protocol (knowledge persistence)
- `docs/knowledge/KNOWLEDGE_BRIDGE.md` — formal handoff protocol to the forward-TDD team

### 4. Knowledge Bridge protocol

Defines how archaeology outputs reach the forward team:
- Shared `docs/knowledge/` directory that both teams write to and read from
- `output/handoff/features/*.feature` — the formal handoff artifact
- Shared glossary format in `docs/knowledge/glossary.md`
- GitHub issue tagged `archaeology-handoff` as the handoff ceremony

### 5. Orchestrator updated

The core `orchestrator` skill now has two execution paths:
- **Forward-TDD pipeline**: tech-lead → bdd-writer → tdd-developer → architect/adr-writer → tdd-developer → code-reviewer → qa-validator
- **Archaeology pipeline**: software-archeologist → specialist analysts → characterization-tester → bdd-writer → learning-protocol → handoff

## Consequences

### Positive
- Every story now has clear binary ACs before any code is written
- No implementation can reach review without prior failing test evidence
- The archaeology team has a dedicated environment optimized for discovery work
- Knowledge is no longer lost at the archaeology→implementation handoff
- 5 complete starter options covering all project archetypes

### Negative
- Adds process overhead per story (story intake gate, scenario writing before coding)
- Teams must maintain the shared `docs/knowledge/` directory actively

### Neutral
- bdd-writer now has two modes: forward (AC → Gherkin) and archaeology (reverse-engineer → Gherkin)
- AGENTS.md routing tables are now longer in all starters

## Compliance

The ADR-first mandate (AGENTS.md §2) was honored: this ADR was written to document the decision to add these skills and starters.
