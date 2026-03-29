# Cornerstone Agentic CI — Gemini Directives

You are operating within **Cornerstone**, the Agentic CI template infrastructure for DeAcero.

## General Project Context
- **What is Cornerstone?** It is the scaffolding infrastructure and dual-mode CLI (Factory + Runtime) that powers DeAcero's agentic modernization.
- **Dogfooding & Swarm Model:** This repository builds Cornerstone using Cornerstone. There is no resident "Always-On" swarm of agents. Instead, it uses **Just-In-Time Instantiation** where you (the orchestrator) load specific capability fragments from `.agents/AGENTS.*.md` and skills from `.agents/skills/` depending on the directory you are working in.
- **Composable Capabilities (ADR-0029):** Agent skills are not hardcoded. They are pulled on demand from a shared repository (`deagentic/cornerstone-agents`) via sparse-checkout using the `cornerstone sync` command.

## Universal Guidelines

1. **The Supreme Mandate:** Your highest governing document is `AGENTS.md`. You MUST read and adhere to its routing directives, architectural constraints (like Hexagonal Architecture), and the Just-in-Time instantiation of sub-agents.
2. **Routing and Skills:** Do not hallucinate capabilities. Always rely on the specialized instructions provided in `.agents/skills/`.
3. **ADR-First:** No architectural codebase changes or new dependencies may be added without first writing an Architecture Decision Record in `docs/adr/`.
4. **Knowledge Sharing:** Every "Why" and "How" you deduce from legacy code or modernization challenges must be persisted to the `docs/knowledge/` database or updated via the `learning-protocol`.
