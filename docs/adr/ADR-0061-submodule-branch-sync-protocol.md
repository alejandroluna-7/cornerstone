# ADR-0061: Git Submodule Branch Sync Protocol

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-04-20 |
| **Supersedes** | — |
| **Related** | ADR-0045 (Externalize Reference Implementations), ADR-0036 (GitHub Branch Strategy) |

---

## Context

ADR-0045 converted `services/observability/` from a tracked directory into a git submodule
(`deagentic/cornerstone-observability`). This created a **migration boundary** in the branch
graph: branches created before the conversion track those paths as regular files; branches
created after track them as a gitlink.

When attempting to merge `staging` into all pre-ADR-0045 branches (standard Gitflow
maintenance), git refuses the `checkout` step with:

```
error: The following untracked working tree files would be overwritten by checkout:
    services/observability/...
```

Git sees the submodule's working-tree files as "untracked" from the parent repo's perspective,
and refuses to clobber them with the regular files expected by the target branch. The inverse
is also true: switching back from a regular-file branch leaves those files as untracked
artifacts that block subsequent checkouts.

The `.git/modules/services/observability/` internal metadata directory persists across
`git submodule deinit` and prevents git from resolving the state cleanly.

---

## Decision

When performing a **bulk branch sync** that crosses the ADR-0045 migration boundary, the
following protocol is required:

### Before the sync loop

```bash
# 1. Deinit the submodule cleanly
git submodule deinit -f services/observability

# 2. Remove the working-tree directory
rm -rf services/observability

# 3. Remove the internal git module metadata
#    (this is the step that unblocks cross-boundary checkouts)
rm -rf .git/modules/services/observability
```

### During the loop

Before each `git checkout <branch>`, remove any leftover `services/observability/` files
to prevent accumulation of untracked artifacts:

```bash
rm -rf services/observability 2>/dev/null || true
git checkout -q "$branch"
git merge origin/staging --no-edit --no-ff
```

### After the sync loop

On returning to the post-ADR-0045 base branch (`feature/rtk-integration`, `staging`, `main`):

```bash
git submodule update --init services/observability
```

---

## Alternatives Considered

| Option | Rejected because |
|---|---|
| `git checkout --force` on each branch | Would silently discard uncommitted changes on target branches |
| Rewriting pre-ADR-0045 branches to use the submodule | Out of scope; those branches are short-lived and will be merged soon |
| Skipping pre-ADR-0045 branches in the sync | Leaves them stale; increases divergence over time |

---

## Consequences

**Positive**
- All pre-ADR-0045 branches can receive staging updates unblocked.
- The submodule is fully restored after the operation.
- The protocol is repeatable and scriptable.

**Negative / Risks**
- The `rm -rf .git/modules/services/observability` step removes internal git metadata —
  it must only be run when the submodule working tree is already clean and the parent repo
  commit is unchanged.
- After the operation, `git submodule status` will show `+` (modified SHA) until
  `git submodule update --init` is re-run on the post-ADR-0045 branch.

**Guidance**
- This protocol is only needed while pre-ADR-0045 branches survive. Once all of them are
  merged to `staging` and deleted, the issue disappears permanently.
- Document any new branch created from `staging` or later as "post-ADR-0045" so teams
  know it uses the submodule model.
