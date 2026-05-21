# ADR-0099: Remove Markdown (.md) Exemption from ADR Mandate

**Status:** Accepted
**Deciders:** DeAcero Platform Team
**Date:** 2026-05-21

---

## Context and Problem Statement

In the Cornerstone ecosystem, agent specifications, core prompt instructions (`AGENTS.md`), and capability files are written in Markdown (`.md`). These documents are not just documentation; they serve as structural definitions, supreme directives, and prompt infrastructure that dictate how agentic runtime nodes coordinate and act.

Previously, `adr_gate.py` unconditionally exempted all `.md` files from the Architecture Decision Record (ADR) requirement to avoid blocking documentation edits. However, this allowed significant architectural changes to agent directives and prompts to bypass the ADR mandate. Because these files are critical infrastructure, updates to them must be governed with the same architectural rigor as Python source code or CI pipelines.

---

## Decision

1. Remove the unconditional `.md` file exemption from `tools/adr_gate.py`.
2. Add `.md` to the set of required extensions `_ADR_REQUIRED_EXTENSIONS` so that modifying Markdown files triggers the ADR gate.
3. Keep the safety exemption for any files under `docs/adr/` (the ADR records themselves) to ensure that creating or editing ADR Markdown files does not block itself.
4. Keep standard exemption patterns (such as files containing `/tests/` or cookiecutter template placeholders like `{{cookiecutter.`) so that testing and template building do not block developers unnecessarily.
5. Apply these same policy changes to the `adr_gate.py` starter template under `cornerstone/data/starters/common/{{cookiecutter.project_slug}}/tools/adr_gate.py` to ensure consistency in generated downstream repositories.

---

## Consequences

- Modifying agentic infrastructure documents (like `AGENTS.md` or skill definition sheets) will now require a pending/staged ADR or the explicit use of `[skip-adr]` in the commit message/diff for trivial edits.
- Technical documentation under `docs/adr/` can be authored, registered, and modified freely without blocking itself, preserving the bootstrap/resolve loop.
- Starters will inherit the same high-security architectural guardrails, ensuring that downstream enterprise development teams also benefit from strict prompt-engineering governance.
