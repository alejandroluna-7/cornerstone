# ADR-0098: CI Auto-Sync of ADRs to the `adrs` Branch

**Status:** Accepted
**Deciders:** DeAcero Platform Team
**Date:** 2026-05-19

---

## Context and Problem Statement

ADR-0092 established an `adrs` orphan branch as a dedicated ledger for
Architecture Decision Records. However, no automation kept it current —
new ADRs landed in `staging` but were only pushed to `adrs` manually.
As a result, the branch fell behind: ADR-0095, ADR-0096, and ADR-0097
were all missing from it by the time this was noticed.

---

## Decision

Add a `sync-adrs` job to `.github/workflows/ci.yml` that runs on every
`push` event (i.e., after a merge to `staging` or `main`) and syncs
`docs/adr/` from the merged commit onto the `adrs` branch.

**Mechanism:**

```
git checkout adrs
git checkout <merged-sha> -- docs/adr/
git add docs/adr/
git commit -m "sync(adrs): update from <short-sha> on <branch>"
git push origin adrs
```

`git checkout <sha> -- docs/adr/` brings exactly the ADR subtree from the
merged commit without touching any other file. The job is idempotent: if
`docs/adr/` is already identical on `adrs`, the diff is empty and the
step exits without a commit.

The job requires `contents: write` permission and runs only on `push`
events (not PRs), after the `test` job passes.

---

## Consequences

- The `adrs` branch will be updated automatically within minutes of any
  merge that touches `docs/adr/`.
- Manual cherry-picks to `adrs` are no longer necessary (but still safe
  to do — the sync is idempotent).
- The `github-actions[bot]` identity is used for sync commits; they will
  not trigger the ADR gate (which checks staged files on feature branches,
  not bot pushes to `adrs`).
