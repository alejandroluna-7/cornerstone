# ADR-0032: ADR management workflow tool

**Status:** accepted
**Deciders:** Gemini CLI, DeAcero Agentic Team
**Date:** 2026-03-29
**Technical Story:** Implement a tool-driven ADR workflow to complement agentic authorship.

---

## Context and Problem Statement

ADR authorship in Cornerstone was primarily driven by agents using the `adr-writer` skill. However, humans and agents alike benefit from a structured tool that handles the boilerplate of creating, listing, and linking ADRs. How can we provide a unified, tool-enforced workflow for Architecture Decision Records?

---

## Decision Drivers

- Standardize ADR format (MADR).
- Automate sequential numbering.
- Simplify cross-referencing (superseding).
- Ensure `index.md` remains in sync with the file system.

---

## Considered Options

- Continue relying solely on the `adr-writer` agent skill.
- Adopt an external tool like `adr-tools` or `log4brains`.
- Implement a native `adr` command within the `cornerstone` CLI.

---

## Decision Outcome

**Chosen option:** "Native cornerstone adr command", because it provides a zero-dependency, integrated experience that works seamlessly with the existing project structure and can be invoked by both humans and agents.

### Positive Consequences

- Unified workflow: `cornerstone adr new "Title"`.
- Guaranteed MADR compliance.
- Automated `index.md` management.
- Integration with `mkdocs.yml` navigation: `cornerstone adr refresh` automatically updates the site sidebar.
- Easier discovery of past decisions via `cornerstone adr list`.

### Negative Consequences

- Maintenance of custom logic instead of using an existing library (mitigated by keeping the implementation simple and standard-compliant).

---

## Pros and Cons of the Options

### Relying on agent skill

- Good, because no new code is needed.
- Bad, because it lacks a "source of truth" command for humans.

### External tool

- Good, because the tool is already feature-rich.
- Bad, because it introduces a new dependency and might require configuration that conflicts with Cornerstone's defaults.

### Native command

- Good, because it is tailored to Cornerstone's directory structure.
- Good, because it can be easily extended with agent-specific metadata if needed.

---

## Links

- [ADR Tooling Reference](https://adr.github.io/adr-tooling/)
