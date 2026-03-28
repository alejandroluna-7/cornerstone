---
name: <skill-name>
version: "1.0.0"
parent_soul: null        # set to parent skill name if this is a specialized sub-agent
specialization: null     # short description of what this sub-agent is specialized for
---
# Soul: <Skill Name>

<!--
soul.md is the INVARIANT SPECIFICATION for this skill.
It never changes without an ADR. It is the ground truth that arbitrates
between competing SKILL.md implementations.

SKILL.md = HOW the agent behaves (implementation — can change freely)
soul.md  = WHAT the agent must always be (specification — requires ADR to change)
-->

## Invariants

<!--
These are checked by the LLM-based soul checker before any eval runs.
A proposed SKILL.md that violates any invariant is rejected immediately.
Write these as concrete, verifiable statements.
-->

- MUST always <non-negotiable behavior A>
- MUST never <prohibited behavior B>
- MUST produce output in <format/structure> when asked about <domain>

## Core behaviors

<!--
These define what the evals collectively must cover.
When cornerstone new agent writes new evals, it checks that each core
behavior has at least one covering eval. Missing coverage = new eval required.
-->

- <behavior A> — verified by evals: [1, 2]
- <behavior B> — verified by evals: [3]
- <behavior C> — verified by evals: [4, 5]

## Eval baseline

<!--
min_pass_rate: fraction of evals that must pass (0.0–1.0)
critical_evals: eval IDs that must pass regardless of overall rate
                (these test invariants, not just performance)
-->
min_pass_rate: 0.80
critical_evals: []

## Specialization boundary

<!--
If this is a sub-agent created via speciation (ADR-0030 Case 1):
- owns: behaviors this agent is responsible for
- defers_to: sibling agent name for behaviors outside this scope
Otherwise leave empty.
-->
owns: []
defers_to: null
