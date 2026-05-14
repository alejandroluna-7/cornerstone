# Cornerstone Agentic CI Documentation

Welcome to the Cornerstone documentation site.

Whether you are a human developer or an autonomous AI agent, these guides will help you understand and operate the Cornerstone framework.

## User Guides

- [Getting Started](getting_started.md): Installation, scaffolding your first project, and the TDD+BDD development workflow.
- [CLI Reference](cli_reference.md): Detailed manual for both Factory and Runtime commands.
- [MCP Guide](mcp_guide.md): How to connect agents (like Claude Code) to the built-in Knowledge Server.

## Architecture

- [General Architecture](general_architecture.md): The 7 pillars, 5 core pipelines (including the TDD+BDD dream team), and the archaeology ↔ forward-TDD knowledge bridge.
- [ADR Index](adr/index.md): All 39 Architecture Decision Records governing the framework.

## Knowledge Base

- [TDD+BDD Pipeline](knowledge/tdd-bdd-pipeline.md): How the tech-lead, tdd-developer, qa-validator team works and what invariants they enforce.
- [Knowledge Bridge Protocol](knowledge/knowledge-bridge-protocol.md): How the archaeology team hands off BDD specs and domain knowledge to the forward-TDD team.
- [Agentic Skill Evolution](knowledge/agentic-skill-evolution.md): How skills grow, speciate, and are evaluated without regressions.
- [Full Knowledge Base](knowledge/index.md): All knowledge articles.

## Design System

- [DeAcero Design System](../.agents/skills/design/deacero-design/DESIGN.md): Machine-readable DESIGN.md contract (ADR-0062) — colors, typography, spacing, components. Source of truth for all DeAcero UI generation.

## Starters

| Starter | Purpose |
|---------|---------|
| `base` | General-purpose discovery and modernization |
| `cli` | Dual-mode CLI + MCP application (ADR-0025) |
| `mcp` | MCP-only server, hexagonal architecture |
| `api` | FastAPI + PostgreSQL microservice |
| `archaeology` | Legacy reverse-engineering → BDD specs → handoff to TDD team |

Use the top navigation bar to explore the Tool Index and the Agentic Philosophy.
