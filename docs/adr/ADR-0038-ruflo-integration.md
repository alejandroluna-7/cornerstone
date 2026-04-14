# ADR-0038: Ruflo-Inspired Agentic Infrastructure Integration

**Status:** Accepted
**Date:** 2026-04-01

## Context

The current Cornerstone infrastructure relies on LLM calls for all code transformations and maintains limited local session memory. **Ruflo** (formerly Claude Flow, `ruvnet/ruflo`) is the leading open-source agent orchestration platform for Claude — 29k+ stars, 5,900+ commits — and introduces high-performance patterns that are directly applicable to Cornerstone's agentic CI model:

- **Agent Booster** — local WASM/AST-based transforms that skip LLM calls for trivial edits (e.g. var→const, add-types, format)
- **SPARC Methodology** — a 5-phase structured development workflow (Specification, Pseudocode, Architecture, Refinement, Completion)
- **Memory-First Pattern** — retrieve relevant patterns before starting; store learnings after completing
- **3-Tier Model Routing** — cost/latency-aware routing: trivial=no-LLM, simple=Haiku, complex=Sonnet/Opus
- **Swarm Anti-Drift** — hierarchical topology + raft consensus + checkpoint intervals to prevent multi-agent divergence
- **Concurrency Mandate** — all independent operations batched in one message (no unnecessary serialization)

## Decision

We integrate ruflo's architectural patterns into Cornerstone as **behavioral rules and skills**, without adopting the ruflo CLI or its TypeScript infrastructure.

### Artifacts Produced

| Artifact | Location | Ruflo Concept |
|----------|----------|---------------|
| SPARC Methodology skill | `.agents/skills/software/sparc/SKILL.md` | SPARC workflow |
| Swarm Anti-Drift skill | `.agents/skills/core/swarm-anti-drift/SKILL.md` | Swarm anti-drift + 3-tier routing |
| Universal runtime rules | `AGENTS.md §3a` | Memory-first, 3-tier routing, concurrency mandate, anti-drift |

### What We Adopt

1. **SPARC Methodology** as the preferred workflow for complex tasks (≥3 files, unclear requirements, architectural changes). Integrates with Cornerstone's existing ADR-first mandate: Architecture phase = ADR.

2. **Memory-First Pattern** as a universal rule: all agents MUST `retrieve_memory` before starting and `store_memory` after completing significant tasks. Strengthens the existing `learning-protocol` skill.

3. **3-Tier Model Routing** as a cost-optimization guideline. Tier 1 (no LLM) aligns with the existing `agent_booster` concept in the Orchestrator skill.

4. **Swarm Anti-Drift** contract: hierarchical topology, raft-style consensus (Reviewer veto), checkpoint every 10 sub-tasks, max 6 concurrent agents.

5. **Concurrency Mandate**: one message = all related independent operations.

### What We Do NOT Adopt

- The `claude-flow` / `ruflo` CLI (TypeScript/npm; Cornerstone is Python)
- HNSW/AgentDB infrastructure (too heavy a dependency for this stage)
- Codex/OpenAI dual-mode (Cornerstone is Claude-centric)
- The 100+ ruflo-specific agent YAML files (use our composable skill system instead)

## Consequences

**Positive:**
- Reduced LLM API costs: trivial tasks skip the model entirely (Tier 1).
- Fewer architectural drift incidents in multi-agent sessions.
- SPARC provides a repeatable, auditable path from requirements to merged PR.
- Memory-first pattern makes the knowledge base compound over time.

**Neutral:**
- New skill files added to the shared agent repo (composable via `cornerstone sync`).
- AGENTS.md grows by ~30 lines of universal rules.

**Negative:**
- Agents must learn to check tier routing before spawning — slight overhead on simple tasks.
- SPARC is overhead for genuinely trivial tasks (mitigated by clear "when to skip" criteria).

## References
- Ruflo source: https://github.com/ruvnet/ruflo
- ADR-0029: Composable Capability Agents Repo
- ADR-0019: Swarm E2E Evaluations
