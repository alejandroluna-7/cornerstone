# Knowledge Bridge Protocol — Archaeology ↔ Forward-TDD

## The Problem

Legacy modernization produces two teams with different skills and timelines:
- **Archaeology team**: Understands what the legacy system does, but cannot build the modern replacement
- **Forward-TDD team**: Can build the modern replacement, but doesn't know what the legacy system does

Without a protocol, knowledge is lost at the handoff. The Knowledge Bridge solves this.

## The Solution

A shared `docs/knowledge/` directory with a formal handoff ceremony. Both teams write to it. Neither team works without reading it first.

## What Archaeology Produces

| Artifact | Location | Consumed by |
|----------|----------|-------------|
| Gherkin feature files | `output/handoff/features/*.feature` | tdd-developer (RED phase input) |
| Domain glossary | `docs/knowledge/glossary.md` | All agents |
| Data model map | `docs/knowledge/data-models.md` | architect, tdd-developer |
| ADRs from legacy | `docs/adr/` | adr-writer (forward team) |
| Risk register | `docs/knowledge/risks.md` | qa-validator, tech-lead |
| Open questions | `output/handoff/HANDOFF.md` | tech-lead (story intake) |

## What Forward Team Sends Back

| Artifact | Location | Consumed by |
|----------|----------|-------------|
| Discrepancies found | `docs/knowledge/discrepancies.md` | bdd-writer (rewrite specs) |
| Coverage gaps | `docs/knowledge/coverage-gaps.md` | characterization-tester |

## The Handoff Ceremony

1. Archaeology completes excavation of a module
2. All `.feature` files move to `output/handoff/features/`
3. `HANDOFF.md` is updated with open questions and risk areas
4. A GitHub issue is opened on the forward team's repo with tag `archaeology-handoff`
5. Forward team's `tech-lead` runs story intake on each feature file, treating it as the AC

## The Shared Glossary

Both teams MUST use the same domain language. Format:

```markdown
### [Term]
- **Source:** [where found in legacy code]
- **Meaning:** [what it does]
- **Aliases:** [other names found for same concept]
- **Feature file:** [links to Gherkin scenario that covers this]
```

If a term is discovered by archaeology → goes to `glossary.md`.
If forward team finds a naming discrepancy → updates glossary and notifies archaeology.

## The Learning Protocol

Both teams use `learning-protocol` skill to write to this directory.
The rule: *If I found X today, will the next agent need this? → Yes → Write it here.*

## Generating an Archaeology Project

```bash
cornerstone new --starter archaeology --name my-legacy-system
```

The generated project includes:
- Pre-configured archaeology skills (retro-engineer, cobol-analyst, software-archeologist)
- `docs/knowledge/KNOWLEDGE_BRIDGE.md` — full handoff protocol
- `output/handoff/` — ready for feature file export
- `context/run_context.md` — session state tracker
