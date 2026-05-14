# CLI Reference

The Cornerstone CLI is a dual-mode, context-aware tool. Its behavior changes automatically depending on whether you run it outside or inside a generated project.

- **Factory Mode:** Active when run outside a project. It acts as a scaffold factory.
- **Runtime Mode:** Active when run inside a project (detected via the `.cornerstone` marker file). It acts as a runtime toolkit and agent knowledge server.

---

## Factory Commands

These commands are available when `cornerstone` is run outside a generated project. They are primarily used for generating new projects and discovering archetypes.

### `cornerstone new`
Scaffolds a new project from a selected starter.
- **Usage:** `cornerstone new [--starter NAME] [--name NAME] [--output-dir DIR]`
- **Description:** Generates a project structure based on the specified archetype. It manages all templating and initial environment configuration without exposing the internal recipe engine.

### `cornerstone new agent`
Creates or evolves an agent skill using an LLM (ADR-0030).
- **Usage:** `cornerstone new agent <skill-name> [OPTIONS]`
- **Options:**

| Flag | Description |
|---|---|
| *(none)* | Create a new skill from scratch — LLM writes `SKILL.md`, `soul.md`, and initial `evals.json` |
| `--evolve PATH` | Propose a new `SKILL.md`; LLM decides accept / reject / speciate |
| `--eval-only` | Generate new evals for uncovered behaviors without changing `SKILL.md` |
| `--skills-root PATH` | Override the skills directory (default: `.agents/skills/`) |

- **Environment:**
  - `CORNERSTONE_AGENT_PROVIDER=claude` (default) or `gemini`
  - `CORNERSTONE_AGENT_MODEL` — override the model (default: `claude-opus-4-6`)

- **Example:**
```bash
# Create a new skill
cornerstone new agent data-lineage-expert

# Propose an evolution and let the LLM decide
cornerstone new agent bdd-writer --evolve /tmp/bdd-writer-v2.md

# Generate evals only (called by eval gate during sync)
cornerstone new agent code-reviewer --eval-only
```

### `cornerstone starters`
Lists all available project starters.
- **Usage:** `cornerstone starters`
- **Description:** Displays the gallery of available archetypes, including their descriptions, technology stacks, and reference implementations.

### `cornerstone mcp` (Factory)
Starts the Factory MCP (Model Context Protocol) server.
- **Usage:** `cornerstone mcp`
- **Description:** Exposes scaffolding tools via standard input/output (stdio) for agents that need to generate new projects as part of a larger workflow.

### `cornerstone version`
Prints the installed Cornerstone version.
- **Usage:** `cornerstone version`

---

## Runtime Commands

These commands are available when `cornerstone` is run inside a generated project. They provide essential health checks, telemetry emission, and enforcement of framework rules.

### `cornerstone status`
Performs a comprehensive readiness check.
- **Usage:** `cornerstone status [--json]`
- **Description:** Validates environment variables, observability configuration, GitHub authentication, and agent skill synchronization to ensure project health.

### `cornerstone emit`
Fires a telemetry event to the observability service.
- **Usage:** `cornerstone emit --event TYPE [--payload JSON]`
- **Description:** Used to securely record critical lifecycle events, errors, or custom metrics from within the project.

### `cornerstone adr check`
Enforces the ADR (Architecture Decision Record) gate.
- **Usage:** `cornerstone adr check`
- **Description:** Blocks code modifications unless they are paired with a documented and accepted ADR, ensuring strict architectural consistency.

### `cornerstone commit check`
Validates atomic commits and semantic versioning.
- **Usage:** `cornerstone commit check`
- **Description:** Ensures that all commits follow the atomic commit policy and strictly adhere to semantic versioning format gates.

### `cornerstone sync`
Pulls the latest agent skills from the shared `cornerstone-agents` repository.
- **Usage:** `cornerstone sync [OPTIONS]`
- **Options:**

| Flag | Description |
|---|---|
| *(none)* | Sync declared capabilities from remote repo (fast-path: no-op if cache is current) |
| `--upgrade` | Bump `agents_ref` to the latest tag, then sync |
| `--local PATH` | Sync from a local agents repo path (offline / dev workflow) |
| `--capabilities CAP,...` | Override declared capabilities for this run |
| `--quiet` | Suppress progress output |

- **Description:** Reads `.cornerstone` to find declared capabilities, performs a git sparse-checkout of only the relevant skill directories, then copies them into `.agents/skills/`. For skills that already exist locally, the **eval gate** runs automatically — new versions are only accepted if they score at least as well as the old version on existing evals. Regressions are rejected and the old skill is preserved. Genuinely new behaviors trigger **speciation** (two specialized sub-agents are created). See [Agentic Skill Evolution](knowledge/agentic-skill-evolution.md) for details.

- **Example:**
```bash
# Sync all declared capabilities (fast-path: skips fetch if already up-to-date)
cornerstone sync

# Sync offline from a local clone of cornerstone-agents
cornerstone sync --local ~/cornerstone-agents --capabilities server,archaeology

# Bump to latest tag and sync
cornerstone sync --upgrade
```

### `cornerstone eval`
Runs the swarm evaluation sandbox.
- **Usage:** `cornerstone eval [--dry-run] [--model MODEL]`
- **Description:** Executes agentic evaluations to functionally test and validate agent behaviors, tools, and workflows within the local project context.

### `cornerstone doctor`
Runs diagnostics and fixes common project issues.
- **Usage:** `cornerstone doctor [--fix]`
- **Description:** Inspects project configuration, environment variables, and agent skill health. Use `--fix` to automatically resolve detected issues.

### `cornerstone upgrade`
Checks for Cornerstone CLI updates and installs them.
- **Usage:** `cornerstone upgrade [--branch NAME] [--check] [--yes]`
- **Options:**

| Flag | Description |
|---|---|
| `--branch NAME` | Branch to upgrade from (default: staging) |
| `--check` | Only check for updates without installing |
| `--yes`, `-y` | Auto-approve the update (non-interactive mode) |

- **Description:** Queries the GitHub API for the latest version on the specified branch, displays the changelog, and optionally upgrades the package via pip.

### `cornerstone update`
Updates the project based on the latest starter template.
- **Usage:** `cornerstone update [--dry-run]`
- **Description:** Generates a fresh copy of the project using the same starter and variables, compares it with the current project, and applies infrastructure updates (GitHub workflows, tools, etc.) while preserving user code.

### `cornerstone mcp` (Runtime)
Starts the Runtime MCP Knowledge Server.
- **Usage:** `cornerstone mcp`
- **Description:** Provides agents with immediate, structured access to the framework's knowledge base (ADRs, conventions, skills, tools) over stdio.
