# Architecture Decision Records — Cornerstone

This index tracks all ADRs for the template itself (not for generated projects).

| ADR | Title | Status |
|-----|-------|--------|
| [ADR-0001](ADR-0001-observability-system.md) | Adopt a Central Telemetry Microservice for Cross-Team AI Agent Observability | accepted |
| [ADR-0002](ADR-0002-postgresql-jsonb-event-schema.md) | Use Single Events Table with JSONB Payload over Typed Per-Event Tables | accepted |
| [ADR-0003](ADR-0003-opt-in-telemetry-via-env-var.md) | Activate Telemetry via Environment Variable (Mandatory but Zero-Config) | accepted |
| [ADR-0004](ADR-0004-project-level-claude-settings.md) | Add Project-Level `.claude/settings.json` to Prevent Global Settings Corruption | accepted |
| [ADR-0005](ADR-0005-session-start-skill-sync.md) | Sync Agent Skills at Session Start via UserPromptSubmit Hook | accepted |
| [ADR-0006](ADR-0006-env-scaffold-and-secrets-at-generation-time.md) | Centralized `.env` Scaffold with Secrets Prompted at Generation Time | accepted |
| [ADR-0007](ADR-0007-owasp-cicd-security-posture.md) | OWASP CI/CD Security Posture for Cornerstone | accepted |
| [ADR-0008](ADR-0008-stitch-skills-replace-ux-expert.md) | Replace ux-expert with stitch-skills pipeline | accepted |
| [ADR-0009](ADR-0009-problem-intake-skill.md) | Add problem-intake skill for archaeology brief generation | accepted |
| [ADR-0010](ADR-0010-graph-service-centralized-mcp.md) | graph-service como MCP centralizado | accepted |
| [ADR-0011](ADR-0011-cornerstone-builder-spec-driven-pipeline.md) | cornerstone-builder — pipeline spec-driven con arquetipos | accepted |
| [ADR-0012](ADR-0012-characterization-tester-skill.md) | characterization-tester skill — Verificación de comportamiento legacy | accepted |
| [ADR-0013](ADR-0013-hexagonal-architecture-standard.md) | Hexagonal Architecture as Standard for cornerstone-builder Archetypes | accepted |
| [ADR-0014](ADR-0014-atomic-commit-policy.md) | One-Feature-per-Commit Policy Enforced via commit-msg Hook | accepted |
| [ADR-0015](ADR-0015-kubernetes-ecosystem-environments.md) | Adopt Kubernetes, Artifact Registry, and Automated Env Stages | accepted |
| [ADR-0016](ADR-0016-cornerstone-status-command.md) | Implement cornerstone status command | accepted |
| [ADR-0017](ADR-0017-root-pyproject-toml-dependency-management.md) | Root pyproject.toml for Dependency Management | accepted |
| [ADR-0018](ADR-0018-mkdocs-and-technical-writer.md) | MkDocs Material and Technical Writer Agent | accepted |
| [ADR-0019](ADR-0019-swarm-e2e-evaluations.md) | Swarm End-to-End Evaluations (Sandbox Benchmarking) | accepted |
| [ADR-0020](ADR-0020-agentic-semantic-versioning.md) | Agentic Semantic Versioning via commit-msg Hook | accepted |
| [ADR-0021](ADR-0021-skill-files-as-executable-prompt-logic.md) | Skill Files Are Executable Prompt Logic Subject to the ADR Gate | accepted |
| [ADR-0022](ADR-0022-cognitive-complexity-gate.md) | Cognitive Complexity Gate via Pre-commit and SonarQube | accepted |
| [ADR-0023](ADR-0023-services-as-reference-implementations.md) | `services/` as Cornerstone Archetype Reference Implementations | accepted |
| [ADR-0024](ADR-0024-cornerstone-starters-system.md) | Cornerstone Starters System — `cornerstone new --starter` | accepted |
| [ADR-0025](ADR-0025-cornerstone-pip-first-dual-mode-cli.md) | Cornerstone pip-first CLI — Dual-Mode Context-Aware Architecture | accepted |
| [ADR-0026](ADR-0026-cornerstone-cli-implementation-plan.md) | Cornerstone CLI — Implementation Plan and Contract Specifications | accepted |
| [ADR-0027](ADR-0027-sonarqube-self-hosted-quality-gate.md) | SonarQube Self-Hosted Quality Gate for Cornerstone CI/CD | accepted |
| [ADR-0028](ADR-0028-cornerstone-eval-command.md) | Cornerstone Evaluator Integration | accepted |
| [ADR-0029](ADR-0029-composable-capability-agents-repo.md) | Composable Capability Layers and the Shared Agents Repository | accepted |
| [ADR-0030](ADR-0030-agentic-skill-evolution.md) | Agentic Skill Evolution — soul.md, Eval-Gated Sync, and `cornerstone new agent` | accepted |
| [ADR-0031](ADR-0031-composable-capabilities-cli-migration.md) | Composable Capabilities Taxonomy and CLI Absorption | accepted |
