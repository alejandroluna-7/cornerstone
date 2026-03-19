# Findings Ledger — {{ cookiecutter.project_name }}

**Append only. Do not edit existing entries.**
Use sequential IDs: F-001, F-002, … (zero-padded to three digits).

Flow: findings here → confirmed facts in `context/run_context.md` → canonical docs in `knowledge/` → ADR in `{{ cookiecutter.adr_path }}/` when a decision is required.

---

## F-001 — [Replace with short title of first finding]

- **Date**: YYYY-MM-DD
- **Agent**: [agent name or session ID]
- **Source**: [file path, SQL procedure name, table, binary, etc.]
- **Finding**: [What was discovered — be specific, no placeholders]
- **Impact**: [How this affects architecture, re-implementation scope, or understanding]
- **Next step**: [Follow-up action, experiment to run, or ADR to open — or "none"]

---
