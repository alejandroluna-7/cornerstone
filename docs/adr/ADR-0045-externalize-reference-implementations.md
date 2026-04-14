# ADR-0045: Externalize Reference Implementations via Git Submodules

**Date:** 2026-04-14
**Status:** Accepted
**Deciders:** Technical Leader, Gemini CLI
**Supersedes:** ADR-0023 (`services/` as Cornerstone Archetype Reference Implementations)

---

## Context

ADR-0023 established that reference implementations for the Cornerstone template archetypes (such as `services/observability/` and `services/graph-service/`) should be kept directly within the main Cornerstone repository. The intent was to ensure the template stubs and real code stayed in sync and were covered by the same lint gates.

However, as the repository has grown, maintaining full microservices within the CLI and template repository has cluttered the codebase. The architectural direction has shifted to keep the Cornerstone repository strictly clean and focused exclusively on the framework code and templates.

## Decision

We will externalize reference implementations to their own standalone repositories (e.g., `deagentic/cornerstone-observability`) and include them in the Cornerstone repository as Git Submodules.

This officially overrides the decision made in ADR-0023.

### Workflow
- Existing services like `services/observability` will be removed from the main repository's history and linked as a submodule pointing to `https://github.com/deagentic/cornerstone-observability`.
- Linting configurations in `pyproject.toml` for the main repository will be updated to reflect this boundary (e.g., ignoring submodules for direct CI linting, relying on the service's own repository CI).

## Consequences

### Positive
- **Clean Root Repository:** The main repository is solely focused on the CLI, runtime, and scaffolding templates.
- **Decoupled Releases:** Services can evolve, deploy, and version independently of the CLI package.
- **Clear Boundaries:** Agents and developers clearly see the boundary between the template generator and the instantiated examples.

### Negative / Risks
- **Submodule Drift:** Reintroduces the complexity of managing git submodules (e.g., remembering to run `git pull --recurse-submodules`).
- **Syncing Effort:** Ensuring the builder stubs match the standalone implementations now requires cross-repository coordination.
