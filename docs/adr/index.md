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
