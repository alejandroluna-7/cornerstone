# ADR-0030: Agentic Skill Evolution — soul.md, Eval-Gated Sync, and `cornerstone new agent`

- **Status:** Accepted
- **Date:** 2026-03-28
- **Deciders:** DeAcero Agentic Team

---

## Context

ADR-0029 established `cornerstone sync` as the mechanism for pulling agent skills
from `deagentic/cornerstone-agents`. Skills now propagate to all projects on
every session start.

This creates a new problem: **how do we know a new version of a skill is actually
better than the old one?**

Without a quality gate, merging a degraded `bdd-writer` to `main` silently
makes every project worse at BDD. The 50% token saving scenario works in both
directions — a bad change also propagates immediately.

Additionally, the current skill lifecycle has no formal notion of *what a skill
fundamentally is*. The `SKILL.md` conflates specification (what must be true)
with implementation (how to achieve it). When two versions of a skill diverge,
there is no ground truth to arbitrate between them.

Three observations drive this ADR:

1. **Evals are incomplete specifications.** If you only test against existing
   evals, you will reject a genuinely better agent that targets new behaviors
   the old evals don't measure. This is the core tension.

2. **The soul is the invariant.** Some properties of a skill must never change
   regardless of implementation — `adr-writer` must always write an ADR before
   recommending code changes. These are not testable via output evals; they are
   architectural invariants.

3. **Skill authorship should itself be agentic.** Writing good `SKILL.md` files
   and comprehensive evals is a skill — one an LLM can perform better and faster
   than a human author, given the right context.

---

## Decision

### 1. `soul.md` — the invariant specification

Every skill gains a `soul.md` file alongside its `SKILL.md`:

```
.agents/skills/<skill-name>/
├── SKILL.md          ← implementation (how to behave)
├── soul.md           ← specification (what it must always be)
└── evals/
    └── evals.json
```

`soul.md` contains:

```markdown
---
name: <skill-name>
version: "1.0.0"
---
# Soul: <Skill Name>

## Invariants (checked before evals — violation = immediate rejection)
- <MUST always X>
- <MUST never Y>

## Core behaviors (what evals must collectively cover)
- <behavior A>
- <behavior B>

## Eval baseline
min_pass_rate: 0.80
critical_evals: [1, 3]   # eval IDs that must pass regardless of overall rate
```

**The soul never changes without an ADR.** It is the ground truth that arbitrates
between competing SKILL.md versions. A PR to `cornerstone-agents` that modifies
`soul.md` requires an accompanying ADR.

### 2. Eval-gated sync — three outcomes

When `cornerstone sync` pulls a new version of a skill, it runs the eval gate
before overwriting the local copy:

```
For each skill with changed SKILL.md:
  1. Check soul invariants on new version (LLM-based check)
     → Violation: REJECT immediately, keep old, log warning
  2. Run existing evals on old version → baseline scores
  3. Run existing evals on new version → new scores
  4. Compare:
     → New ≥ Old on all evals: ACCEPT (copy to .agents/skills/)
     → Old > New on some evals: check if new introduces new behaviors
         → New behaviors not covered by existing evals:
             invoke `cornerstone new agent --eval-only <skill>`
             to generate covering evals, then re-run comparison
         → No new behaviors: REJECT, keep old, log suggestion to review PR
```

**Outcome table:**

| Old vs New (existing evals) | New behaviors present | Action |
|---|---|---|
| New wins all existing | — | Accept — replace old |
| Old wins, no new behaviors | — | Reject — keep old |
| Old wins existing, new has new behaviors | Yes | **Speciate — create two sub-agents** |
| Soul violation | — | Reject immediately |

**Case 1 in depth — Speciation, not replacement:**

When old wins on existing evals but new introduces behaviors not covered by
those evals, neither version is "better" — they are *specialized for different
things*. The correct response is not to pick a winner but to **create two
focused sub-agents**, each expert at what its evals prove:

```
bdd-writer          ← original (evals: A, B, C)  — kept as-is
bdd-writer-extended ← new behaviors  (evals: A, B, D)  — created by cornerstone new agent
```

`cornerstone new agent` receives:
- `soul.md` — the shared invariants both must satisfy
- old `SKILL.md` + evals A, B, C → produces refined `bdd-writer` SKILL.md
  optimized specifically for behaviors A, B, C
- new `SKILL.md` + evals A, B, D → produces `bdd-writer-extended` SKILL.md
  optimized specifically for behaviors A, B, D

The agent creator:
1. Identifies which evals the old version owns (A, B, C) and which the new
   version introduces (D)
2. Writes a `soul.md` check — both sub-agents must still satisfy invariants
3. Produces two SKILL.md files, each stripped of responsibility for the other's
   behaviors — smaller context, sharper focus
4. Produces specialized evals for each: old gets A+B+C hardened, new gets D+
   regression evals for A+B to prove it doesn't regress common ground
5. Registers both in the capability layer's routing rules

This is a **speciation model**: skills diverge into specialists rather than one
generalist degrading over time. The capability AGENTS.md routes to the right
sub-agent based on context signals. Over time, the taxonomy grows richer.

### 3. `cornerstone new agent` — the agentic skill creator

A new CLI command that uses an LLM (Claude or Gemini, configurable) to create
or evolve a skill. This is not a template scaffold — it is an **agentic workflow**
where the LLM is the author.

```bash
# Create a new skill from scratch
cornerstone new agent <skill-name>

# Evolve an existing skill (A/B scenario: generate new evals for new version)
cornerstone new agent <skill-name> --evolve --proposed PATH/TO/new_SKILL.md

# Generate evals only (called internally by eval-gated sync)
cornerstone new agent <skill-name> --eval-only
```

**The workflow:**

```
Input context assembled:
  soul.md          ← invariants and core behaviors (mandatory)
  SKILL.md (old)   ← current implementation (if evolving)
  SKILL.md (new)   ← proposed implementation (if --evolve)
  evals.json       ← existing test cases

LLM agent receives context + system prompt:
  "You are an agent designer. Given the soul specification and the
   proposed skill, your job is to:
   1. Identify behaviors in the proposed skill not covered by existing evals
   2. Write new evals that cover those behaviors
   3. Check soul invariants: flag any violation
   4. If --evolve: produce a recommendation (accept / reject / merge)
   5. If creating from scratch: produce full SKILL.md + evals"

Output:
  new_evals.json   ← appended to evals/evals.json
  recommendation   ← accept | reject | merge | new_skill_path
  soul_violations  ← list of violations found (empty = clean)
```

**The LLM invocation** uses the `claude` CLI subprocess (dogfooding) or the
`anthropic` / `google-genai` SDK depending on `CORNERSTONE_AGENT_PROVIDER`
env var (`claude` | `gemini`, default: `claude`).

```bash
# Internally, for Claude:
claude -p "$(cat .cornerstone-agent-prompt.md)" \
       --output-format json \
       --model claude-opus-4-6
```

### 4. `soul.md` check is LLM-based

Soul invariant checking cannot be done with regex or AST — it requires semantic
understanding. The eval gate calls the LLM with:

```
Given this soul.md:
  <invariants>

And this proposed SKILL.md:
  <new content>

Does the proposed skill satisfy all invariants?
Return JSON: {"satisfied": bool, "violations": [{"invariant": str, "reason": str}]}
```

This is fast (single LLM call, small context) and cached by SKILL.md hash.

### 5. Directory structure in `cornerstone-agents`

```
capabilities/<name>/
├── SKILL.md
├── soul.md          ← NEW
└── evals/
    └── evals.json
```

The `cornerstone sync` sparse checkout already pulls the whole capability
directory, so `soul.md` arrives automatically with the skill.

### 6. `cornerstone new agent` is also used for dogfooding Cornerstone itself

When Cornerstone developers improve a skill in the CLI repo's bundled agents,
they run `cornerstone new agent <skill> --evolve` before pushing. The command
verifies the new skill, writes new evals if needed, and produces a PR-ready diff.
This closes the loop: Cornerstone uses its own agent-creation tooling to maintain
its own agents.

---

## Considered Alternatives

### A. Static eval runner only (no LLM in the gate)
Run evals mechanically: compare pass rates, higher wins.

**Rejected because:** Cannot detect new behaviors not covered by existing evals.
A skill that improves COBOL analysis by 40% but has no COBOL evals would be
incorrectly rejected if it slightly changes the format of existing outputs.

### B. Human review gate (PR approval required)
All skill changes require a human reviewer to approve.

**Rejected because:** Defeats the continuous growth model. A 50% token saving
would sit in a review queue instead of propagating immediately.

### C. `soul.md` as a test suite (pytest-style)
Express invariants as executable assertions, not prose.

**Partially adopted:** `critical_evals` in `soul.md` points to specific eval IDs
that must pass (executable invariants). Prose invariants are checked by LLM
(semantic invariants). Hybrid approach.

---

## Consequences

### Positive
- **Bad changes can't propagate.** Soul invariant violations are caught before
  any skill file is overwritten.
- **Good changes propagate immediately.** New wins on all existing evals → no
  human in the loop.
- **Evals grow with the skills.** `cornerstone new agent` generates new evals
  for new behaviors, so the test suite always reflects what the skill actually does.
- **Skill authorship is itself a skill.** The agent creator can produce better,
  more consistent `SKILL.md` files than ad-hoc human authorship.
- **Dogfooding.** Cornerstone uses `cornerstone new agent` to maintain its own
  agents, proving the tool works on real skills.

### Negative / Risks
- **LLM in the CI hot path.** Eval-gated sync calls an LLM for soul checking
  and potentially for eval generation. This adds latency (5-15s per skill with
  changes) and API cost. Mitigated by: caching by SKILL.md hash; only checking
  skills that actually changed in the sync.
- **LLM judge can be wrong.** The soul invariant checker might miss a violation
  or flag a false positive. Mitigated by: `critical_evals` as a deterministic
  backstop; human can always override by editing `.cornerstone-sync-overrides`.
- **`cornerstone new agent` requires API key.** Must set `ANTHROPIC_API_KEY` or
  `GOOGLE_API_KEY`. Projects without keys fall back to `--local` sync without
  eval gating. Graceful degradation.

---

## Implementation Plan

1. **`soul.md` template** — write a canonical template and add `soul.md` to all
   39 existing skills in `cornerstone-agents`.
2. **`cornerstone/runtime/eval_gate.py`** — eval runner + soul checker + outcome
   logic (Cases 1-3).
3. **`cornerstone/factory/agent_creator.py`** — agentic skill creator workflow,
   LLM invocation via `claude` subprocess or SDK.
4. **Wire `cornerstone new agent`** into CLI parser alongside `new --starter`.
5. **Update `cornerstone sync`** to call `eval_gate` for each changed skill.
6. **Add `soul.md` check to `cornerstone-agents` CI** — PRs that modify
   `SKILL.md` without a passing soul check are blocked.

---

## References

- ADR-0029: Composable capability layers and shared agents repo
- Learning Protocol: `.agents/skills/core/learning-protocol/SKILL.md`
- Eval structure: `evals/evals.json` (defined in learning-protocol § 2.2)
