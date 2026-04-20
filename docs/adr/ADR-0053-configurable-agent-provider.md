# ADR-0053: Configurable Agent Provider for Runtime Operations

**Status:** Accepted
**Date:** 2026-04-14

## Context

Cornerstone executes internal LLM operations such as the Eval Gate (`cornerstone sync`) and Agent Speciation (`cornerstone new agent --evolve`). Historically, these operations hardcoded the provider dispatch to Claude, with an environment variable override (`CORNERSTONE_AGENT_PROVIDER` and `CORNERSTONE_AGENT_MODEL`).

When users run out of tokens for a specific provider (e.g., Anthropic), or prefer to use alternative models (e.g., Gemini 2.0 Flash) for cost efficiency on internal operations, relying solely on environment variables is brittle and requires manual configuration on every shell session.

We need a persistent, project-level configuration mechanism to set the active LLM provider and model for Cornerstone's internal toolset operations.

## Decision

We will introduce provider configuration directly into the `.cornerstone` marker file (for runtime projects) and `starters.yml` (for the factory, though `agent_creator.py` currently operates globally).

1. **Project-Level Config (`.cornerstone`)**:
   ```json
   {
     "capabilities": ["common", "cli"],
     "agents_repo": "https://github.com/deagentic/cornerstone-agents",
     "agents_ref": "master",
     "agent_provider": "gemini",
     "agent_model": "gemini-2.0-flash"
   }
   ```

2. **Resolution Hierarchy**:
   When any internal Cornerstone command needs to invoke an LLM, it will resolve the provider in the following order:
   - Priority 1: Environment Variables (`CORNERSTONE_AGENT_PROVIDER`, `CORNERSTONE_AGENT_MODEL`) - allows ephemeral overrides.
   - Priority 2: Project Configuration (`.cornerstone` fields `agent_provider` and `agent_model`) - allows persistent team preferences.
   - Priority 3: Built-in Defaults (`claude` and `claude-opus-4-6`).

3. **Implementation**:
   A unified utility will be added to `cornerstone.context` (e.g., `get_llm_config()`) to walk up to `.cornerstone`, parse the settings, and apply the fallback logic. `eval_gate.py` and `agent_creator.py` will use this config instead of hardcoding the environment variable fallback.

## Consequences

- **Pros:** Teams can definitively switch a project to use Gemini (or Claude) without constantly setting environment variables. Improves the DX when switching LLMs due to quota exhaustion.
- **Cons:** Adds schema complexity to `.cornerstone`.

## Related
- ADR-0030: Agentic Skill Evolution (introduces speciation LLM calls)
- ADR-0028: Cornerstone Eval Command (introduces eval gate LLM calls)
