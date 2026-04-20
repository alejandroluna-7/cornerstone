# Agentic Skill Evolution

> **ADR reference:** ADR-0030
> **Related:** ADR-0029 (composable capability layers), ADR-0021 (skills as executable prompt logic)

---

## The Problem

Skills (`SKILL.md` files) improve over time. A team might make `bdd-writer` 50% faster by rewriting its protocol. That improvement should propagate to every other team immediately via `cornerstone sync`.

But propagation without a quality gate is dangerous. A bad change to `bdd-writer` would silently degrade every project that syncs it. The `SKILL.md` conflates *what the skill fundamentally is* (specification) with *how it behaves* (implementation). Without a ground truth, there is no principled way to arbitrate between two competing versions.

Three observations drive ADR-0030:

1. **Evals are incomplete specifications.** Testing only against existing evals rejects a genuinely better skill that targets new behaviors the old evals don't measure.
2. **The soul is the invariant.** Some properties must never change — `adr-writer` must always write an ADR before recommending code changes. These can't be tested via output evals; they are architectural invariants.
3. **Skill authorship should be agentic.** Writing good `SKILL.md` files and evals is itself a skill — one an LLM performs better and faster than a human given the right context.

---

## Three Artifacts Per Skill

Every skill in `cornerstone-agents` has three files:

```
.agents/skills/<skill-name>/
├── SKILL.md      ← HOW the agent behaves (implementation — can change freely)
├── soul.md       ← WHAT the agent must always be (specification — requires ADR to change)
└── evals/
    └── evals.json ← test cases that prove the skill works
```

### `soul.md` — the invariant specification

```markdown
---
name: bdd-writer
version: "1.0.0"
---
## Invariants
- MUST always produce a `.feature` file, never inline Gherkin in prose
- MUST include at least one Scenario per core user story
- MUST NOT write implementation details into step names

## Core behaviors
- Writes BDD feature files from a problem statement — verified by evals: [1, 2]
- Identifies missing scenarios and proposes them — verified by evals: [3]

## Eval baseline
min_pass_rate: 0.80
critical_evals: [1]   # this eval tests the core invariant
```

`soul.md` never changes without an ADR. It is the ground truth that arbitrates between competing `SKILL.md` versions. The soul invariant check is LLM-based — it requires semantic understanding, not regex matching.

### `evals/evals.json` — the behavioral contract

Each eval entry specifies a prompt, expected output, and a set of assertions:

```json
{
  "skill_name": "bdd-writer",
  "evals": [
    {
      "id": 1,
      "prompt": "Write BDD scenarios for a user login feature",
      "expected_output": "A login.feature file with at least 3 scenarios",
      "assertions": [
        { "text": "Feature file produced with .feature extension", "passed": null },
        { "text": "Happy path scenario present", "passed": null },
        { "text": "Error scenario (wrong password) present", "passed": null }
      ]
    }
  ]
}
```

Eval IDs are stable — `critical_evals: [1]` in `soul.md` references eval #1 permanently. New evals are appended, never renumbered.

---

## The Eval Gate — Three Outcomes

When `cornerstone sync` detects a changed `SKILL.md`, `eval_gate.py` runs before any overwrite:

```
1. Soul invariant check
   → Violation: REJECT immediately, keep old skill

2. LLM-as-judge scoring (old skill vs new skill on all existing evals)
   → Each eval scored 0.0–1.0: how well would an agent following this SKILL.md perform?

3. Compare scores:
   → New wins all evals AND passes min_pass_rate AND critical evals: ACCEPT
   → New fails critical evals or falls below min_pass_rate: REJECT
   → Old wins some evals AND new introduces uncovered behaviors: SPECIATE
```

### Outcome table

| Condition | Action |
|---|---|
| New skill scores ≥ old on all evals | **ACCEPT** — overwrite local skill |
| Soul invariant violated | **REJECT** — keep old, log violations |
| New below `min_pass_rate` | **REJECT** — keep old |
| Critical eval score < 0.5 | **REJECT** — keep old |
| Old wins some evals, new has new behaviors | **SPECIATE** — create two sub-agents |

### REJECT: old skill is restored

When the gate rejects a new version, `cornerstone sync` restores the previous `SKILL.md` byte-for-byte. The sync operation succeeds (exit 0) but the skill remains at its proven version. A warning is printed:

```
[sync] restoring   : bdd-writer/SKILL.md (gate rejected new version)
```

---

## Speciation — the Key Innovation

The most important case is **speciation**: old wins existing evals but new introduces behaviors not covered by those evals.

**The wrong response** would be to pick a winner. Neither version is "better" — they are specialized for different things.

**The right response** is to create two focused sub-agents, each expert at what its evals prove:

```
bdd-writer          ← original (evals A, B, C) — hardened for existing behaviors
bdd-writer-extended ← new behaviors (evals A, B, D) — hardened for new behaviors
```

The `cornerstone new agent --evolve` command handles this automatically:

1. Identifies which evals the old version owns (A, B, C) and which the new version introduces (D)
2. Checks that both sub-agents still satisfy `soul.md` invariants
3. Writes a `SKILL.md` for each sub-agent, each stripped to its domain
4. Writes specialized evals: old gets A+B+C hardened; new gets D + regression evals for A+B

This is the **speciation model**: skills diverge into specialists rather than one generalist degrading over time. The capability `AGENTS.md` routes to the right sub-agent based on context signals.

---

## `cornerstone new agent` — Agentic Skill Authorship

This CLI command uses an LLM to create or evolve a skill. It is not a template scaffold — the LLM is the author.

### Three modes

```bash
# Create a new skill from scratch
cornerstone new agent <skill-name>

# Propose an evolution — LLM decides accept/reject/speciate
cornerstone new agent <skill-name> --evolve /path/to/proposed-SKILL.md

# Generate evals only (called internally by the sync gate)
cornerstone new agent <skill-name> --eval-only
```

### What the LLM receives

```
soul.md          ← invariants and core behaviors (mandatory)
SKILL.md (old)   ← current implementation (if evolving)
SKILL.md (new)   ← proposed implementation (if --evolve)
evals.json       ← existing test cases
```

### What the LLM produces (create mode)

```json
{
  "outcome": "created",
  "skill_md": "# my-skill\n...",
  "soul_md": "---\nname: my-skill\n...",
  "evals_json": { "skill_name": "my-skill", "evals": [...] },
  "notes": "Created with 3 evals covering core behaviors"
}
```

### What the LLM produces (evolve mode)

```json
{
  "outcome": "accept",
  "soul_violations": [],
  "uncovered_behaviors": [],
  "new_evals_json": { "evals": [{ "id": 4, "prompt": "..." }] },
  "recommendation": "New skill improves response format without losing coverage"
}
```

Or for speciation:

```json
{
  "outcome": "speciate",
  "specialized_old_skill_md": "# bdd-writer\n...",
  "specialized_old_name": "bdd-writer",
  "specialized_new_skill_md": "# bdd-writer-extended\n...",
  "specialized_new_name": "bdd-writer-extended",
  "new_evals_json": { "evals": [...] },
  "recommendation": "New skill introduces COBOL analysis; old skill owns existing BDD behaviors"
}
```

---

## Provider Configuration

By default, `cornerstone new agent` uses the `claude` CLI subprocess (dogfooding). This can be changed:

```bash
# Use Gemini instead
CORNERSTONE_AGENT_PROVIDER=gemini cornerstone new agent my-skill

# Override the model
CORNERSTONE_AGENT_MODEL=claude-haiku-4-5-20251001 cornerstone new agent my-skill
```

| Variable | Default | Options |
|---|---|---|
| `CORNERSTONE_AGENT_PROVIDER` | `claude` | `claude`, `gemini` |
| `CORNERSTONE_AGENT_MODEL` | `claude-opus-4-6` | Any valid model ID |
| `GOOGLE_API_KEY` | — | Required for Gemini |
| `ANTHROPIC_API_KEY` | — | Required for Claude |

---

## The Growth Loop

Skills grow continuously without human bottlenecks:

```
Team A improves bdd-writer
  → PR to cornerstone-agents
  → Merged (human review)
  → All teams sync automatically at next session start
  → eval gate accepts if new wins; rejects if it regresses; speciates if it diverges
  → Over time: a richer taxonomy of specialists, each proven by evals
```

The eval gate means a bad PR cannot degrade a skill that other teams depend on. The speciation model means a diverging skill doesn't force a choice — both behaviors are preserved in focused sub-agents.

This closes the loop: `cornerstone new agent` generates the evals that gate its own future evolution.
