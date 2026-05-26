# CLI Reference

The Cornerstone CLI is a dual-mode, context-aware tool. Its behavior changes automatically
depending on whether you run it outside or inside a generated project.

- **Factory Mode:** Active when a `starters.yml` file is found walking upward from the current
  directory. Acts as a scaffold factory.
- **Runtime Mode:** Active when a `.cornerstone` marker file is found walking upward from the
  current directory. Acts as a runtime toolkit and agent knowledge server.

You can override auto-detection with the global `--mode` flag:

```bash
cornerstone --mode factory new --starter api --name my-service
cornerstone --mode runtime status
```

---

## Factory Commands

These commands are primarily available when `cornerstone` is run outside a generated project.

### `cornerstone new`

Scaffolds a new project from a selected starter, or creates/evolves an agent skill.

```
cornerstone new [SUBTYPE] [--starter NAME] [--name NAME] [--output-dir DIR] [--list]
```

**Subtypes:**

| Subtype | Description |
|---------|-------------|
| *(none)* | Scaffold a new project — prompts for `project name` if `--name` is omitted |
| `agent` | Create or evolve an agent skill (see `new agent` below) |
| `rtk` | Scaffold a new RTK filters project (shortcut for `--starter rtk`) |

**Project scaffolding options:**

| Flag | Description |
|---|---|
| `--starter NAME`, `-s NAME` | Starter archetype (default: `base`) |
| `--name NAME`, `-n NAME` | Project display name (prompts if omitted) |
| `--output-dir DIR`, `-o DIR` | Output directory (default: current directory) |
| `--list`, `-l` | List available starters without scaffolding |

After scaffolding, `cornerstone sync` runs automatically to pull the relevant agent skills.

**Examples:**

```bash
# Interactive — prompts for project name
cornerstone new

# Scaffold a specific starter
cornerstone new --starter api --name billing-service
cornerstone new --starter pipeline --name dbt-pipeline

# List available starters
cornerstone new --list
```

---

### `cornerstone new agent`

Creates or evolves an agent skill using an LLM (ADR-0030).

```
cornerstone new agent SKILL_NAME [--evolve PATH] [--eval-only] [--skills-root PATH]
```

| Flag | Description |
|---|---|
| *(none)* | Create a new skill from scratch — LLM writes `SKILL.md`, `soul.md`, and initial `evals.json` |
| `--evolve PATH` | Propose a new `SKILL.md`; LLM decides accept / reject / speciate |
| `--eval-only` | Generate new evals for uncovered behaviors without changing `SKILL.md` |
| `--skills-root PATH` | Override the skills directory (default: `.agents/skills/`) |

**LLM provider for skill creation** is resolved via ADR-0053 (env vars > `.cornerstone` > defaults):

| Variable | Default |
|---|---|
| `CORNERSTONE_AGENT_PROVIDER` | `claude` |
| `CORNERSTONE_AGENT_MODEL` | `claude-opus-4-6` |

**Examples:**

```bash
# Create a new skill from scratch
cornerstone new agent data-lineage-expert

# Propose an evolution and let the LLM decide accept / reject / speciate
cornerstone new agent bdd-writer --evolve /tmp/bdd-writer-v2.md

# Generate evals only (also called by eval gate during sync)
cornerstone new agent code-reviewer --eval-only
```

---

### `cornerstone starters`

Lists all available project starters with their descriptions.

```
cornerstone starters
```

---

### `cornerstone mcp` (Factory)

Starts the Factory MCP server, exposing scaffolding tools via stdio for agents.

```
cornerstone mcp
```

---

### `cornerstone version`

Prints the installed Cornerstone version.

```
cornerstone version
```

---

## Lodge Server Commands

<!-- [skip-adr] governed by ADR-0089 — Lodge is the Cornerstone platform server -->

These commands connect the CLI to a running Lodge instance (`deagentic/lodge`).
Lodge is the CornerStone Server that enables `cornerstone new`, authentication, and MCP registration.
To self-host Lodge, see [`services/cornerstone-server/`](https://github.com/deagentic/cornerstone/tree/main/services/cornerstone-server). [skip-adr]

### `cornerstone login`

Authenticates with a Lodge instance and stores credentials locally.

```
cornerstone login [--server-url URL] [--no-browser]
```

| Flag | Description |
|---|---|
| `--server-url URL` | Lodge instance URL (e.g. `https://lodge.example.com`). Falls back to `CORNERSTONE_SERVER_URL` env or `~/.cornerstone/credentials`. |
| `--no-browser` | Headless/terminal mode — paste the API key with no echo (FM-13 mitigation). |

Credentials are saved to `~/.cornerstone/credentials` with `chmod 600`.

```bash
# First-time setup pointing at your self-hosted Lodge
cornerstone login --server-url https://lodge.example.com

# Re-authenticate (refreshes API key)
cornerstone login

# Headless mode (no browser, e.g. CI)
cornerstone login --server-url https://lodge.example.com --no-browser
```

---

## Runtime Commands

These commands are available when `cornerstone` is run inside a generated project (detected via `.cornerstone` marker).

### `cornerstone init`

Writes (or refreshes) the `.cornerstone` marker in the current directory, and creates a
minimal `AGENTS.md` if one does not exist. Idempotent — safe to run on an already-initialized project.

```
cornerstone init
```

The `.cornerstone` marker stores the project's runtime configuration (see [Architecture](general_architecture.md#schema-del-marker-cornerstone) for the full schema).

---

### `cornerstone status`

Performs a comprehensive readiness check for the current project.

```
cornerstone status [--json]
```

| Flag | Description |
|---|---|
| `--json` | Output machine-readable JSON |

Validates:
- `.env` completeness (all required variables set)
- Observability service reachability (`AGENTIC_TELEMETRY_URL`)
- GitHub CLI authentication (`gh auth status`)
- Agent skills sync freshness (`.agents/skills/` vs. remote ref)

---

### `cornerstone adopt`

Adopts a brownfield (existing) project into Cornerstone governance (ADR-0055).

```
cornerstone adopt [PATH] [--plan-only] [--yes] [--branch NAME]
```

| Flag | Description |
|---|---|
| `PATH` | Path to the project to adopt (default: current directory) |
| `--plan-only` | Run Phases 1–2 only (archaeology + target design) and print the migration plan without writing any files |
| `--yes`, `-y` | Non-interactive: auto-approve Phase 3 and apply Phase 5 immediately |
| `--branch NAME` | Git branch name for the adoption (default: `adopt/<project-name>`) |

See the full [Brownfield Adoption Guide](adopt.md) for the 5-phase pipeline and gate graduation process.

**Examples:**

```bash
# Analyze and print the migration plan (no changes)
cornerstone adopt ./my-legacy-app --plan-only

# Full adoption, interactive
cornerstone adopt ./my-legacy-app

# Non-interactive (CI / scripted environments)
cornerstone adopt ./my-legacy-app --yes
```

---

### `cornerstone config`

Configures the active agent provider and model stored in `.cornerstone` (ADR-0053).

```
cornerstone config [--provider {claude,gemini}] [--model MODEL] [--fallback {true,false}]
```

| Flag | Description |
|---|---|
| `--provider {claude,gemini}` | Set the primary LLM provider |
| `--model MODEL` | Set the primary LLM model (e.g., `claude-sonnet-4-6`) |
| `--fallback {true,false}` | Enable/disable automatic provider fallback |

Values are written to `.cornerstone` and take precedence over defaults but are overridden by
environment variables `CORNERSTONE_AGENT_PROVIDER` and `CORNERSTONE_AGENT_MODEL`.

**Example:**

```bash
cornerstone config --provider gemini --model gemini-2.5-pro --fallback true
```

---

### `cornerstone sync`

Pulls the latest agent skills from the shared `cornerstone-agents` repository.

```
cornerstone sync [--upgrade] [--local PATH] [--capabilities CAP,...] [--quiet]
```

| Flag | Description |
|---|---|
| *(none)* | Sync declared capabilities from remote repo (fast-path: no-op if cache is current) |
| `--upgrade` | Bump `agents_ref` to the latest tag, then sync |
| `--local PATH` | Sync from a local agents repo path (offline / dev workflow) |
| `--capabilities CAP,...` | Override declared capabilities for this run (comma-separated) |
| `--quiet` | Suppress progress output |

Reads `.cornerstone` for declared capabilities, performs a git sparse-checkout of only the
relevant skill directories, then copies them into `.agents/skills/`. For skills that already
exist locally, the **eval gate** runs automatically — new versions are only accepted if they
score at least as well as the old version on existing evals. Regressions are rejected.
Genuinely new behaviors trigger **speciation** (two specialized sub-agents are created).

**Examples:**

```bash
# Sync all declared capabilities (fast-path: skips fetch if already up-to-date)
cornerstone sync

# Sync offline from a local clone of cornerstone-agents
cornerstone sync --local ~/cornerstone-agents --capabilities server,archaeology

# Bump to latest tag and sync
cornerstone sync --upgrade
```

---

### `cornerstone doctor`

Runs diagnostics and optionally fixes common project issues.

```
cornerstone doctor [--fix]
```

| Flag | Description |
|---|---|
| `--fix` | Apply fixes automatically |

<!-- [skip-adr] governed by ADR-0089 — Lodge reachability check added to doctor -->
Checks: system dependencies, Claude Code hook configuration (`type: "command"` validation),
`.env` completeness, RTK installation state (if `rtk.enabled: true` in `.cornerstone`),
project adoption stage, and **Lodge server reachability** (if `CORNERSTONE_SERVER_URL` or
`~/.cornerstone/credentials` is set — hits `/v1/healthz` with a 2-second timeout).

---

### `cornerstone upgrade`

Checks for Cornerstone CLI updates and upgrades the package via pip.

```
cornerstone upgrade [--branch NAME] [--check] [--yes]
```

| Flag | Description |
|---|---|
| `--branch NAME` | Branch to upgrade from (default: `staging`) |
| `--check` | Only check for updates without installing |
| `--yes`, `-y` | Auto-approve the update (non-interactive mode) |

---

### `cornerstone update`

Updates the project based on the latest starter template.

```
cornerstone update [--dry-run]
```

| Flag | Description |
|---|---|
| `--dry-run` | Show what would be updated without writing any files |

Generates a fresh copy of the project using the same starter and variables, compares it with
the current project, and applies infrastructure updates (GitHub workflows, tools, etc.) while
preserving user code.

---

### `cornerstone eval`

Runs the swarm evaluation sandbox to functionally test agent behaviors end-to-end.

```
cornerstone eval [--legacy-app PATH] [--dry-run] [--model MODEL] [--starter STARTER]
```

| Flag | Description |
|---|---|
| `--legacy-app PATH` | Path to legacy app sandbox (default: `tests/fixtures/legacy_app`) |
| `--dry-run` | Print the swarm command without executing |
| `--model MODEL` | Override LLM model |
| `--starter STARTER` | Starter to evaluate: `base|api|cli|mcp|pipeline|archaeology|agents|all` (default: `base`) |

---

### `cornerstone emit-event`

Fires a `ci.run` telemetry event to the observability service.

```
cornerstone emit-event [OPTIONS]
```

| Flag | Default | Description |
|---|---|---|
| `--adr-gate-passed` | `false` | Whether the ADR gate passed |
| `--tests-passed` | `false` | Whether tests passed |
| `--lint-passed` | `false` | Whether lint passed |
| `--run-id` | `""` | CI run identifier |
| `--ref` | `""` | Git ref (branch or tag) |
| `--commit-sha` | `""` | Git commit SHA |
| `--duration-ms` | `0` | Run duration in milliseconds |
| `--workflow` | `CI` | Workflow name |

Typically called from `.github/workflows/ci.yml` via `tools/emit_ci_event.py`.

---

### `cornerstone mcp` (Runtime)

Starts the Runtime MCP Knowledge Server, providing agents with structured access to ADRs,
conventions, skills, and tools over stdio.

```
cornerstone mcp
```

---

## ADR Management Commands

### `cornerstone adr`

Manages Architecture Decision Records in the project.

```
cornerstone adr {init,new,list,refresh,supersede} [OPTIONS]
```

#### `cornerstone adr init`

Initializes the ADR directory and creates `index.md`.

```bash
cornerstone adr init
```

#### `cornerstone adr new`

Creates a new ADR file with MADR frontmatter.

```bash
cornerstone adr new "My Architecture Decision Title"
```

#### `cornerstone adr list`

Lists all ADRs in the project with their number, title, status, and date.

```bash
cornerstone adr list
```

#### `cornerstone adr refresh`

Regenerates `index.md` from the current ADR files.

```bash
cornerstone adr refresh
```

#### `cornerstone adr supersede`

Marks an existing ADR as superseded by a newer one.

```bash
cornerstone adr supersede OLD_ID NEW_ID

# Example: mark ADR-0005 as superseded by ADR-0031
cornerstone adr supersede 5 31
```

---

## Git Flow Commands

### `cornerstone flow`

Git Flow wrapper for managing branches and semantic versions (ADR-0036).

```
cornerstone flow {init,feature,release,hotfix,tag} [OPTIONS]
```

#### `cornerstone flow init`

Initializes the `main` and `staging` base branches for Git Flow.

```bash
cornerstone flow init
```

#### `cornerstone flow feature`

Manages feature branches.

```bash
cornerstone flow feature start <name>        # Create feature/<name>
cornerstone flow feature finish <name>       # Merge and delete locally
cornerstone flow feature publish <name>      # Push to origin
```

#### `cornerstone flow release`

Manages release branches with optional automatic SemVer bumping.

```bash
cornerstone flow release start <version>            # Create release/<version>
cornerstone flow release start --bump minor         # Auto-bump minor version
cornerstone flow release finish <version>           # Merge to main + staging
cornerstone flow release publish <version>          # Push to origin
```

#### `cornerstone flow hotfix`

Manages hotfix branches.

```bash
cornerstone flow hotfix start <version>
cornerstone flow hotfix finish <version>
cornerstone flow hotfix publish <version>
```

#### `cornerstone flow tag`

Queries and bumps semantic version tags.

```bash
cornerstone flow tag latest           # Show the latest semver tag
cornerstone flow tag bump major       # Show the next major version
cornerstone flow tag bump minor       # Show the next minor version
cornerstone flow tag bump patch       # Show the next patch version
```

---

## CI Gate Commands

These commands are invoked by CI hooks (pre-commit, commit-msg) and GitHub Actions workflows.
They are typically not called directly by developers, but can be run manually for debugging.

### `cornerstone adr-gate`

Enforces the ADR-First policy. Blocks merges on `<library_path>/` changes unless a new ADR
exists in the same commit. Bypass with `[skip-adr]` in the commit message.

```bash
cornerstone adr-gate \
  --changed-files "library/service.py" \
  --new-files "docs/adr/ADR-0010-new-feature.md" \
  --commit-message "feat: add billing service [skip-adr]"
```

| Flag | Description |
|---|---|
| `--changed-files FILES` | Space-separated list of modified files |
| `--new-files FILES` | Space-separated list of new files in the commit |
| `--commit-message MSG` | Commit message (checked for `[skip-adr]` bypass token) |
| `--skip-adr` | Force-skip the gate (for trivial fixes) |

---

### `cornerstone gitflow-gate`

Enforces Gitflow branching conventions. Fails if the current branch name does not follow
the `feature/*`, `release/*`, `hotfix/*`, `main`, or `staging` convention.

```bash
cornerstone gitflow-gate
```

---

### `cornerstone semver-gate`

Enforces semantic versioning on release and hotfix branches. Fails if the branch version
part is not a valid semver string.

```bash
cornerstone semver-gate
```

---

### `cornerstone commit-gate`

Validates commit messages against the Conventional Commits specification and the
Atomic Commit policy (ADR-0014). Alias: `check-commit`.

```bash
cornerstone commit-gate [COMMIT_MSG_FILE]
cornerstone commit-gate --message "feat: add billing endpoint"
```

| Flag | Description |
|---|---|
| `COMMIT_MSG_FILE` | Path to the file containing the commit message (used by git hook) |
| `--message MSG`, `-m MSG` | Commit message string (for manual invocation) |

---

### `cornerstone gitops-gate`

Enforces GitOps policies defined in `tools/gitops_gate.py` (ADR-0047). Reads `$ARGUMENTS`
from the environment and delegates to the project-local gate script.

```bash
cornerstone gitops-gate
```

---

## RTK Commands

### `cornerstone rtk`

Manages the RTK (Rust Token Killer) token-compression proxy (ADR-0058).

```
cornerstone rtk {install,init,status,uninstall} [OPTIONS]
```

See the full [RTK Integration Guide](rtk.md) for installation instructions, filter
configuration, and token savings benchmarks.

#### `cornerstone rtk install`

Downloads and installs the RTK binary.

```bash
# Default: prebuilt binary to ~/.local/bin/rtk
cornerstone rtk install --method binary

# Pin to a specific version
cornerstone rtk install --method binary --version 0.4.2 --verify-sha256 <hex>

# Airgapped: from local archive
cornerstone rtk install --method local /mnt/usb/rtk-linux-x64.tar.gz --verify-sha256 <hex>

# From source (requires cargo in PATH)
cornerstone rtk install --method cargo
```

| Flag | Default | Description |
|---|---|---|
| `--method {binary,cargo,local}` | `cargo` | Installation method |
| `--version VERSION` | `latest` | RTK version to install |
| `--dest PATH` | `~/.local/bin/rtk` | Destination path for the binary |
| `--verify-sha256 HEX` | | SHA-256 hash to verify the downloaded archive |
| `--offline` | | Skip network checks |
| `--mirror URL` | | Mirror URL for airgapped environments |
| `--source PATH` | | Local binary path (for `--method local`) |

#### `cornerstone rtk init`

Activates RTK for the current session by writing an activation script.

```bash
# Project scope (recommended): writes activate_rtk.sh at project root
cornerstone rtk init --scope project

# Global scope: rewrites ~/.bashrc or ~/.zshrc
cornerstone rtk init --scope global
```

| Flag | Default | Description |
|---|---|---|
| `--scope {project,global}` | `project` | Activation scope |
| `--dry-run` | | Print changes without writing |
| `--shell SHELL` | auto-detect | `bash`, `zsh`, `fish`, or `powershell` |
| `--yes`, `-y` | | Auto-confirm (non-interactive) |

#### `cornerstone rtk status`

Shows the current RTK integration state.

```bash
cornerstone rtk status
cornerstone rtk status --json   # machine-readable output
```

#### `cornerstone rtk uninstall`

Deactivates RTK and optionally removes the binary.

```bash
cornerstone rtk uninstall --scope project
cornerstone rtk uninstall --scope project --remove-binary
```

| Flag | Default | Description |
|---|---|---|
| `--scope {project,global}` | `project` | Scope to deactivate |
| `--remove-binary` | | Also delete the RTK binary from disk |
| `--yes`, `-y` | | Auto-confirm (non-interactive) |

---

## Lodge Server Self-Hosting

<!-- [skip-adr] governed by ADR-0089 — Lodge is the Cornerstone platform server -->

The CornerStone Server is **Lodge** (`deagentic/lodge`), a self-hosted FastAPI server that
enables the full L0 onboarding flow. Without Lodge, `cornerstone login` and `cornerstone new`
operate in local-only mode (project scaffolding still works, but RBAC, FinOps, and MCP
registration are unavailable).

<!-- [skip-adr] link-only fix — no architectural change -->
See [`services/cornerstone-server/`](https://github.com/deagentic/cornerstone/tree/main/services/cornerstone-server) for the reference
`docker-compose.yml` and setup guide, and [`proposed_architecture/lodge.mermaid`](https://github.com/deagentic/cornerstone/blob/main/proposed_architecture/lodge.mermaid)
for the internal architecture diagram.

### Quick start

```bash
# Clone Lodge into your org
git clone https://github.com/deagentic/lodge my-org-lodge
cd my-org-lodge

# Or use the reference compose from this repo
cd services/cornerstone-server
cp /path/to/.env.example .env   # fill in POSTGRES_PASSWORD, GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET
docker compose up -d

# Wire the CLI
cornerstone login --server-url http://localhost:8000

# Verify connectivity
cornerstone doctor
```

### Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `CORNERSTONE_SERVER_URL` | No | Lodge URL used when `--server-url` is not passed. Falls back to `~/.cornerstone/credentials`. |
| `LODGE_URL` | No | Override for `cornerstone new` project registration (defaults to `http://localhost:8000`). |
| `LODGE_API_KEY` | No | API key for Lodge — if unset, `cornerstone new` skips project registration with a warning. |

### Architecture diagram

See [`proposed_architecture/lodge.mermaid`](https://github.com/deagentic/cornerstone/blob/main/proposed_architecture/lodge.mermaid) and
[ADR-0089](adr/ADR-0089-lodge-platform-server.md). <!-- [skip-adr] link-only fix -->
