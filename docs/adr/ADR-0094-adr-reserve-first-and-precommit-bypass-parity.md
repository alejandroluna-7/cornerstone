# ADR-0094 — ADR Reserve-First Protocol and Pre-commit Bypass Parity

**Status:** Accepted
**Date:** 2026-05-18
**Author:** Juan Jose Alban Ortiz
**Issue:** [#357](https://github.com/deagentic/cornerstone/issues/357)

---

## Context

Two related gaps were identified after ADR-0092 introduced the `adrs` orphan branch:

### Gap 1 — ADR numbering collision on concurrent branches

When two feature branches need to write ADRs simultaneously, both inspect `docs/adr/index.md` locally and pick the same next number. Only the first `git push origin adrs` wins (fast-forward-only enforced). The rejected branch has no documented recovery path and no tooling support.

### Gap 2 — Pre-commit bypass inconsistency

The PreToolUse hook (`tools/adr_gate.py:run()`) supports a `[skip-adr]` token in the tool payload to bypass the mandate for trivial fixes. `_precommit_check()` has no equivalent — it only clears on a staged ADR file. This asymmetry forces full ADR authorship even for one-line bug fixes that have already been documented in a GitHub issue.

---

## Decision

### Reserve-first ADR numbering protocol

Before writing an ADR on any feature branch, atomically reserve the number on the `adrs` ledger branch:

```bash
# 1. Open a worktree on the adrs branch (working-tree-safe)
git worktree add /tmp/adrs-ledger adrs

# 2. Create a placeholder to claim the number
echo "# ADR-NNNN — reserved" \
  > /tmp/adrs-ledger/docs/adr/ADR-NNNN-<kebab-title>.md
git -C /tmp/adrs-ledger add docs/adr/ADR-NNNN-<kebab-title>.md
git -C /tmp/adrs-ledger commit --no-verify \
  -m "chore: reserve ADR-NNNN — <title>"

# 3. Push immediately — fast-forward rejection = number taken, bump and retry
git push origin adrs

# 4. Clean up and write the full ADR on the feature branch
git worktree remove /tmp/adrs-ledger
```

The `adrs` branch is the mutex. Git's fast-forward-only push rule makes the reservation atomic with respect to concurrent branches.

This protocol is documented in:
- `common/.agents/skills/software/architecture/adr-writer/SKILL.md`
- All starter `AGENTS.md` templates

### Pre-commit bypass parity

Add `[skip-adr]` support to `_precommit_check()` by scanning the staged diff:

```python
diff = subprocess.run(["git", "diff", "--cached"], ...)
if _BYPASS_TOKEN in diff.stdout:
    _log_bypass(...)
    return 0
```

This mirrors the PreToolUse behavior: the token must appear somewhere in the actual change being committed, ensuring the bypass is intentional and traceable (logged to `.adr-gate-bypasses.log`).

---

## Alternatives Considered

### Centralized ADR number counter (database / API)

Requires infrastructure, network access, and authentication. Adds a non-git dependency to a git-centric workflow. Rejected.

### Single-writer rule (only one ADR per PR cycle)

Operationally unenforceable. Concurrent development is normal. Rejected.

### Permit commit-message `[skip-adr]` bypass for pre-commit

Pre-commit hooks fire before the commit message is written (`prepare-commit-msg` fires after). The staged-diff scan is the only mechanism available at pre-commit time without introducing a separate env-var convention.

---

## Consequences

**Positive:**
- ADR numbers are collision-free across concurrent branches.
- Pre-commit and PreToolUse hooks have identical bypass semantics.
- The `adrs` branch is strengthened as the canonical ADR authority.

**Negative / Risks:**
- The reserve step requires a worktree + push, which adds ~5s overhead per ADR.
- A developer who forgets to push the reservation and whose push later gets rejected must manually renumber their ADR and update the feature branch. Tooling (`cornerstone adr reserve`) should automate this in a future iteration.

---

## References

- ADR-0085: `adrs` orphan branch as immutable ADR ledger
- ADR-0092: `adrs` branch bootstrapped during `cornerstone init`
- ADR-0050: Policy-gate parity across all starter templates
