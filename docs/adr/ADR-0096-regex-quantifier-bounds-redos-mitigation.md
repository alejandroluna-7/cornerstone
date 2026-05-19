# ADR-0096 — Regex Quantifier Bounds for ReDoS Mitigation

**Date:** 2026-05-18
**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz

## Context

`cornerstone/domain/commit.py` and `tools/bump_version.py` contain several compiled regex
patterns used to parse Conventional Commit messages. Four of those patterns used open-ended
quantifiers (`[a-z]+`, `[^)]+`, `\s*`, `.+`, `.{5,}`, `.{3,}`) that, on adversarial or
malformed input, can cause the Python `re` engine to exhibit polynomial backtracking:

| Pattern | Location | Risk |
|---------|----------|------|
| `[a-z]+` in `_CC_RE` / `CONVENTIONAL_COMMIT_RE` | commit.py, bump_version.py | O(n) type-field exhaustion |
| `[^)]+` in `_CC_RE`, `_BUNDLED_RE` | commit.py, bump_version.py | O(n) scope exhaustion on unclosed `(` |
| `\s*:\s*` in `_CC_RE` | commit.py, bump_version.py | O(n) whitespace backtracking |
| `.+` in `_AUTO_MERGE_RE` branch/PR arms | commit.py | O(n) inside quoted strings without delimiter exclusion |
| `.{5,}` / `.{3,}` in `desc` "and"-check | commit.py:124-130 | O(k·n) per action-word occurrence |

While commit messages in practice are short (< 100 chars), the gate is also called from CI
(`check-commit` step) where the input is sourced from `git log` output — attacker-controlled
if a PR contains crafted commit messages.

## Decision

Add explicit upper bounds to all open-ended quantifiers, sized to exceed any real-world
value while eliminating unbounded backtracking:

| Quantifier | Replacement | Rationale |
|------------|-------------|-----------|
| `[a-z]+` | `[a-z]{1,50}` | No commit type exceeds 20 chars |
| `[^)]+` | `[^)]{1,250}` | Scope is a module/package name |
| `\s*:\s*` | ` ?:[ \t]{0,3}` | Convention allows at most one space before `:` |
| `.+$` (desc) | `.{1,500}` | Subject lines are capped at 500 chars |
| `.+` in quoted branch names | `[^']{1,250}` | Excludes delimiter, eliminates backtracking |
| `.+` in PR "from" arm | `[^\n]{1,250}` | Newline-excluding alternative |
| `.{5,}` / `.{3,}` | `.{5,500}` / `.{3,500}` | Long enough for any real description |

The same bounds are applied symmetrically to `_BUNDLED_RE`.

## Consequences

**Positive:**
- Eliminates polynomial-time backtracking on all identified patterns.
- Makes the regex contract explicit: anything outside these bounds is invalid input, not just
  a non-match.

**Negative / Trade-offs:**
- A commit type longer than 50 chars, or a scope longer than 250 chars, would now be rejected
  by the gate (correct behavior — they are invalid anyway).
- Slightly less readable regexes; the bounds serve as inline documentation of expected ranges.

## Alternatives Considered

- **`[skip-adr]` bypass**: Rejected. The bounds are a permanent security invariant, not a
  one-off fix. Documenting them ensures future contributors understand why the limits exist.
- **`regex` module with possessive quantifiers / atomic groups**: More expressive but adds a
  dependency not currently in `pyproject.toml`. Deferred.
- **Pre-validation length check before `re.match`**: Could complement the bounds but does not
  eliminate the underlying regex risk.
