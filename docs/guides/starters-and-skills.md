# Starters and Skills

This guide covers the L1 layer of Cornerstone: the eight project starters, the
`common/` overlay that every starter inherits, the post-generation hook, the starter
contract invariants, and the complete skills sync lifecycle including the eval gate
(ACCEPT / REJECT / SPECIATE).

---

## The Eight Starters

Every Cornerstone project originates from exactly one starter archetype. The archetype
determines the source-tree shape, the pre-installed skills, and the runtime adapters.
All starters also receive the `common/` overlay (see the next section).

### `base`

The minimal hexagonal skeleton. No runtime adapters — just the layer structure,
governance tooling, and agent skills.

**Use when:** You are starting a new module that does not yet have a clear runtime
target, or when you are adopting the framework into a library codebase.

**Generated structure:**

```
my-project/
  src/
    my_project/
      domain/       # Business logic — no framework imports
      ports/        # Abstract interfaces (Python ABCs)
      adapters/     # Concrete implementations (database, HTTP, file)
  tests/
    unit/
    integration/
  docs/
    adr/
```

**Typical capabilities in `.cornerstone`:** `common`

---

### `cli`

A dual-mode CLI application: command-line interface plus an MCP server adapter, both
built on a hexagonal core. Uses Typer or Click for the CLI surface and fastmcp for the
MCP adapter.

**Use when:** You are building a developer tool, an internal CLI, or any program that
must be usable both interactively and as an agent tool.

**Additional structure over `base`:**

```
  src/
    my_project/
      adapters/
        cli/        # Typer/Click entrypoint
        mcp/        # fastmcp adapter (ADR-0025)
  tests/
    features/       # BDD .feature files
    step_defs/      # pytest-bdd step definitions
  input/
    features/       # BDD seed scenarios
```

**Typical capabilities:** `common`, `cli`

---

### `api`

A FastAPI (or Litestar) microservice with PostgreSQL and Alembic database migrations.

**Use when:** You are building an HTTP API, a microservice, or a REST/GraphQL backend.

**Additional structure over `base`:**

```
  src/
    my_project/
      adapters/
        http/       # FastAPI routes, dependency injection via ports
        db/         # SQLAlchemy models, Alembic migrations
  alembic/          # Migration scripts
  alembic.ini
```

**Typical capabilities:** `common`, `api`

---

### `mcp`

An MCP-only server — no CLI surface, no HTTP API. Exposes typed tools over the Model
Context Protocol via fastmcp.

**Use when:** You are building a pure agent tool server that will be consumed by an
agent harness (Claude Code, Gemini CLI, etc.) and needs no human-facing interface.

**Additional structure over `base`:**

```
  src/
    my_project/
      adapters/
        mcp/
          tools/    # One file per MCP tool
  catalog/
    mcp-catalog.yaml   # Tool registry (ADR-0063)
```

**Typical capabilities:** `common`, `mcp`

---

### `pipeline`

A Kedro batch or streaming pipeline with MCP-exposed nodes. Integrates dbt for SQL
transformations when needed.

**Use when:** You are building a data pipeline, an ETL job, or a machine-learning
feature pipeline that should be runnable both by humans and by orchestration agents.

**Additional structure over `base`:**

```
  conf/
    base/           # Kedro parameters and catalog
  src/
    my_project/
      nodes/        # Kedro pipeline nodes (pure functions)
      pipelines/    # Pipeline assembly
      adapters/
        mcp/        # Exposes pipeline runs as MCP tools
  data/
    01_raw/
    02_intermediate/
    03_primary/
```

**Typical capabilities:** `common`, `pipeline`

---

### `archaeology`

A project pre-configured for legacy reverse-engineering. Includes the
`problem-intake`, `retro-engineer`, `software-archeologist`, `bdd-writer`, and
`characterization-tester` skills pre-installed and enabled. Also installs the
`squit_client` library for querying the SQUIT MCP server against legacy SQL databases.

**Use when:** You are reverse-engineering a legacy system to produce verified BDD
specifications for handoff to a re-implementation team.

**Additional structure over `base`:**

```
  .agents/
    _archaeology_source/   # Read-only workbench copy of the legacy codebase
  output/
    bdd/
      features/     # Generated .feature files (status: hypothesis)
      steps/        # pytest-bdd stubs
    decompiled/     # Output of ilspycmd / CFR / decompyle3
  characterization_tests/
    REPORT.md
  context/
    run_context.md  # Confirmed architectural facts
```

**Typical capabilities:** `common`, `archaeology`

---

### `agents`

A skill repository: the upstream source for `cornerstone sync`. Contains SKILL.md
files, soul.md invariants, evals.json, and ADRs for the skills themselves.

**Use when:** Your team wants to maintain a private fork of the agents repository with
proprietary skills, or you are contributing new skills back to
`deagentic/cornerstone-agents`.

**Additional structure:**

```
  common/
    <skill-name>/
      SKILL.md
      soul.md
      evals/
        evals.json
  capabilities/
    <capability>/
      <skill-name>/
        SKILL.md
        soul.md
        evals/
          evals.json
  docs/
    adr/
```

**Typical capabilities:** `common`, `agents`

---

### `rtk`

An RTK (Rust Token Killer) token-compression integration project. Provides scaffolding
for filter configurations, benchmarks, and integration tests for the RTK proxy.

**Use when:** You are building or maintaining RTK filter sets for your organization,
per [ADR-0083](../adr/ADR-0083-mandatory-rtk.md).

**Typical capabilities:** `common`, `rtk`

---

## The `common/` Overlay

Every starter, without exception, receives the `common/` overlay merged on top of the
archetype-specific files. The overlay is applied second, so its files win when there
is a conflict.

**What `common/` always provides:**

| Path | Purpose |
|---|---|
| `.agents/skills/` | Core skills: `architect`, `code-reviewer`, `technical-writer`, `bdd-writer`, `adr-writer`, `decision-logger`, `learning-protocol` |
| `.claude/settings.json` | Claude Code harness configuration and hook bindings |
| `.gemini/` | Gemini CLI settings and hook compatibility ([ADR-0059](../adr/ADR-0013-hexagonal-architecture-standard.md)) |
| `.telemetry/` | `client.py`, `decorators.py`, `schema.py`, `otel.py`, `cost_rates.py` |
| `tools/` | `software/` and `hardware/` discovery scripts |
| `tests/` | Shared fixtures and conftest |
| `docs/adr/` + `index.md` | ADR index and MADR templates |
| `.github/workflows/` | `ci.yml`, `build.yml`, `docs.yml` |
| `pyproject.toml` | Shared dependencies, ruff config, pytest config, SonarQube reporter config |
| `.pre-commit-config.yaml` | All governance hooks pre-installed |
| `.env` | Scaffold with empty variable names |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules` | Agent runtime instructions |

This overlay guarantees that every Cornerstone project has identical governance
infrastructure regardless of its archetype.

---

## The Post-Generation Hook

After cookiecutter renders the template, `hooks/post_gen_project.py` runs. This hook
is the bridge between a raw template and a functional Cornerstone project. It executes
six steps in order:

**Step 1 — Write `.cornerstone`**

Creates the marker file that tells the CLI it is inside a Cornerstone project. Example
content for the `api` starter:

```yaml
starter: api
capabilities:
  - common
  - api
agents_repo: github.com/deagentic/cornerstone-agents
agents_ref: main
agent_provider: gemini
cornerstone_version: "0.53.4"
```

**Step 2 — Patch placeholders**

Substitutes `{{project_slug}}`, `{{package_name}}`, and other Cookiecutter variables
throughout all generated files, including ADR paths, `pyproject.toml` package names,
and `AGENTS.md` project references.

**Step 3 — Generate `.mcp.json`**

Writes the MCP configuration that points the agent harness to the Cornerstone Runtime
MCP server. The file exposes the project's runtime tools (KDB search, ADR queries,
skill invocation). For the `mcp` archetype, this step also generates
`catalog/mcp-catalog.yaml` per [ADR-0063](../adr/ADR-0063-mcp-crisol-gateway-registration.md).

**Step 4 — Create `.env` scaffold**

Writes a `.env` with all required variable names but no values, per
[ADR-0006](../adr/ADR-0006-env-scaffold-and-secrets-at-generation-time.md). Example:

```
AGENTIC_TELEMETRY_URL=
CORNERSTONE_API_KEY=
DATABASE_URL=
SQUIT_API_KEY=
```

The scaffold is committed to the repository so teammates know which variables to
populate. Real values are managed outside version control.

**Step 5 — First `cornerstone sync`**

Runs `cornerstone sync` to pull the skills declared in `.cornerstone`. On the first
install there is no eval gate — skills are copied directly into `.agents/skills/`.

**Step 6 — Git initialization**

Runs `git init`, creates the first conventional commit (`chore(init): scaffold
<name> from <starter> starter`), creates the `adrs` ledger branch (ADR-0085), and
runs `pre-commit install`.

---

## Starter Contract Invariants

Every starter, at every point in time, must satisfy five invariants. CI enforces these
via the roundtrip test ([ADR-0050](../adr/ADR-0050-policy-gate-parity-across-starters.md)):

1. **Hexagonal architecture**: `domain/` must not import from `adapters/`. Enforced by
   `check_hexagonal_structure` in pre-commit ([ADR-0013](../adr/ADR-0013-hexagonal-architecture-standard.md)).

2. **Quality gates parity**: Every starter must produce the same six SonarQube input
   reports (bandit, flake8, mypy, pylint, ruff, pytest-cov) and pass the same gate
   thresholds.

3. **Skills parity**: Every starter receives the complete agentic toolkit (all `common/`
   skills). No starter ships without `architect`, `code-reviewer`, and
   `learning-protocol`.

4. **Policy gates parity**: ADR gate, atomic-commit check, Gitflow enforcement, hexagonal
   check, and `check_public_safety` run identically in every starter's pre-commit config
   ([ADR-0050](../adr/ADR-0050-policy-gate-parity-across-starters.md)).

5. **Telemetry opt-in**: `@skill_span` and `@tool_span` decorators are importable from
   `.telemetry/decorators.py` in every starter, and `AGENTIC_TELEMETRY_URL` is present
   in the `.env` scaffold ([ADR-0003](../adr/ADR-0003-opt-in-telemetry-via-env-var.md)).

---

## Skills Sync: How `cornerstone sync` Works

Agent skills are not bundled inside the Cornerstone package. They live in the separate
`deagentic/cornerstone-agents` repository (or your organization's fork) and are pulled
into your project on demand. This separation allows skills to evolve independently of
the CLI.

### What the `.cornerstone` marker declares

```yaml
capabilities:
  - common
  - api
agents_repo: github.com/deagentic/cornerstone-agents
agents_ref: main          # or a tag like v1.2.0, or a full SHA
agent_provider: gemini    # LLM provider for eval gate scoring
```

### The sync sequence

**1. Fetch (sparse-checkout)**

```bash
git clone --depth=1 --filter=blob:none --sparse \
  https://github.com/deagentic/cornerstone-agents \
  .agents/_repo/

git -C .agents/_repo sparse-checkout set \
  common/ \
  capabilities/api/
```

The `_repo/` directory is a local cache. Only the declared capability paths are
downloaded.

**2. Integration inference**

If two capabilities both have an integration overlay (e.g., `cli` + `mcp` →
`integrations/cli+mcp/`), the sync engine auto-detects and fetches those overlays.

**3. Compare against installed skills**

For each `SKILL.md` found in the fetched cache, the engine compares it to the
currently installed version in `.agents/skills/<cap>/<skill-name>/SKILL.md`:

- **No installed version** (first install): copy directly. No gate.
- **Identical to installed**: skip.
- **Different from installed**: run the eval gate.

---

## The Eval Gate: ACCEPT / REJECT / SPECIATE

When an incoming skill version differs from the installed one, the eval gate runs to
decide whether the new version is an improvement, a regression, or an expansion.

### Inputs

| File | Role |
|---|---|
| `soul.md` | Invariant constraints: what the skill must always do |
| `evals.json` | Test cases with inputs, expected outputs, and pass/fail criteria |
| Old `SKILL.md` | Currently installed skill definition |
| New `SKILL.md` | Incoming skill definition from the agents repository |

### Decision logic

**Step 1 — Soul invariant check**

The LLM reads `soul.md` alongside the new `SKILL.md` and checks whether the new
definition violates any invariant stated in `soul.md`. A violation results in
**REJECT** immediately — no A/B scoring is needed.

Example `soul.md` excerpt:

```markdown
# Soul Invariants for code-reviewer

- MUST always check for OWASP Top 10 vulnerabilities.
- MUST always verify that any new dependency has an explicit ADR.
- MUST NEVER approve a PR that reduces test coverage below the project threshold.
- MUST flag hexagonal architecture violations as blocking, not advisory.
```

**Step 2 — A/B scoring**

The LLM evaluates both the old and new skill definitions against every case in
`evals.json`. Each case receives a score in `[0, 1]`. Cases marked `critical: true`
must pass (score ≥ threshold) or the result is **REJECT**.

**Step 3 — Verdict**

| Condition | Result |
|---|---|
| Soul invariant violated | REJECT |
| Any critical eval fails | REJECT |
| `new_avg >= min_pass_rate` (configurable, default 0.85) | ACCEPT |
| `new_avg < min_pass_rate` AND new skill covers behaviors old skill does not | SPECIATE |
| `new_avg < min_pass_rate` AND no new behaviors | REJECT |

### ACCEPT

The new skill overwrites the installed version. The gate logs the before/after scores
and commits the change to `.agents/skills/`.

### REJECT

The installed skill is kept. The gate prints the reason (soul violation, failing eval
case, or low average score) and suggests a correction path to the skill author.

### SPECIATE

Speciation occurs when the new version is not strictly better (lower average score)
but expands the skill's behavior surface (covers cases the old version does not). The
engine creates two sub-skills:

- `<name>-classic`: the old version, preserved exactly.
- `<name>-extended`: the new version, installed alongside.

A pull request is opened against the `agents_repo` with the new sub-skill definitions:

```
feat(agents): speciate code-reviewer → code-reviewer-classic + code-reviewer-extended

The extended variant adds SSRF detection (eval-7) at the cost of reduced
average score on eval-3 (null pointer). Both are installed locally.
```

> **FM-15 Note (SPECIATE PR spam):** If `cornerstone sync` runs frequently (e.g., at
> session start) and the agents repository is rapidly evolving, speciation can generate
> many PRs in a short window. Mitigate this by:
>
> - Pinning `agents_ref` to a tag rather than `main`.
> - Running `sync --upgrade` only on explicit request, not automatically.
> - Setting a speciation cooldown in `.cornerstone`: `speciate_cooldown_hours: 24`.

---

## Writing a Skill

A skill is a directory with three required files and one optional directory:

```
.agents/skills/<capability>/<skill-name>/
  SKILL.md          # The prompt definition — this is what the LLM reads
  soul.md           # Invariant constraints for the eval gate
  evals/
    evals.json      # Test cases for the eval gate
```

### SKILL.md schema

The SKILL.md file is a Markdown document with a YAML frontmatter block:

```markdown
---
name: my-skill
version: 1.0.0
capability: common
tier: 2                # 1=Trivial, 2=Simple, 3=Complex
model: gemini-1.5-flash
description: "One-sentence description of what the skill does."
tags: [quality, review]
---

# My Skill

## Role

You are a [role description]. You [core behavior].

## Procedure

1. [Step 1]
2. [Step 2]
3. [Step 3]

## Output Format

[Describe the expected output structure.]

## Constraints

- [Constraint 1]
- [Constraint 2]
```

### soul.md

The soul.md contains invariant constraints that the eval gate uses to validate new
versions of the skill. Write it in plain Markdown. Each constraint should be a
falsifiable statement about the skill's behavior:

```markdown
# Soul Invariants for my-skill

- MUST always [invariant 1].
- MUST NEVER [invariant 2].
- MUST produce output in [required format].
- MUST escalate to a human when [condition that requires judgment beyond the skill].
```

### evals.json

An array of test cases. Each case specifies an input context and the expected output
characteristics:

```json
[
  {
    "id": "eval-1",
    "description": "Detects a missing ADR for a structural change",
    "critical": true,
    "input": {
      "diff": "--- a/src/my_project/domain/invoice.py\n+++ b/...",
      "commit_message": "feat(domain): add invoice export"
    },
    "expected": {
      "verdict": "block",
      "reason_contains": "ADR"
    },
    "min_score": 0.90
  },
  {
    "id": "eval-2",
    "description": "Passes clean code without false positives",
    "critical": false,
    "input": {
      "diff": "--- a/tests/unit/test_invoice.py\n+++ b/..."
    },
    "expected": {
      "verdict": "approve"
    },
    "min_score": 0.80
  }
]
```

### Creating a skill with the CLI

```bash
# Create from scratch (LLM drafts all three files)
cornerstone new agent my-skill

# After editing SKILL.md manually, propose the new version to the gate
cornerstone new agent my-skill --evolve .agents/skills/common/my-skill/SKILL.md

# Run evals without changing the skill
cornerstone eval my-skill
```

---

## Adding a Capability to an Existing Project

To add a new capability (e.g., add `mcp` to an `api` project):

**1. Edit `.cornerstone`:**

```yaml
capabilities:
  - common
  - api
  - mcp     # add this line
```

**2. Run sync:**

```bash
cornerstone sync
```

The sync engine fetches the `capabilities/mcp/` skill set and, if both `api` and `mcp`
are now declared, also fetches `integrations/api+mcp/` if that overlay exists.

**3. Verify:**

```bash
ls .agents/skills/
# common/  api/  mcp/
```

**4. Update `AGENTS.md`:**

`cornerstone sync` updates the skill manifest in `AGENTS.md` automatically. Review the
changes with `git diff AGENTS.md` and commit them to the feature branch (not to `adrs`).

---

## Triggering SPECIATE Intentionally

If you have written an expanded skill that you know will score lower on existing evals
but covers new behavior, you can signal this intent:

```bash
# Propose the expanded version
cornerstone new agent code-reviewer --evolve /tmp/code-reviewer-v2.md
```

When the gate detects new behaviors and scores below the pass rate, it speciates
automatically. Review and merge the resulting PR against your agents repository to
make the extended variant available to other projects.
