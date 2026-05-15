# CLI Reference

Cornerstone is a dual-mode CLI. The mode — **factory** or **runtime** — is detected
automatically by walking the directory tree upward from the current working directory:

- **Factory mode**: active when no `.cornerstone` file is found. Commands create and
  manage projects.
- **Runtime mode**: active when a `.cornerstone` file is found. Commands operate on the
  current project (skills, agents, telemetry, ADRs, gates).

Force the mode explicitly when you need to override auto-detection:

```bash
cornerstone --mode factory new --starter api --name billing-service
cornerstone --mode runtime status
```

---

## Global Flags

These flags are accepted by every command:

| Flag | Description |
|---|---|
| `--mode {factory,runtime}` | Force a specific mode, bypassing auto-detection |
| `--debug` | Enable verbose logging (writes to stderr) |
| `--version` | Print version and exit |
| `--help`, `-h` | Print help for the current command and exit |

---

## Factory Mode Commands

Factory mode is active when you run `cornerstone` outside a generated project (no
`.cornerstone` in the directory tree).

### `cornerstone new`

Scaffolds a new project from a starter archetype, or creates/evolves an agent skill.

```
cornerstone new [SUBTYPE] [--starter NAME] [--name NAME] [--output-dir DIR] [--list]
```

**Subtypes:**

| Subtype | Description |
|---|---|
| *(none)* | Scaffold a new project from a starter |
| `agent` | Create or evolve an agent skill (see below) |
| `rtk` | Scaffold an RTK token-compression project (shorthand for `--starter rtk`) |

**Project scaffolding flags:**

| Flag | Default | Description |
|---|---|---|
| `--starter NAME`, `-s NAME` | `base` | Starter archetype |
| `--name NAME`, `-n NAME` | prompted | Project display name |
| `--output-dir DIR`, `-o DIR` | `.` | Parent directory for the generated project |
| `--list`, `-l` | — | List available starters and exit |

**Examples:**

```bash
# Interactive — prompts for project name
cornerstone new

# Specify everything
cornerstone new --starter api --name billing-service

# Generate into a specific parent directory
cornerstone new --starter pipeline --name etl-jobs --output-dir /projects

# List starters without generating
cornerstone new --list
```

**Artifacts written** (via `post_gen_project.py`):

- `<name>/.cornerstone` — marker file with starter, capabilities, agents_repo, agents_ref.
- `<name>/.env` — scaffold with empty variable names ([ADR-0006](../adr/ADR-0006-env-scaffold-and-secrets-at-generation-time.md)).
- `<name>/.mcp.json` — MCP pointer for the runtime tooling.
- `<name>/.agents/skills/` — populated by the automatic `cornerstone sync` run.
- `<name>/.github/workflows/` — `ci.yml`, `build.yml`, `docs.yml`.
- `<name>/docs/adr/index.md` — ADR index template.
- Pre-commit hooks installed.
- `adrs` git branch created (ADR-0085 ledger).

---

### `cornerstone new agent`

Creates or evolves an agent skill using an LLM
([ADR-0030](../adr/ADR-0030-agentic-skill-evolution.md)).

```
cornerstone new agent SKILL_NAME [--evolve PATH] [--eval-only] [--skills-root PATH]
```

| Flag | Description |
|---|---|
| *(no extra flags)* | Create a new skill: LLM writes `SKILL.md`, `soul.md`, `evals.json` |
| `--evolve PATH` | Propose an evolution: LLM scores old vs new and returns ACCEPT/REJECT/SPECIATE |
| `--eval-only` | Generate new eval cases for existing SKILL.md without modifying it |
| `--skills-root PATH` | Override the skills root (default: `.agents/skills/`) |

**Examples:**

```bash
# Create a new skill from scratch
cornerstone new agent payment-validator

# Propose an updated SKILL.md and let the gate decide
cornerstone new agent payment-validator --evolve /tmp/payment-validator-v2.md

# Add eval coverage without changing the skill definition
cornerstone new agent payment-validator --eval-only
```

---

### `cornerstone starters`

Lists all available starter archetypes with descriptions.

```bash
cornerstone starters
```

Expected output:

```
base         Minimal hexagonal skeleton. Domain, ports, adapters. ADR-first.
cli          Dual-mode CLI with fastmcp adapter. Typer/Click entrypoint.
api          FastAPI microservice. PostgreSQL + Alembic migrations.
mcp          MCP-only server. No CLI overhead.
pipeline     Kedro batch/streaming pipeline. MCP-exposed nodes.
archaeology  Legacy reverse-engineering. Produces verified BDD specs.
agents       Skill repository with evals, soul.md, ADR gate.
rtk          RTK token-compression integration (ADR-0083).
```

---

### `cornerstone mcp` (factory)

In factory mode, `cornerstone mcp` manages the factory-level MCP server configuration.
This is distinct from the runtime `mcp` command.

```bash
cornerstone mcp list      # Show registered factory MCP tools
cornerstone mcp status    # Check factory MCP server connectivity
```

---

## Runtime Mode Commands

Runtime mode is active when a `.cornerstone` marker is found. All commands operate on
the current project.

### `cornerstone init`

Initializes or re-initializes the runtime environment for the current project. Safe to
run on an existing project — it is idempotent.

```bash
cornerstone init
```

What it does:

1. Reads `.cornerstone` to determine starter, capabilities, and agents_repo.
2. Ensures `.agents/skills/` structure matches declared capabilities.
3. Updates `AGENTS.md` with the current skill manifest.
4. Writes or refreshes `.mcp.json`.
5. Runs `cornerstone sync` if skills are missing.

**When to run:** After pulling a teammate's changes that added a capability to
`.cornerstone`, or after a failed `cornerstone new` generation.

---

### `cornerstone status`

Prints a health summary for the current project.

```bash
cornerstone status
```

Expected output:

```
cornerstone status
  project    : billing-service
  starter    : api
  version    : 0.x.x
  capabilities: common, api
  agents_repo: github.com/deagentic/cornerstone-agents @ main
  sync       : up-to-date (2026-05-14T09:00:00Z)
  doctor     : OK
  pre-commit : installed
  adrs branch: exists
```

Exit code 0 means healthy. Exit code 1 means at least one check failed; run
`cornerstone doctor --fix`.

---

### `cornerstone doctor`

Diagnoses common runtime problems and optionally fixes them.

```bash
cornerstone doctor          # Diagnose only
cornerstone doctor --fix    # Diagnose and attempt automated fixes
```

| Check | What it inspects | `--fix` action |
|---|---|---|
| `.cornerstone` present | Marker file exists and is valid YAML | None (requires re-generation) |
| Skills completeness | All declared capabilities have skills in `.agents/skills/` | Runs `cornerstone sync` |
| Pre-commit hooks | `.git/hooks/pre-commit` exists and points to pre-commit | Runs `pre-commit install` |
| `.env` parity | All scaffold variables from `.cornerstone` are present | Appends missing variable lines |
| `adrs` branch | Ledger branch exists in the local repo | Runs `git branch adrs` |

Example `--fix` session:

```bash
$ cornerstone doctor --fix
[WARN] .agents/skills/api/ missing — running sync ...
[OK]   pre-commit hooks installed
[WARN] .env missing SQUIT_API_KEY — appending scaffold line ...
[OK]   adrs branch exists
Doctor complete. 2 issues fixed.
```

---

### `cornerstone sync`

Synchronizes agent skills from the remote agents repository into `.agents/skills/`.
Uses git sparse-checkout to fetch only the capabilities declared in `.cornerstone`
([ADR-0031](../adr/ADR-0031-composable-capabilities-cli-migration.md)).

```bash
cornerstone sync                        # Sync to current agents_ref
cornerstone sync --upgrade              # Bump agents_ref to latest tag and sync
cornerstone sync --capabilities cli,api # Override capabilities for this run
cornerstone sync --local /path/to/repo  # Offline sync from local agents repo clone
```

| Flag | Description |
|---|---|
| `--upgrade` | Updates `agents_ref` in `.cornerstone` to the latest published tag before syncing |
| `--capabilities LIST` | Comma-separated capability list, overrides `.cornerstone` for this run |
| `--local PATH` | Use a local clone of the agents repository (no network access required) |
| `--dry-run` | Print what would be fetched without writing to disk |

**How sync works (abbreviated):**

1. Reads `agents_repo` and `agents_ref` from `.cornerstone`.
2. Runs `git clone --depth=1 --filter=blob:none --sparse <agents_repo>` into
   `.agents/_repo/` (cache).
3. Runs `git sparse-checkout set common/ capabilities/<cap>/` for each declared
   capability.
4. Infers integration overlays (e.g., if both `cli` and `mcp` are declared, fetches
   `integrations/cli+mcp/`).
5. For each new `SKILL.md` found, compares against the installed version:
   - **First install**: copies directly, no gate.
   - **Subsequent**: runs the eval gate (ACCEPT / REJECT / SPECIATE).

Full details in [`./starters-and-skills.md`](./starters-and-skills.md).

---

### `cornerstone config`

Reads and writes CLI configuration stored in `~/.cornerstone/config` (global) and
`.cornerstone` (project-level).

```bash
cornerstone config set-url <url>          # Set Cornerstone Server URL
cornerstone config get-url                # Print current server URL
cornerstone config --provider gemini      # Set default LLM provider for this project
cornerstone config --provider claude      # Switch to Claude as the LLM provider
cornerstone config show                   # Dump all config (global + project)
```

**LLM provider options:**

| Provider | Environment variable consulted |
|---|---|
| `gemini` (default) | `GEMINI_API_KEY` or Application Default Credentials |
| `claude` | `ANTHROPIC_API_KEY` |

The provider affects eval gate scoring (`cornerstone sync`), `cornerstone eval`, and
`cornerstone new agent`. It is stored in `.cornerstone` under `agent_provider`.

---

### `cornerstone flow`

Manages Gitflow branches with semantic version awareness
([ADR-0020](../adr/ADR-0020-agentic-semantic-versioning.md)).

```bash
cornerstone flow feature start <name>     # Create feature/<name> from staging
cornerstone flow feature finish <name>    # Merge feature/<name> → staging; delete local
cornerstone flow feature publish <name>   # Push feature/<name> to origin

cornerstone flow release start <version>          # Create release/<version>
cornerstone flow release start --bump minor       # Auto-bump minor and create branch
cornerstone flow release finish <version>         # Merge → main + staging; tag
cornerstone flow release publish <version>        # Push release branch to origin

cornerstone flow hotfix start <version>   # Create hotfix/<version> from main
cornerstone flow hotfix finish <version>  # Merge → main + staging; tag
cornerstone flow hotfix publish <version> # Push hotfix branch to origin

cornerstone flow tag latest               # Print latest semver tag
cornerstone flow tag bump major           # Print next major version string
cornerstone flow tag bump minor           # Print next minor version string
cornerstone flow tag bump patch           # Print next patch version string
```

**Example: start a feature**

```bash
$ cornerstone flow feature start add-invoice-export
Switched to branch 'feature/add-invoice-export'
Branch tracks: origin/staging
```

**Example: bump and release**

```bash
$ cornerstone flow release start --bump minor
Current version: 1.4.2
Next version:    1.5.0
Created branch:  release/1.5.0

$ cornerstone flow release finish 1.5.0
Merged release/1.5.0 → main
Merged release/1.5.0 → staging
Tagged v1.5.0
Deleted local branch release/1.5.0
```

---

### `cornerstone adr`

Manages Architecture Decision Records.

```bash
cornerstone adr new "<title>"         # Create next-numbered ADR from template
cornerstone adr list                  # List all ADRs in docs/adr/
cornerstone adr show ADR-NNNN        # Print a specific ADR
cornerstone adr link ADR-NNNN ADR-MMMM   # Add a supersedes/extends link between ADRs
```

**Example: create an ADR**

```bash
$ cornerstone adr new "Switch database driver to asyncpg"
Created: docs/adr/ADR-0091-switch-database-driver-to-asyncpg.md
Remember: commit this to the 'adrs' branch before creating a feature branch.
```

The generated file follows MADR format with required sections: Context, Decision,
Status, Consequences. See the full ADR-first workflow in
[`./governance-and-telemetry.md`](./governance-and-telemetry.md).

---

### `cornerstone eval`

Runs the eval gate against a specific skill in the local project
([ADR-0028](../adr/ADR-0028-cornerstone-eval-command.md)).

```bash
cornerstone eval <skill-name>                          # Run evals for a skill
cornerstone eval <skill-name> --provider claude        # Override LLM provider
cornerstone eval <skill-name> --update-evals           # Append new eval cases after pass
cornerstone eval <skill-name> --report-only            # Print scores without updating state
```

| Flag | Description |
|---|---|
| `--provider PROVIDER` | Override the LLM provider for this eval run |
| `--update-evals` | If the skill passes, generate additional eval cases and append them |
| `--report-only` | Run evals and print scores, but do not write results to disk |

**Example:**

```bash
$ cornerstone eval code-reviewer
Loading: .agents/skills/common/code-reviewer/
  soul.md         : OK
  evals.json      : 5 cases
Running A/B scoring with gemini-1.5-flash...
  eval-1 (bug detection)   : new=0.91  old=0.88
  eval-2 (security check)  : new=0.87  old=0.90
  eval-3 (ADR compliance)  : new=0.95  old=0.93
  eval-4 (hexagonal check) : new=0.89  old=0.85
  eval-5 (edge case)       : new=0.92  old=0.91
Result: ACCEPT (new avg=0.908 >= threshold=0.85)
```

---

### `cornerstone adopt`

Applies Cornerstone governance to an existing (non-generated) repository — a brownfield
adoption workflow. Documented fully in `docs/adopt.md`.

```bash
cornerstone adopt [--starter NAME] [--dry-run] [--skip-hooks]
```

| Flag | Description |
|---|---|
| `--starter NAME` | Starter to use as the governance template (default: `base`) |
| `--dry-run` | Print what would be changed without writing anything |
| `--skip-hooks` | Skip pre-commit hook installation (useful if hooks are managed separately) |

**Example:**

```bash
cd legacy-monolith
cornerstone adopt --starter api --dry-run
# Review planned changes, then:
cornerstone adopt --starter api
```

`adopt` writes `.cornerstone`, installs pre-commit hooks, adds `.agents/` and `docs/adr/`,
and runs `cornerstone sync`. It does not modify your existing source tree.

---

### `cornerstone rtk`

Manages the RTK (Rust Token Killer) token-compression proxy
([ADR-0083](../adr/ADR-0083-mandatory-rtk.md)).

```bash
cornerstone rtk install [--method binary|cargo|local] [--version VER] [--dest PATH]
cornerstone rtk init    [--scope project|global] [--dry-run]
cornerstone rtk status  [--json]
cornerstone rtk uninstall [--scope project|global] [--remove-binary]
```

| Subcommand | Description |
|---|---|
| `install` | Download and install the RTK binary |
| `init` | Activate RTK for the current session or globally |
| `status` | Show current RTK integration state |
| `uninstall` | Deactivate RTK and optionally remove the binary |

**Example — install and activate:**

```bash
# Install prebuilt binary
cornerstone rtk install --method binary --version 0.4.2 --verify-sha256 <hex>

# Activate for this project
cornerstone rtk init --scope project
source activate_rtk.sh

# Verify
cornerstone rtk status
```

---

### `cornerstone emit-event`

Fires a telemetry event to the configured receiver. Used by CI workflows
(`ci.run` events) and can be called directly by agents or scripts.

```bash
cornerstone emit-event \
  --event-type ci.run \
  --project-slug billing-service \
  --payload '{"branch":"feature/add-invoice","result":"pass","duration_s":45}'
```

| Flag | Description |
|---|---|
| `--event-type TYPE` | One of: `skill.invoked`, `tool.executed`, `ci.run`, `knowledge.used`, `knowledge.created`, `project.generated` |
| `--project-slug SLUG` | Project identifier (defaults to the current directory name) |
| `--payload JSON` | JSON string with event-specific fields |
| `--schema-version VER` | Schema version (default: `1.0`) |

Telemetry is fire-and-forget with a 3-second timeout. If `AGENTIC_TELEMETRY_URL` is
not set, this command is a no-op. See [`./governance-and-telemetry.md`](./governance-and-telemetry.md)
for receiver setup.

---

### `cornerstone mcp` (runtime)

In runtime mode, `cornerstone mcp` manages the project-local MCP server configuration
and exposes the runtime knowledge tools.

```bash
cornerstone mcp list      # List MCP tools registered in .mcp.json
cornerstone mcp status    # Check connectivity to each registered MCP server
cornerstone mcp add <url> # Register an additional MCP server
cornerstone mcp remove <name>  # Remove a registered MCP server
```

The `.mcp.json` file is written at generation time and points to the Cornerstone Runtime
MCP server, which exposes tools including `kdb_search`, `kdb_get_project_context`,
`kdb_get_org_adr`, and `kdb_list_patterns`.

---

### `cornerstone version`

Prints the installed Cornerstone version.

```bash
cornerstone version
# cornerstone 0.53.4
```

---

## CI Gate Commands

These commands are invoked by pre-commit hooks and GitHub Actions. You can call them
manually for debugging.

### `cornerstone adr-gate`

Enforces the ADR-First mandate. Checks whether a committed structural change is
accompanied by an ADR in the same commit or in the `adrs` branch ledger
([ADR-0068](../adr/ADR-0068-adr-gate-hotfix-exemption-and-precommit-enforcement.md)).

```bash
cornerstone adr-gate \
  --changed-files "src/billing_service/domain/invoice.py" \
  --new-files "docs/adr/ADR-0091-switch-database-driver-to-asyncpg.md" \
  --commit-message "feat(domain): add invoice export logic"
```

| Flag | Description |
|---|---|
| `--changed-files FILES` | Space-separated modified file paths |
| `--new-files FILES` | Space-separated new file paths in the commit |
| `--commit-message MSG` | Commit message (checked for `[skip-adr]` token) |
| `--skip-adr` | Force bypass (writes to `.adr-gate-bypasses.log` and telemetry) |

Branches `adrs` and `hotfix/*` are automatically exempt.

---

### `cornerstone gitflow-gate`

Validates that the current branch name follows Gitflow conventions.

```bash
cornerstone gitflow-gate
```

Valid branch names: `main`, `staging`, `feature/*`, `release/*`, `hotfix/*`, `adrs`.

---

### `cornerstone semver-gate`

Validates that the version in `pyproject.toml` is a valid semver string and is
consistent with the branch name on release and hotfix branches.

```bash
cornerstone semver-gate
```

---

### `cornerstone commit-gate`

Validates commit messages against Conventional Commits and the Atomic Commit policy
([ADR-0014](../adr/ADR-0014-atomic-commit-policy.md)).

```bash
cornerstone commit-gate .git/COMMIT_EDITMSG        # Called by git commit-msg hook
cornerstone commit-gate --message "feat: add VAT"  # Manual check
```

---

### `cornerstone gitops-gate`

Inspects pending shell commands for dangerous git/gh operations and warns or blocks
them. Reads the command from `$ARGUMENTS` (set by the agent harness). Used as a
`PreToolUse[Bash]` hook in `.claude/settings.json`.

```bash
cornerstone gitops-gate
```

To intentionally bypass for a specific command, append `[skip-gitops]` to the command
string. The bypass is logged to `.gitops-gate.log`.

---

## Artifact Summary

| Command | Artifacts written or modified |
|---|---|
| `new` | `<name>/.cornerstone`, `.env`, `.mcp.json`, `.agents/skills/`, `.github/workflows/`, `docs/adr/` |
| `new agent` | `.agents/skills/<cap>/<name>/SKILL.md`, `soul.md`, `evals.json`; updates `AGENTS.md` |
| `init` | `.mcp.json`, `AGENTS.md` |
| `sync` | `.agents/skills/*`, `AGENTS.md` |
| `sync --upgrade` | `.cornerstone` (updates `agents_ref`), `.agents/skills/*`, `AGENTS.md` |
| `config --provider` | `.cornerstone` (`agent_provider` field) |
| `config set-url` | `~/.cornerstone/config` |
| `flow feature start` | local git branch |
| `flow release finish` | merge commits on `main` and `staging`; git tag |
| `adr new` | `docs/adr/ADR-NNNN-<slug>.md` |
| `emit-event` | HTTP POST to `AGENTIC_TELEMETRY_URL` |
| `adopt` | `.cornerstone`, `.agents/skills/`, `docs/adr/`, `.pre-commit-config.yaml` |
| `rtk init` | `activate_rtk.sh` (project scope) or shell profile (global scope) |
| `adr-gate` (bypass) | `.adr-gate-bypasses.log` |
| `gitops-gate` (bypass) | `.gitops-gate.log` |
