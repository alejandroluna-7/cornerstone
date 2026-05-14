# ADR-0073: Cornerstone v1.x Architecture Promotion and Component Consolidation

## Status

Proposed

## Context

The Cornerstone framework has reached a maturity level where its core architecture for version 1.x (Community Edition) is defined through a set of definitive diagrams in `proposed_architecture/`. These diagrams describe the system across five layers:
- L0: Identity & Onboarding
- L1: CLI Surface & Project Generation
- L2: Pipelines & Agent Workflows
- L3: Knowledge & Learning
- L4: Runtime Integration, Deployment & Observability

While the diagrams represent the "truth" of the intended system, several components and patterns are either partially implemented, inconsistently documented, or require formal promotion from the `proposed_architecture/` staging area to the official documentation.

## Decision

We will execute a comprehensive promotion and consolidation plan to align the codebase and documentation with the Cornerstone v1.x architecture. This involves modifications across the CLI, starters, services, and documentation.

### 1. Documentation Promotion
- Promote diagrams from `proposed_architecture/*.mermaid` to `docs/architecture/`.
- Re-sync `ARCHITECTURE.md` and `docs/general_architecture.md` with the new diagrams.
- Create `docs/governance_matrix.md` mapping gates to events, sources of truth, and bypasses.

### 2. Pattern & Implementation Formalization
- Introduce new ADRs for abstract patterns:
    - `agent_provider_pattern` (centralizing Claude/Gemini dispatch).
    - `kdb_pattern` (abstracting Knowledge Database).
    - `telemetry_receiver_pattern` (standardizing event ingestion).
- Create corresponding implementation diagrams for `keystone_kdb` and `observability_service`.
- Supersede ADR-0063 with a generic "MCP Catalog & Registration Protocol" ADR.

### 3. Starter Standardization (Factory Mode)
- Add a first-class `infra/` directory to all archetypes in `cornerstone/data/starters/`.
- Provide scaffolding for common IaC tools (Terraform, Pulumi, etc.) with placeholders.
- Update `post_gen_project.py` to ensure `infra/` matches the selected archetype.

### 4. Quality Gate & CI/CD Enhancements (Runtime Mode)
- **SonarQube Parity:** Update `.github/workflows/ci.yml` to run the SonarQube quality gate on PRs, catching issues before merge.
- **Public Safety:** Default-on the public-safety scan in `cornerstone init` and document the requirement for `pre-commit install`.
- **Atomic Commits:** Enforce the atomic commit policy via `tools/check_atomic_commit.py` in the main CI pipeline.
- **Roundtrip Testing:** Ensure the `J_RT` job in CI exhaustively tests all starters against the governance gates.

### 5. Telemetry & Observability
- Codify "retag, don't rebuild" in a new ADR to ensure image immutability during promotion.
- Update `.telemetry/otel.py` to enable OTLP export by default when `AGENTIC_TELEMETRY_URL` is set in "org" mode.
- Implement a scheduled CI job for automatic back-merge from `main` to `staging`.

### 6. Executable Architecture (Cornerstone Doctor)
- Update `cornerstone doctor` to verify architectural invariants described in the diagrams:
    - Presence of `.cornerstone` marker and correct configuration.
    - Integrity of `.mcp.json`.
    - Presence of mandatory directories (e.g., `infra/` for services).
    - Connectivity to observability endpoints if configured.

## Consequences

- **Alignment:** Code, diagrams, and documentation will provide a unified view of the system.
- **Maintainability:** Standardized structures (like `infra/`) and automated checks (`doctor`) will reduce drift.
- **Developer Experience:** Clearer governance and automated back-merges will simplify the developer workflow.
- **Complexity:** Adding more checks to `doctor` and CI increases the initial setup cost but pays off in long-term stability.
