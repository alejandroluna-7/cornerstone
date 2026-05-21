# ADR-0092 — Bootstrap `adrs` Orphan Branch During `cornerstone init`

**Status:** Accepted
**Date:** 2026-05-18
**Author:** Juan Jose Alban Ortiz
**Issue:** [#353](https://github.com/deagentic/cornerstone/issues/353)

---

## Context

ADR-0085 established the `adrs` orphan branch as the immutable ADR ledger for Cornerstone projects. The ADR gate (`cornerstone-adr-gate`) enforces that an ADR exists before architectural changes, and pushes those ADRs to `refs/heads/adrs`.

However, `cornerstone init` — the command teams run when adopting Cornerstone into an existing project — does not create the `adrs` branch. Teams that run `cornerstone init` and then immediately attempt to push their first ADR encounter a missing-ref error. There is no bootstrap path.

The starters (generated projects) already wire up the gitflow gate (ADR-0036) and the ADR gate pre-commit hook, but they do not pre-create the ledger branch either. The gap exists in both adoption paths.

---

## Decision

`cornerstone init` will call `_ensure_adrs_branch(root)` as its final step. This function creates the `adrs` orphan branch using **git plumbing only**:

```
git mktree </dev/null                                   # empty tree SHA
git commit-tree <tree-sha> -m "chore: init ADR ledger" # root commit SHA
git update-ref refs/heads/adrs <commit-sha>             # atomically set the ref
```

**Idempotency contract:**

| State | Action |
|---|---|
| Local `adrs` branch already exists | Skip silently |
| `origin/adrs` exists, local `adrs` does not | `git fetch origin adrs:adrs` |
| Neither exists, repo is a git repo | Create via plumbing |
| Not a git repo | Skip silently |
| Any git error | Fail-open — print warning, continue |

The function is **working-tree-safe**: it never modifies `HEAD`, the index, or any tracked file. It operates only on git's object store and ref database.

---

## Alternatives Considered

### `git checkout --orphan adrs && git commit --allow-empty`

Modifies `HEAD` and the index. Calling this from within `init_project()` would switch the user's working branch — a destructive side-effect that cannot be tolerated in an initialization routine.

### Let users create the branch manually

Requires documentation, is error-prone, and breaks the "zero-friction adoption" goal. The branch creation is deterministic and safe to automate.

### Create branch only in starters (not in `init`)

Starters cover greenfield projects. The gap is in mid-lifecycle adoption, which always goes through `cornerstone init`. Putting the logic there covers both paths.

---

## Consequences

**Positive:**
- Teams that run `cornerstone init` on an existing project immediately have a valid `adrs` ref. The first `cornerstone adr push` works without manual setup.
- The operation is idempotent — safe to run in CI bootstrap or repeated `init` calls.
- Working-tree-safe plumbing approach means it cannot interfere with the user's current branch or uncommitted work.

**Negative / Risks:**
- Adds a subprocess chain to `init`. Failure is silent (fail-open), so a broken git environment might silently skip the step. The warning printed to stdout is the only signal.
- The plumbing sequence (`mktree | commit-tree | update-ref`) is not widely understood; maintainers unfamiliar with git internals may find it surprising.

---

## References

- ADR-0085: `adrs` orphan branch as immutable ADR ledger
- ADR-0036: Gitflow mandate (main/staging branching model)
- ADR-0091: Hexagonal architecture for Cornerstone CLI
