# ADR-0056: Integrate RTK and Archaeology Caching for Token Optimization

**Status:** accepted
**Deciders:** Agent, User
**Date:** 2026-04-20
**Technical Story:** Issues #68 and #65

---

## Context and Problem Statement
Agentic workflows in Cornerstone suffer from high token consumption due to verbose CLI outputs and redundant archaeology phases during project adoption. How can we reduce costs and improve execution speed without losing semantic accuracy?

---

## Decision Drivers
- High LLM costs (token usage).
- Redundant execution of project archaeology on every `adopt` call.
- Lack of data hygiene (secrets leaking into logs, binary data noise).

---

## Considered Options
1. **Direct Regex Filtering:** Hardcoded filters in the CLI (High maintenance).
2. **RTK Integration:** Using Rust Token Killer as a specialized high-performance proxy.
3. **Caching & Patterns:** Hashing project structures and reusing known architectural patterns.

---

## Decision Outcome
**Chosen option:** Combination of RTK and Archaeology Caching. 

RTK provides a standardized, high-performance way to filter CLI noise. Archaeology Caching ensures that we only run expensive analysis when the codebase has actually changed.

### Positive Consequences
- 60-90% reduction in CLI-driven token usage.
- Near-instantaneous subsequent runs of `cornerstone adopt`.
- Enhanced security via automated secret redaction.
- Automatic pattern matching for legacy projects.

### Negative Consequences
- Increased architectural complexity (new `patterns.py` and `rtk.py` modules).
- Risk of over-filtering (mitigated by preserving fail signals like `Error` or `✗`).

---

## Technical Details

### RTK Implementation
- Added `cornerstone rtk` command group.
- Global proxy initialization (`rtk init -g`).
- Diagnostic integration in `doctor` and `status`.

### Archaeology Caching
- Tree Hashing: `hashlib.sha256` of file paths + mtime + size (excluding `.cornerstone`).
- Pattern Matching: Score-based matching (threshold 80%) against `LEGACY_PATTERNS`.

---

## Links
- [Issue #68](https://github.com/deagentic/cornerstone/issues/68)
- [Issue #65](https://github.com/deagentic/cornerstone/issues/65)
