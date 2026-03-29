# ADR-0031: Composable Capabilities Taxonomy and CLI Absorption

- **Status:** Accepted
- **Date:** 2026-03-29
- **Deciders:** DeAcero Agentic Team

---

## Context

Cornerstone's agent skills were previously monolithic and hardcoded within the repository. ADR-0029 proposed a shared agents repository and a composable taxonomy. Additionally, ADR-0025 and ADR-0026 outlined the migration of legacy CI tools (scripts in `tools/`) into native CLI commands.

## Decision

We have implemented the following architectural changes:

1.  **Shared Agents Repository:** Created `deagentic/cornerstone-agents` to house all skills, categorized by domains (`archaeology`, `server`, `frontend`, `hardware`, `pipeline`, `cli`) and a `common` layer.
2.  **Sparse-Checkout Sync:** The `cornerstone sync` command now performs a `git sparse-checkout` against the remote agents repository based on the `capabilities` declared in the project's `.cornerstone` marker.
3.  **CLI Absorption (Phase 5):** The legacy scripts `check_adr_gate.py`, `check_atomic_commit.py`, and `emit_ci_event.py` have been absorbed into the native `cornerstone` CLI as `adr-gate`, `check-commit`, and `emit-event` subcommands.
4.  **Hierarchical Routing:** The `AGENTS.md` file now serves as a dynamic router that loads capability-specific instructions from `.agents/AGENTS.<capability>.md`.
5.  **Dual-Mode Starter:** A new `cli` starter archetype has been added to support projects that require both a CLI interface and an MCP server.

## Consequences

- **Cleaner Context:** Agents now load only the skills and documentation relevant to the current working directory, significantly reducing token consumption and noise.
- **Improved Maintainability:** CI logic is now part of the versioned Python package rather than redundant scripts in project templates.
- **External Skill Lifecycle:** Skills can evolve independently of the core Cornerstone framework.
- **Internet Dependency:** Running `cornerstone sync` requires access to GitHub (cached in `.agents/_repo` for subsequent runs).
