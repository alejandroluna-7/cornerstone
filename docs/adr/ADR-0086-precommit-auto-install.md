# ADR-0086: Mandatory Auto-Installation of pre-commit Hooks

## Status
Accepted

## Context

Pre-commit hooks are the first quality gate in Cornerstone's governance chain
(governance_gates.mermaid L0). Without them, the ADR gate, public-safety scan,
ruff, and cognitive-complexity checks do not run on local commits — developers
only discover violations at CI time, which is more expensive to fix.

Three gaps were identified in the pre-mortem (FM-10):

1. `post_gen_project.py` in starters `base`, `cli`, `mcp`, and `api` calls
   `install_git_hooks()` which runs `tools/install_hooks.sh`, but this script
   is only executed when `.git` exists at generation time — which it usually
   does not. The `pipeline` starter already calls `pre-commit install` directly
   and is the correct reference implementation.

2. `cornerstone init` (the first command run in any session, including after
   cloning) does not call `pre-commit install`. A developer who clones a
   Cornerstone-generated repo and runs `cornerstone init` will commit without
   any hooks active.

3. `cornerstone doctor` does not check for missing hooks and does not repair
   them, so the absence is invisible until a developer hits a CI failure.

## Decision

1. **`cornerstone init`** — add `_install_precommit(root)` that runs
   `pre-commit install --install-hooks` and
   `pre-commit install --hook-type commit-msg`. Both calls are best-effort
   (silent skip if `pre-commit` is not in PATH). Print a single status line.

2. **Starter hooks** (`base`, `cli`, `mcp`, `api`) — add `_install_precommit()`
   immediately after `install_git_hooks()`, mirroring the `pipeline` starter
   pattern. The function is idempotent: running it multiple times produces the
   same result.

3. **`cornerstone doctor`** — add a `pre-commit hooks installed` check that
   verifies `.git/hooks/pre-commit` exists and is non-empty. Report as a
   warning if absent, and offer `--repair` auto-fix.

The `pipeline` starter implementation is the canonical pattern. No new
dependencies are introduced — `pre-commit` is already in `[project.optional-dependencies].dev`.

## Consequences

**Positive:**
- Quality gates activate automatically for both generators and cloners.
- `cornerstone init` becomes the single idempotent bootstrap for any project.
- `cornerstone doctor` surfaces missing hooks rather than silently ignoring them.

**Negative:**
- `pre-commit install` requires `pre-commit` to be installed. If absent,
  the call is silently skipped (best-effort). This is acceptable: the failure
  mode is the same as today.
- Adds a subprocess call to `cornerstone init`, which is already non-trivial.
  The call is fast (< 1 s) and idempotent.

## Related

- FM-10 (pre-mortem #343)
- ADR-0085 — §7 item #8 ("Public-safety scan as default-on hook")
- `proposed_architecture/governance_gates.mermaid` — L0 gate chain
