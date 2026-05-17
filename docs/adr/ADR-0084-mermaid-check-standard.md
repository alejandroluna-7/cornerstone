# ADR-0084 — Mermaid Syntax Check as Cornerstone Standard Gate

**Date:** 2026-05-14
**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz

---

## Context

`tools/check_mermaid.py` was introduced as a standalone script and integrated into Cornerstone's own CI pipeline (`ci.yml`, "Validate Mermaid Diagrams" step). It validates `.mermaid` standalone files for common syntax problems (literal `\n` in labels, backticks that break parsers) and optionally runs full validation via `@mermaid-js/mermaid-cli`.

Architecture diagrams are first-class documentation in Cornerstone projects, sitting alongside ADRs in `docs/`. As agents and developers generate `.mermaid` diagrams to capture system design decisions, broken diagrams create silent failures in rendered docs (MkDocs, GitHub, VS Code extensions).

The script existed only in the framework repo, not in generated projects. Copy-pasting it into each starter would violate the **DEDUPLICATION MANDATE** (AGENTS.md §7): "Reuse capabilities from the shared brain."

---

## Decision

Promote `check-mermaid` to a first-class CLI subcommand (`cornerstone check-mermaid`) following the existing gate pattern:

1. **Logic lives in `cornerstone/runtime/check_mermaid.py`** — a proper runtime module, not an inline script.
2. **`cornerstone/cli.py` exposes it** as `check-mermaid` with `files` (nargs=*) and `--full` arguments, consistent with other governance commands.
3. **All starter `ci.yml` templates** add a `cornerstone check-mermaid` step in their main quality/test job.
4. **All starter `.pre-commit-config.yaml` templates** add a local hook calling `cornerstone check-mermaid`.
5. **The `common` starter is excluded** — it is a shared tooling library, not a project archetype.

### Known limitation
The check only validates standalone `.mermaid` files. Mermaid diagrams embedded as code fences in Markdown (` ```mermaid `) are not validated. This is a deliberate scope boundary — Markdown-embedded Mermaid requires an HTML parser, and the majority of breakage comes from standalone diagram files committed to `docs/architecture/`. Embedded Mermaid may be addressed in a future ADR.

---

## Consequences

**Positive:**
- Every project generated with `cornerstone new` automatically gets Mermaid syntax validation in CI and as a pre-commit hook.
- Upgrading Cornerstone propagates the fix to all projects without any code change in the customer repository.
- No script duplication across starters.

**Negative:**
- Projects that generate no `.mermaid` files see a no-op pass (zero files found, exit 0). This is acceptable and mirrors the behaviour of other optional gates.
- Full validation (`--full`) requires `npx` and `@mermaid-js/mermaid-cli` at runtime; CI steps use the fast path (no `--full`) by default.
