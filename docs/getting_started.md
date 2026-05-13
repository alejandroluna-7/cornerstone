# Getting Started

Welcome to Cornerstone! This guide covers installation, project scaffolding, and the TDD+BDD
development workflow for both greenfield and brownfield projects.

## Prerequisites

Before installing Cornerstone, ensure you have:

- **Python 3.11+**: Required for the CLI and generated runtime tools.
- **GitHub CLI (`gh`)**: Required for authentication and automatic skill sync.
  ```bash
  # Authenticate after installing
  gh auth login
  ```
- **Docker** (optional): Required for running the Observability Service locally.

---

## Installation

Cornerstone is distributed as a pip-installable Python package:

```bash
pip install git+https://github.com/deagentic/cornerstone
```

This single installation gives you both the factory scaffolding tools (outside a project)
and the runtime toolkit (inside a generated project).

---

## Scaffolding a New Project

### 1. List Available Starters

```bash
cornerstone starters
```

### 2. Generate a Project

```bash
cornerstone new --starter <starter-name> --name <project-name>
```

After generation, `cornerstone sync` runs automatically to pull the agent skills declared in
the starter's `.cornerstone` file.

### Available Starters

| Starter | Best for | Key stack |
|---------|----------|-----------|
| `base` | General-purpose discovery and modernization | ADR-first, skills, telemetry |
| `cli` | Dual-mode application (CLI + MCP), hexagonal architecture | fastmcp (ADR-0025) |
| `mcp` | MCP-only servers — no CLI overhead | fastmcp |
| `api` | FastAPI microservices with PostgreSQL and Alembic migrations | FastAPI, SQLAlchemy, Alembic |
| `pipeline` | Kedro data pipelines with MCP exposure | Kedro 0.19, kedro-datasets, fastmcp |
| `archaeology` | Reverse-engineering legacy systems — produces BDD specs handed off to the TDD team | SQUIT, retro-engineer skills |
| `agents` | Cornerstone-governed skill repositories with evals and ADRs | pytest, ADR gate (ADR-0054) |

**Example commands:**

```bash
# Legacy archaeology project
cornerstone new --starter archaeology --name my-legacy-system

# Modern CLI tool
cornerstone new --starter cli --name my-new-tool

# Kedro data pipeline
cornerstone new --starter pipeline --name dbt-pipeline

# Skill repository for a new team's agent library
cornerstone new --starter agents --name my-skill-library
```

---

## After Generation

```bash
cd <project-slug>

# 1. Configure environment variables
cp .env.example .env
# Edit .env: set SQUIT_API_KEY and AGENTIC_TELEMETRY_URL

# 2. Install dependencies and hooks
pip install -e ".[dev]"
bash setup/install.sh      # Linux / macOS
# setup\install.bat        # Windows

# 3. Write your first ADR before any code
open docs/adr/index.md
```

The first `cornerstone new` also runs `cornerstone sync` automatically. You can force a
manual re-sync with:

```bash
cornerstone sync                             # sync declared capabilities
cornerstone sync --capabilities server,api  # override for this run
cornerstone sync --upgrade                  # bump to latest tag
```

---

## Adopting a Brownfield Project

If you have an **existing** project, use `cornerstone adopt` instead of `new`. It runs a
5-phase pipeline (archaeology → target design → human checkpoint → pilot execution →
governance application) that brings the project into Cornerstone governance without
breaking it.

```bash
# Analyze and print the migration plan (no changes made)
cornerstone adopt ./my-legacy-app --plan-only

# Interactive adoption (recommended for production codebases)
cornerstone adopt ./my-legacy-app

# Non-interactive (CI / scripted)
cornerstone adopt ./my-legacy-app --yes
```

See the full [Brownfield Adoption Guide](adopt.md) for the 5-phase pipeline details and
gate graduation process.

---

## Starting a New Feature (TDD+BDD Workflow)

Every generated project comes with a full **TDD+BDD development team** pre-configured in
`.agents/skills/software/quality/`. The workflow is mandatory (ADR-0039):

1. **tech-lead** — Define acceptance criteria and Definition of Done (blocks if ACs are vague)
2. **bdd-writer** — Write Gherkin scenarios *before* any code
3. **tdd-developer** — Write failing unit tests (RED phase)
4. **tdd-developer** — Implement until green (GREEN + REFACTOR)
5. **code-reviewer** — Review diff + verify TDD discipline
6. **qa-validator** — Scenario coverage audit + exploratory testing (last gate before merge)

Load the appropriate skill from `.agents/skills/software/quality/` at each phase.

---

## ADR-First Mandate

Any change to `<library_path>/` requires a new ADR in `docs/adr/` before merging.
The CI gate (`tools/check_adr_gate.py`) enforces this on every PR.
Bypass for trivial fixes: add `[skip-adr]` to the commit message.

```bash
# Manage ADRs from the CLI
cornerstone adr init              # initialize ADR directory
cornerstone adr new "My Decision" # create a new ADR
cornerstone adr list              # list all ADRs
```

---

## Project Health

```bash
cornerstone status          # check env vars, observability, GH auth, skills freshness
cornerstone doctor          # diagnose and fix configuration issues
cornerstone doctor --fix    # auto-fix detected issues
```

---

## Next Steps

- [CLI Reference](cli_reference.md) — complete command reference including all gates, flow, RTK
- [Architecture](general_architecture.md) — system design, starters, telemetry, and the `.cornerstone` schema
- [MCP Guide](mcp_guide.md) — how agents interact with your project via Model Context Protocol
- [RTK Integration](rtk.md) — reduce token consumption 60–90% with RTK
- [Brownfield Adoption](adopt.md) — migrate existing projects into Cornerstone governance
