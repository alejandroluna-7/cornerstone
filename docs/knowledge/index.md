# DeAcero Knowledge Base

Welcome to the central Knowledge Base.

This directory contains deep-dive explanations, architectural rationale, and
internal mechanisms documented by the `technical-writer` agents.  It answers
the **"Why"** and **"How"** behind the implementation of Cornerstone tools and
structures — information that is not derivable from the code alone.

---

## Cornerstone Tooling

| Article | Summary |
|---------|---------|
| [Cornerstone CLI — `status` Command](cornerstone-cli-status-command.md) | How the four health checks work, why each one exists, and how to add new checks. |
| [Atomic Commit Gate](atomic-commit-gate.md) | Rule-by-rule rationale for the `commit-msg` hook, including why `[skip-atomic]` is audited. |
| [Hexagonal Architecture Stub Generator](hexagonal-architecture-stub-generator.md) | Spec-first workflow, layer responsibilities, `Protocol` vs ABC, and idempotency design. |
| [Collaboration Mandate Injection](collaboration-mandate-injection.md) | Why a script is needed instead of a template, the insertion strategy, and how to update the mandate. |
| [Agentic Skill Evolution](agentic-skill-evolution.md) | How `soul.md`, the eval gate, and the speciation model keep skills growing without regressions. Covers `cornerstone new agent` and `cornerstone sync`. |
| [TDD+BDD Pipeline](tdd-bdd-pipeline.md) | How the tech-lead, tdd-developer, bdd-writer, code-reviewer, and qa-validator skills work together as a team. The invariants, the handoff points, and how to block a merge. |
| [Knowledge Bridge Protocol](knowledge-bridge-protocol.md) | How the archaeology team hands off BDD specs and domain knowledge to the forward-TDD team. The shared glossary format, handoff ceremony, and discrepancy feedback loop. |

---

## Domain Knowledge

| Article | Summary |
|---------|---------|
| [SQL Stored Procedure Naming Convention](sql-stored-procedure-naming-convention.md) | Internal standards for naming stored procedures in DeAcero's databases. |
| [Windows Developer Guide](windows-developer-guide.md) | Resolving ExecutionPolicy, CRLF, and Git hooks on Windows OS. |
| [Learning Log](learning_log.md) | Running log of non-obvious lessons learned by agents operating in this repository. |

---

*This index is maintained by the `technical-writer` agent.  When adding a new
knowledge article, add a row to the appropriate table above.*
