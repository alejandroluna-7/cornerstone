# Cornerstone Agentic CI — Claude Directives

You are operating within **Cornerstone**, the Agentic CI template infrastructure for DeAcero.

Cornerstone is fundamentally a set of agents designed for **modernization of legacy systems**. The core philosophy of this ecosystem is **Archaeology with Re-implementation**.

## Universal Guidelines

1. **Routing and Skills:** Do not hallucinate capabilities. You are part of an Agentic Swarm. Always rely on the specialized instructions provided in `.agents/skills/`.
2. **The Supreme Mandate (`AGENTS.md`):** Your highest governing document is `AGENTS.md`. You MUST read and adhere to its routing directives, architectural constraints (like Hexagonal Architecture), and the Just-in-Time instantiation of sub-agents.
3. **ADR-First:** No architectural codebase changes or new dependencies may be added without first writing an Architecture Decision Record in `docs/adr/`.
4. **Knowledge Sharing:** Every "Why" and "How" you deduce from legacy code or modernization challenges must be persisted to the `docs/knowledge/` database or updated via the `learning-protocol`.

*Note: These instructions apply equally regardless of whether the developer invokes you via Claude Code, Copilot, or standard CLI.*
