# ADR-0072: Fix Architectural Inconsistencies and Generalize Branding (Community Edition)

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-14 |
| **Author** | Gemini CLI |
| **Supersedes** | N/A |

## 1. Context

During the documentation and architectural review of Cornerstone v1.x (Community Edition), several inconsistencies were identified between the codebase, the proposed architecture diagrams, and the documentation. These include:
- Duplicate ADR numbers (ADR-0056).
- Incorrect CLI command examples in diagrams (e.g., `cornerstone new archeologist` vs `archaeology`).
- Specification drift regarding default LLM providers (Claude vs Gemini).
- Private branding ("DeAcero") leaking into community-edition skill names.
- Ambiguous Gitflow help text.

## 2. Decision

We will apply the following fixes to ensure a stable and consistent community edition:

1.  **Renumber Duplicate ADR:** ADR-0056 (Integrate RTK and Archaeology Caching) is renumbered to **ADR-0071**. The original ADR-0056 (Upgrade non-interactive flag) remains.
2.  **Correct CLI Examples:** Update `bootstrap.mermaid` to use `cornerstone new --starter archaeology --name <name>` and explicitly show the `.cornerstone` file lifecycle.
3.  **Align LLM Defaults:** Set **Gemini** as the default LLM provider in `eval_gate.py` and architecture diagrams, reflecting project reality and budget constraints.
4.  **Cite Extensions:** Update `doctor.py` to cite both ADR-0033 and its extension ADR-0044.
5.  **Refine Gitflow Docs:** Update `cli.py` to clarify that `flow` commands are a wrapper for the strategy defined in ADR-0036.
6.  **Generalize Skills:** Rename the `deacero-design` skill to `brand-design` in `AGENTS.md` (filesystem rename pending manual action).
7.  **Generic ADR Titles:** Update ADR-0063 to "MCP Registration Protocol (Community Edition)".

## 3. Consequences

- The architecture diagrams will be accurately grounded in the implementation.
- New agents and contributors will have a clearer, more consistent understanding of the system.
- The community edition is now free of private branding in its core skill set.
- ADR numbering integrity is restored.
