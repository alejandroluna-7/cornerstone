# Cornerstone User Manual

> **Scope:** End-to-end walkthrough of every step from **first install** to **a feature landing on `main`** through the canonical Gitflow path. Every command shown below is a real, current command. Every reference to a gate, branch rule, or governance check links back to its ADR and the architecture diagram that documents it.

If you only want a quick scaffold, see [Getting Started](getting_started.md). If you want a flag-by-flag reference, see [CLI Reference](cli_reference.md). This manual is the *guided tour*.

---

## Table of contents

1. [Install Cornerstone](#1-install-cornerstone)
2. [Authenticate (optional)](#2-authenticate-optional)
3. [Scaffold a new project](#3-scaffold-a-new-project)
4. [First-time project setup](#4-first-time-project-setup)
5. [Start a feature](#5-start-a-feature)
6. [The development cycle](#6-the-development-cycle)
7. [Pre-commit gates: what fires and why](#7-pre-commit-gates-what-fires-and-why)
8. [Publish your feature → PR to `staging`](#8-publish-your-feature--pr-to-staging)
9. [Code review and merge to `staging`](#9-code-review-and-merge-to-staging)
10. [Promote `staging` → `main` (release)](#10-promote-staging--main-release)
11. [Hotfix path (emergency only)](#11-hotfix-path-emergency-only)
12. [Post-merge cleanup](#12-post-merge-cleanup)
13. [Maintenance & troubleshooting](#13-maintenance--troubleshooting)
14. [Appendix A — Brownfield adoption](#appendix-a--brownfield-adoption)
15. [Appendix B — Telemetry (org deployments)](#appendix-b--telemetry-org-deployments)
16. [Appendix C — Command quick reference](#appendix-c--command-quick-reference)

---

## 1. Install Cornerstone

### Prerequisites

- **Python 3.11+** — required for the CLI and runtime tools.
- **Git 2.30+** — sparse-checkout and gitflow wrappers depend on modern git.
- **GitHub CLI (`gh`)** — required for authentication, PR creation, and skill sync.
- **Docker** — optional, only needed if you self-host the observability service.

```bash
# Verify prerequisites
python3 --version    # 3.11.x or newer
git --version        # 2.30.x or newer
gh --version         # any recent version
gh auth login        # once, if you haven't already
```

### Install the CLI

```bash
# Recommended: pipx (isolated, on PATH)
pipx install git+https://github.com/deagentic/cornerstone

# Or pip into the active venv
pip install git+https://github.com/deagentic/cornerstone
```

### Verify

```bash
cornerstone --version
# → cornerstone 0.53.x
```

The CLI is **dual-mode** (factory + runtime). Outside a generated project it acts as a scaffold factory; inside, it acts as a runtime toolkit. Auto-detection happens through the `.cornerstone` marker file. See [`cli_dual_mode.mermaid`](architecture/cli_dual_mode.mermaid) and [ADR-0025](adr/ADR-0025-cornerstone-pip-first-dual-mode-cli.md).

---

## 2. Authenticate (optional)

Authentication is **only required** if your organization runs a private Cornerstone server (skills, templates, RBAC). Community-edition users can skip this section.

```bash
# Point the CLI at your org's Cornerstone server
cornerstone config set-url https://cs.<org-domain>

# Device-flow login (browser opens automatically)
cornerstone login
```

The CLI prints an authorization URL, your browser opens, and after corporate SSO completes, the API key is written to `~/.cornerstone/credentials` with `chmod 600`. See [`device_enrolement.mermaid`](architecture/device_enrolement.mermaid).

---

## 3. Scaffold a new project

### Pick an archetype

```bash
cornerstone starters
```

Output (current archetypes):

| Archetype | Use when you need |
|---|---|
| `base` | Hexagonal skeleton with no specific runtime — start lean |
| `cli` | Typer/Click command-line app with BDD scaffolding |
| `api` | FastAPI/Litestar service with OpenAPI and DI-by-ports |
| `mcp` | MCP server (stdio + HTTP) with `mcp-catalog.yaml` and gateway registration |
| `pipeline` | Batch/streaming pipeline (Kedro/dbt/Prefect-style) |
| `archaeology` | Legacy reverse-engineering — `problem-intake`, `software-archeologist`, SQUIT preinstalled |
| `agents` | Repository to host shared skills (source for `cornerstone sync`) |
| `rtk` | Token-compression integration (ADR-0058) |

### Generate

```bash
cornerstone new --starter api --name my-service
# Or with short flags
cornerstone new -s api -n my-service
```

What happens behind the scenes (see [`bootstrap.mermaid`](architecture/bootstrap.mermaid) and [`starter_inheritance.mermaid`](architecture/starter_inheritance.mermaid)):

1. Factory mode detected (no `.cornerstone` in CWD).
2. Cookiecutter renders the chosen archetype (`base`/`cli`/`api`/…) + overlays the `common/` mixin.
3. `hooks/post_gen_project.py` runs inside the new project directory:
   - Writes `.cornerstone` (marker + capability declaration).
   - Writes `.env` scaffold (secrets empty per ADR-0006).
   - Writes `.mcp.json` (wires the runtime MCP).
   - Patches placeholders (project slug, package name, ADR paths).
4. Git is initialized; the first commit is atomic and conventional.

### Move into the project

```bash
cd my-service
```

From now on, every `cornerstone` invocation auto-detects **runtime mode** because `.cornerstone` exists in CWD.

---

## 4. First-time project setup

### Create the environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Sync agent skills

```bash
cornerstone sync
```

This pulls the capability skills declared in `.cornerstone` from `github.com/deagentic/cornerstone-agents` via sparse-checkout. The [eval gate](architecture/skills_sync_eval_gate.mermaid) (ADR-0030) decides for each skill whether the incoming version is **accepted**, **rejected** as a regression, or **speciated** into two specialized sub-agents.

### Wire up local hooks

```bash
pre-commit install                # commit-time hooks
pre-commit install --hook-type pre-push   # push-time hooks (pytest gate)
```

### Verify project health

```bash
cornerstone status
# → checks .env completeness, observability reachability, skills freshness, GH auth

cornerstone doctor
# → diagnoses Claude/Gemini hooks, .mcp.json, settings.json (ADR-0033, ADR-0044)

cornerstone doctor --fix
# → auto-repairs the issues doctor flagged
```

### Initialize Gitflow base branches

```bash
cornerstone flow init
```

This creates local `main` and `staging` refs if they don't exist. Per [ADR-0036](adr/ADR-0036-github-branch-strategy.md), all feature work targets `staging`; `main` is release-only. Per [ADR-0074](adr/ADR-0074-master-as-alias-of-main-in-branch-policy.md), `master` is treated as an alias of `main` everywhere — the rules apply equally.

---

## 5. Start a feature

```bash
cornerstone flow feature start payments-refactor
```

What this does:

1. Switches to `staging`.
2. Pulls latest `origin/staging`.
3. Creates and checks out `feature/payments-refactor` from staging.

```bash
git branch --show-current
# → feature/payments-refactor
```

> **Never** branch from `main` for feature work. The gates ([`governance_gates.mermaid`](architecture/governance_gates.mermaid)) will reject a PR that targets `main` or `master` from a feature branch with a clear ADR-cited error message.

---

## 6. The development cycle

### 6a. Make changes

Edit the code in your preferred editor or with an AI agent. Cornerstone-generated projects ship with `AGENTS.md` + per-platform wrappers (`CLAUDE.md`, `GEMINI.md`, `.cursorrules`) so any agentic tool inherits the same context.

### 6b. Write or update an ADR (when applicable)

The **ADR-first mandate** ([ADR-0014](adr/ADR-0014-atomic-commit-policy.md), [ADR-0068](adr/ADR-0068-adr-gate-hotfix-exemption-and-precommit-enforcement.md)) requires a binding architectural decision to be documented **before** the code that implements it. The pre-commit hook enforces this on every commit to `feature/*`, `staging`, and release branches.

```bash
# Create a new ADR shell with a title
cornerstone adr new "Migrate from SQLAlchemy to SQLModel"

# Edit the file it creates (docs/adr/ADR-NNNN-migrate-from-sqlalchemy-to-sqlmodel.md)
$EDITOR docs/adr/ADR-00**-*.md

# Stage the ADR alongside your code change
git add docs/adr/ADR-00*-* <your-code-file>

# List all ADRs
cornerstone adr list

# Mark an old ADR as superseded
cornerstone adr supersede 0033 0044
```

The pre-commit ADR gate checks: if your staged commit touches code (`.py`, `.sh`, `.yml`, `.yaml`) and you're on a long-lived branch, **a new or modified ADR must be in the same stage**. Without it, the commit is blocked.

### 6c. Commit atomically

One logical change per commit ([ADR-0014](adr/ADR-0014-atomic-commit-policy.md)). Conventional Commits format. Example:

```bash
git add cornerstone/runtime/example.py docs/adr/ADR-0080-example-decision.md
git commit -m "feat(runtime): add example handler (ADR-0080)"
```

The pre-commit gate runs **automatically** at this point. See section 7 for what fires.

---

## 7. Pre-commit gates: what fires and why

When you run `git commit`, the local hook orchestrator runs **eleven gates in order**. Solid green across all of them is required for the commit to land. The full lattice is [`governance_gates.mermaid`](architecture/governance_gates.mermaid).

| Gate | What it checks | Blocks on |
|---|---|---|
| `ruff` | Style violations | Style errors; auto-fixes simple ones |
| `ruff-format` | Formatting | Re-formats and re-stages; commit re-runs |
| `trailing-whitespace` / `end-of-file-fixer` | Whitespace hygiene | Bad endings |
| `check-yaml` / `check-json` | Syntax | Malformed config files |
| `check-added-large-files` | File size | Files > 500 KB |
| `check-merge-conflict` | Leftover `<<<<<<<` markers | Conflict residue |
| `debug-statements` | `pdb`, `breakpoint()`, etc. | Accidental debug code |
| `flake8-cognitive-complexity` (`CCR001`) | Function complexity | CC > 11 ([ADR-0022](adr/ADR-0022-cognitive-complexity-gate.md)) |
| `check-hexagonal-structure` | Layer invariants | domain ↛ adapters, ports ↛ adapters ([ADR-0013](adr/ADR-0013-hexagonal-architecture-standard.md)) |
| `check-public-safety` | Secret/PII patterns in community-edition | Hostnames, tokens, PII ([ADR-0066](adr/ADR-0066-community-edition-public-safety.md)) |
| `check-empty-files` | Zero-byte files in `docs/adr/`, `cornerstone/` | Empty `.md`/`.py` files ([ADR-0076](adr/ADR-0076-precommit-empty-file-check.md)) |
| `adr-gate` | ADR-first mandate | Code change without staged/recent ADR ([ADR-0068](adr/ADR-0068-adr-gate-hotfix-exemption-and-precommit-enforcement.md)) |

When you `git push`, an extra gate fires:

| Pre-push gate | What it checks |
|---|---|
| `pytest` | Full unit test suite ([ADR-0069](adr/ADR-0069-pytest-pre-push-gate.md)) |

### Recovering from a blocked commit

**Do not bypass.** The project policy is to fix the root cause. Concretely:

- `ruff-format` reformatted my file → re-stage and re-commit. The format change is intentional.
- `check-hexagonal-structure` rejected an import → move the import to the correct layer, not silence the gate.
- `adr-gate` blocked because no ADR is staged → write the ADR (`cornerstone adr new "..."`), then stage both files.
- `check-public-safety` flagged a secret → move it to `.env` (which is gitignored) and reference it by env var.
- `pytest` failed on push → fix the test or the code; do not push.

The `[skip-adr]` token in a commit message is reserved for **documentation-only changes** that legitimately don't need an ADR. Don't use it as a bypass for real code changes.

---

## 8. Publish your feature → PR to `staging`

When the feature is ready, publish the branch:

```bash
cornerstone flow feature publish
```

Per [ADR-0077](adr/ADR-0077-flow-publish-finish-current-branch-default.md), the `name` argument **defaults to the current branch suffix**. The command above is equivalent to `cornerstone flow feature publish payments-refactor` if you're on `feature/payments-refactor`. If you pass an explicit name with spaces or invalid characters, the command rejects it up-front before any git operation runs.

What happens:

1. The CLI runs `git push -u origin feature/payments-refactor`.
2. It prints the next step: *"Open a Pull Request against 'staging'."*

### Open the PR

```bash
gh pr create \
  --base staging \
  --head feature/payments-refactor \
  --title "feat(payments): refactor processor for SQLModel" \
  --body "Implements ADR-0080. Closes #142."
```

> **The base MUST be `staging`**. Targeting `main` or `master` from a `feature/*` branch fails the gitflow gate (per ADR-0036 + ADR-0074) and the PR will not pass CI.

### What CI runs on the PR

See [`governance_gates.mermaid`](architecture/governance_gates.mermaid). The five jobs in `.github/workflows/ci.yml` execute in this order:

1. **policy-gates** — ADR coverage, SemVer bump validity, Gitflow base/head, atomic-commit format.
2. **public-safety** — full-repo scan for secrets/PII.
3. **test** — `pytest --cov`, ruff, mkdocs build, 6 SonarQube input reports.
4. **roundtrip** — generates a project from each starter and runs all gates against it (catches regressions in the templates themselves).
5. **sonar** — uploads to SonarQube; the quality gate (`build.yml`) decides pass/fail.

If any gate fails, the PR shows a red check and the merge button is locked.

---

## 9. Code review and merge to `staging`

This is the **integration step**, not the release. The feature lands on `staging` first and is exposed to other in-flight work for at least one CI cycle.

### Reviewer checklist (driven by the gates)

- All CI checks green
- At least one approval from a designated code owner (`@elcubonegro`, `@cvlechia` per [ADR-0036](adr/ADR-0036-github-branch-strategy.md))
- ADR(s) referenced in the PR body
- Tests cover the new behavior (BDD `.feature` files for cross-cutting features)

### Merge

```bash
gh pr merge <PR#> --merge       # merge commit, preserves feature history
# or
gh pr merge <PR#> --squash      # one commit on staging, cleaner history
```

After merge, the local feature branch can be cleaned up (see [§12](#12-post-merge-cleanup)).

---

## 10. Promote `staging` → `main` (release)

In Cornerstone's Gitflow, **a feature does not "land on `main`" directly** — features land on `staging`, then `staging` is *promoted* to `main` as a release event. This is the entire point of ADR-0036 + ADR-0074: `main` represents the stable release state, never integration work.

There are two ways to do the promotion:

### 10a. Release-branch flow (preferred for versioned releases)

```bash
# 1. From staging, create a release branch with an automatic version bump
git checkout staging
git pull origin staging
cornerstone flow release start --bump minor
# → creates release/0.54.0 from staging
```

```bash
# 2. (Optional) Final pre-release verification: update CHANGELOG, smoke-test, etc.
$EDITOR CHANGELOG.md

git add CHANGELOG.md
git commit -m "docs(release): finalize CHANGELOG for 0.54.0"
```

```bash
# 3. Publish the release branch
cornerstone flow release publish
# → pushes release/0.54.0 to origin
# → prints: "Open Pull Requests against 'main' and 'staging'."
```

```bash
# 4. Open both PRs
gh pr create --base main    --head release/0.54.0 --title "release: 0.54.0"
gh pr create --base staging --head release/0.54.0 --title "release: 0.54.0 (back-merge)"
```

5. CI runs on both PRs. The SonarQube **Quality Gate** (`build.yml`, ADR-0027) fires on the main-bound PR — this gate is stricter than PR-scope sonar and is your last safety net before production.

6. Once approved + green, **merge to `main` first**, then merge back to `staging`. Both merges are governance-gated.

7. Tag the release on `main`:
   ```bash
   cornerstone flow tag bump minor
   # → prints the next semver
   git tag -a v0.54.0 -m "Release 0.54.0"
   git push origin v0.54.0
   ```

> **Why the back-merge to `staging`?** Without it, the bumps that happened on `release/0.54.0` (CHANGELOG, version) won't be present on `staging`, and the next `staging → main` PR will look like it's "removing" them. The back-merge keeps the branches aligned. See [`gitops_deployment.mermaid`](architecture/gitops_deployment.mermaid) step ⑦ for the visual.

### 10b. Direct `staging → main` PR (for trivial releases)

For very small releases that don't need a release-branch ceremony:

```bash
gh pr create --base main --head staging --title "release: rollup 2026-05-14"
```

The gitflow gate accepts this (`staging → main` is a valid promotion). You still need code-owner approval and a green Quality Gate before merging.

---

## 11. Hotfix path (emergency only)

A **hotfix** is a fix for a production bug that cannot wait for the normal staging cycle. It branches from `main` directly, lands on `main` directly, and is back-merged to `staging` to keep the branches aligned.

```bash
# Start a hotfix from main (auto-bumps patch version if --bump is given)
cornerstone flow hotfix start --bump patch
# → creates hotfix/0.54.1 from main
```

```bash
# Fix the bug
$EDITOR cornerstone/runtime/example.py
git add cornerstone/runtime/example.py
git commit -m "fix(runtime): null-check in handler"
```

> **Hotfix exemption:** Per [ADR-0068](adr/ADR-0068-adr-gate-hotfix-exemption-and-precommit-enforcement.md), the ADR gate **does not block hotfix commits**. The reasoning is in the ADR: hotfix urgency outweighs ADR overhead, and the back-merge is the audit trail. You can still write an ADR retrospectively if the fix involved a real decision; just don't let the gate block the patch.

```bash
# Publish + open PRs to both main and staging
cornerstone flow hotfix publish
# → pushes hotfix/0.54.1
gh pr create --base main    --head hotfix/0.54.1 --title "fix: hotfix 0.54.1"
gh pr create --base staging --head hotfix/0.54.1 --title "fix: hotfix 0.54.1 (back-merge)"
```

Merge to `main` first (gates: code-owner approval + Quality Gate), then to `staging`.

---

## 12. Post-merge cleanup

```bash
# Delete the local feature branch
git branch -d feature/payments-refactor

# Delete the remote feature branch (most repos do this automatically on merge)
git push origin :feature/payments-refactor

# Update your local staging
git checkout staging && git pull origin staging
```

---

## 13. Maintenance & troubleshooting

### Health checks

```bash
cornerstone status                # quick check
cornerstone status --json         # machine-readable
cornerstone doctor                # deep diagnostic
cornerstone doctor --fix          # auto-repair hooks, .mcp.json, settings.json
```

### Keep skills current

```bash
cornerstone sync                  # pull latest declared capabilities
cornerstone sync --upgrade        # bump agents_ref to latest tag first
cornerstone sync --local /path/to/cornerstone-agents   # offline
```

### Configure agent provider

```bash
cornerstone config --provider claude
cornerstone config --provider gemini --model gemini-2.0-flash
cornerstone config --fallback true   # allow alternate provider on failure
```

### Common errors and fixes

| Error | Cause | Fix |
|---|---|---|
| `cornerstone flow feature publish: error: the following arguments are required: name` | Old CLI before ADR-0077 | Upgrade: `pipx upgrade cornerstone-agentic-ci`. |
| `Error: feature name '...' contains whitespace.` | Bad explicit name | Pass a name without spaces, or omit it on a feature branch. |
| `Error: no feature name supplied and current branch (main) does not start with 'feature/'.` | You ran `flow feature publish` from `main`/`staging` | `git switch feature/<name>` first, or supply the name explicitly. |
| `Error: PR to 'master' (release branch) must be from staging, release/*, or hotfix/*.` | A feature branch tried to PR directly to `main` or `master` | Re-target the PR to `staging`. |
| `[ERROR] Your pre-commit configuration is unstaged.` | You're committing while `.pre-commit-config.yaml` itself has uncommitted edits | Stage and include `.pre-commit-config.yaml` in the same commit, or stash it. |
| `ADR MANDATE: staged files on '...' require an ADR.` | You staged a code change without a paired ADR | Run `cornerstone adr new "Title"`, edit, stage, retry. |
| `Empty file(s) detected in protected directories (ADR-0076)` | A zero-byte file is staged under `docs/adr/` or `cornerstone/` | Write content, or remove the file. |

### Self-update

```bash
cornerstone upgrade            # interactive
cornerstone upgrade --yes      # non-interactive (CI / hooks) per ADR-0056
```

---

## Appendix A — Brownfield adoption

If you have an existing repository that wasn't generated from a Cornerstone starter, you can adopt it incrementally with `cornerstone adopt`:

```bash
# Inside the existing repo
cornerstone adopt --plan-only       # show the migration plan, change nothing
cornerstone adopt                   # interactive walkthrough (5 phases)
cornerstone adopt --yes             # non-interactive (CI)
cornerstone adopt --branch adopt/payments  # custom branch name
```

The five phases are:

1. **Archaeology** — analyze the existing structure with `software-archeologist`.
2. **Target design** — propose the hexagonal layout.
3. **Migration plan** — print the diff and pause for human approval.
4. **Apply** — restructure files; create `.cornerstone`, `.mcp.json`, etc.
5. **Verify** — run the full local gate set.

See [`adopt.md`](adopt.md) and [ADR-0055](adr/ADR-0055-cornerstone-adopt-brownfield-migration.md) for details.

---

## Appendix B — Telemetry (org deployments)

Cornerstone ships with an opt-in observability stack (community: silent no-op; org: full receiver). Activate by exporting:

```bash
export AGENTIC_TELEMETRY_URL=https://observability.<org-domain>
export AGENTIC_TELEMETRY_DEBUG=1   # log emissions to stderr (debugging)
```

When set, every skill invocation, tool execution, CI run, knowledge use/creation, and project generation emits a JSONB event to the receiver (see [`telemetry_pipeline.mermaid`](architecture/telemetry_pipeline.mermaid) and ADRs [0001](adr/ADR-0001-observability-system.md), [0002](adr/ADR-0002-postgresql-jsonb-event-schema.md), [0003](adr/ADR-0003-opt-in-telemetry-via-env-var.md)).

When unset, **all telemetry calls are silent no-ops** — zero ms cost, zero side-effects. You can run Cornerstone forever without ever enabling telemetry.

To self-host the receiver (Postgres + FastAPI):

```bash
cd services/observability
docker compose up -d
# Receiver at http://localhost:8000, dashboard at http://localhost:8000/ui/
```

---

## Appendix C — Command quick reference

### Lifecycle, in order

```bash
# Install once
pipx install git+https://github.com/deagentic/cornerstone

# Generate a project
cornerstone new --starter api --name my-service
cd my-service
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cornerstone sync
pre-commit install
pre-commit install --hook-type pre-push
cornerstone doctor
cornerstone flow init

# Daily loop
cornerstone flow feature start <slug>
# ... edits, ADRs, commits ...
cornerstone flow feature publish
gh pr create --base staging --head feature/<slug>

# Release
git checkout staging && git pull origin staging
cornerstone flow release start --bump minor
cornerstone flow release publish
gh pr create --base main --head release/<version>
gh pr create --base staging --head release/<version>

# Hotfix
cornerstone flow hotfix start --bump patch
# ... fix, commit ...
cornerstone flow hotfix publish
gh pr create --base main --head hotfix/<version>
gh pr create --base staging --head hotfix/<version>

# Health
cornerstone status
cornerstone doctor [--fix]
```

### One-liner index

| Command | Purpose |
|---|---|
| `cornerstone starters` | List archetypes |
| `cornerstone new -s <archetype> -n <name>` | Scaffold a project |
| `cornerstone init` | Write `.cornerstone` marker (only if missing) |
| `cornerstone sync [--upgrade] [--local PATH]` | Pull skills |
| `cornerstone status [--json]` | Health check |
| `cornerstone doctor [--fix]` | Diagnostics + self-heal |
| `cornerstone config --provider {claude\|gemini}` | Set agent provider |
| `cornerstone flow init` | Create base branches |
| `cornerstone flow feature start <name>` | Branch from staging |
| `cornerstone flow feature publish [name]` | Push + open PR |
| `cornerstone flow feature finish [name]` | Local merge to staging |
| `cornerstone flow release start [--bump <level>]` | Branch from staging |
| `cornerstone flow release publish [name]` | Push release branch |
| `cornerstone flow hotfix start [--bump patch]` | Branch from main |
| `cornerstone flow hotfix publish [name]` | Push hotfix |
| `cornerstone flow tag {latest,bump <level>}` | Manage version tags |
| `cornerstone adr {init,new <title>,list,refresh,supersede}` | ADR management |
| `cornerstone adopt [--plan-only] [--yes]` | Brownfield migration |
| `cornerstone eval [--starter] [--dry-run]` | E2E swarm evaluation |
| `cornerstone rtk {install,init,status,uninstall}` | RTK integration |
| `cornerstone mcp` | Start MCP server (factory or runtime) |
| `cornerstone upgrade [--yes]` | Self-update |

---

## Where to go next

- **Architecture deep-dive** — read [`cli_dual_mode.mermaid`](architecture/cli_dual_mode.mermaid), [`starter_inheritance.mermaid`](architecture/starter_inheritance.mermaid), [`governance_gates.mermaid`](architecture/governance_gates.mermaid), and [`gitops_deployment.mermaid`](architecture/gitops_deployment.mermaid) in that order.
- **Reverse-engineering legacy systems** — see the [archaeology pipeline](architecture/archaeology_pipeline.mermaid) and [adopt guide](adopt.md).
- **CLI flag reference** — see [`cli_reference.md`](cli_reference.md).
- **MCP integration** — see [`mcp_guide.md`](mcp_guide.md) and [`crisol_gateway.mermaid`](architecture/crisol_gateway.mermaid).
- **All binding decisions** — see [`adr/index.md`](adr/index.md).
