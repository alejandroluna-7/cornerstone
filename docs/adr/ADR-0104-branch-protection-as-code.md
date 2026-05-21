# ADR-0104 — Branch Protection as Code via `provision-github.yml`

**Status:** Accepted
**Date:** 2026-05-21
**Deciders:** jalban-ext@deacero.com

---

## Context and Problem Statement

Cornerstone starters enforce Gitflow discipline at the **CI job level** (the `gitflow-gate` job validates
branch names on every PR). However, nothing prevents a developer from pushing directly to `master` —
the gate only fires on `pull_request` events, so a direct push bypasses it entirely.

Observed failure mode: during the lodge integration session, all hotfixes were pushed directly to
`master`, skipping the Gitflow Gate entirely. The gate was present but unenforced because no branch
protection rule required a PR.

A secondary bug was also identified: all starters that include the SonarQube job used
`if: ${{ secrets.SONAR_TOKEN != '' }}` at **job level**. GitHub Actions does not expose `secrets.*`
in job-level `if` conditions (only in step `env:` blocks). This caused the sonarqube job to fail
immediately after first scaffolding.

---

## Decision

### 1. Add `provision-github.yml` to every starter

Each starter gets a `.github/workflows/provision-github.yml` workflow with:

- **Trigger:** `workflow_dispatch` (manually invoked by the project owner after initial repo creation)
- **Permissions:** `administration: write` + `contents: write`
- **Steps:**
  1. Create the `staging` branch from `master` if it does not already exist
  2. Apply branch protection to `master` via `gh api` requiring:
     - PRs before merging (no direct pushes)
     - All relevant CI status checks must pass
     - Enforce for admins (`enforce_admins: true`)

Required checks per starter:

| Starter    | Required check names |
|------------|----------------------|
| `base`     | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `BDD Gate — src changes require feature files`, `Test & Lint` |
| `api`      | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `BDD Gate — src changes require feature files`, `test` |
| `cli`      | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `BDD Gate — src changes require feature files`, `test` |
| `mcp`      | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `BDD Gate — src changes require feature files`, `test` |
| `rtk`      | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `Test & Lint` |
| `agents`   | `Policy Gates — ADR, Gitflow, Atomic Commits` |
| `pipeline` | `Quality gates` |
| `archaeology` | `Gitflow Gate`, `Semver Gate`, `Commit Gate`, `Test & Lint` |

SonarQube is intentionally **not** a required check — it is optional infrastructure.

### 2. Fix sonarqube job condition in all starters

Replace `if: ${{ secrets.SONAR_TOKEN != '' }}` (job level — invalid) with
`if: ${{ vars.SONAR_HOST_URL != '' }}` (vars are accessible at job level), and move the
token presence check inside the first step using `$GITHUB_OUTPUT` to gate the remaining steps.

---

## Consequences

### Positive
- Direct pushes to `master` are blocked by GitHub branch protection — the Gitflow Gate is now enforceable
- SonarQube job no longer crashes on newly scaffolded repos without a token configured
- Branch protection is provisioned as code, version-controlled in the repo itself

### Negative
- First-time setup requires running the `provision-github.yml` workflow manually (or equivalent `gh api` calls)
- Requires `administration: write` permission on the repo's Actions token; organizations with strict
  permission policies may need to grant this explicitly

### Neutral
- `required_approving_review_count: 0` by default; teams that want peer review must change this in their settings

---

## Alternatives Considered

1. **Provision via `post_gen_project.py` hook** — Rejected. The hook runs locally before the GitHub
   repo exists; `gh api` calls for branch protection would fail.
2. **Require a PAT secret** — Rejected for the default case. `GITHUB_TOKEN` with
   `administration: write` is sufficient and avoids secret management overhead.
3. **Centralized provisioning via cornerstone CLI** — Deferred. A future `cornerstone provision` command
   could drive this programmatically, but a self-contained workflow is simpler and more portable.
