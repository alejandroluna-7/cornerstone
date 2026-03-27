# ADR-0025: Cornerstone pip-first CLI — Dual-Mode Context-Aware Architecture

**Date:** 2026-03-27
**Status:** Accepted
**Deciders:** DeAcero Agentic CI team

---

## Context

ADR-0024 established the starters system (`cornerstone new --starter`), enabling agents and
developers to scaffold projects from a gallery of archetypes. The current invocation model is
still `cookiecutter gh:deagentic/cornerstone`, which:

- Requires `cookiecutter` to be installed separately by the user
- Exposes the internal recipe engine directly to end users
- Provides no CLI for the rich tooling already built (status checks, evals, telemetry emit)
- Provides no MCP surface for agent-native scaffolding or in-project framework guidance
- Mixes factory concerns (scaffold generation) and runtime concerns (project health,
  ADR enforcement, telemetry) in a single flat `tools/cornerstone.py` script

The shift to a pip-installable CLI (`pip install git+https://github.com/deagentic/cornerstone`)
forces a clarification of what `cornerstone` is:

> **Cornerstone is a context-aware CLI.** When run outside a project it is a scaffold factory.
> When run inside a generated project it is a runtime toolkit and agent knowledge server.

---

## Decision

### 1. Distribution model

`cornerstone` becomes a proper Python package installed via pip:

```bash
pip install git+https://github.com/deagentic/cornerstone
```

`cookiecutter` is demoted to an internal dependency — a recipe engine. Users never invoke
`cookiecutter` directly. The starters in `cornerstone/data/starters/` are shipped as package
data and located at runtime via `importlib.resources`.

### 2. Package structure

```
cornerstone/
  __init__.py
  cli.py              ← entry point; detects context and routes
  context.py          ← detect_context(), find_project_root(), find_factory_root()
  factory/
    __init__.py
    new.py            ← scaffold_project(), list_starters(), get_starter_schema()
    mcp.py            ← Factory MCP server
  runtime/
    __init__.py
    status.py         ← check_status() (absorbed from tools/cornerstone.py)
    emit.py           ← emit_event() (absorbed from tools/emit_ci_event.py)
    adr.py            ← check_adr_gate() (absorbed from tools/check_adr_gate.py)
    commit.py         ← check_atomic_commit() (absorbed from tools/check_atomic_commit.py)
    eval.py           ← run_eval() (absorbed from tools/run_swarm_eval.py)
    mcp.py            ← Runtime MCP server (knowledge server)
  data/
    starters.yml
    starters/
      base/
      mcp/
      api/
```

`pyproject.toml` entry point:

```toml
[project.scripts]
cornerstone = "cornerstone.cli:main"

[tool.setuptools.package-data]
cornerstone = ["data/starters.yml", "data/starters/**/*"]
```

### 3. Context detection

`context.py` walks up from `cwd` to determine the operational mode:

| Signal found in directory tree | Mode |
|---|---|
| `starters.yml` | **Factory** |
| `.cornerstone` marker file | **Runtime** |
| Neither | Error with actionable message |

The `.cornerstone` marker file is written by every starter's `hooks/post_gen_project.py`
at project generation time. It contains the starter name, generation timestamp, and
Cornerstone version used — a lightweight project manifest.

```json
{
  "starter": "api",
  "cornerstone_version": "0.8.0",
  "generated_at": "2026-03-27T22:00:00Z"
}
```

### 4. Factory commands

Available when `cornerstone` is run outside a generated project:

| Command | Purpose |
|---|---|
| `cornerstone new [--starter NAME] [--name NAME]` | Scaffold a project from a starter |
| `cornerstone starters` | List available archetypes with descriptions |
| `cornerstone mcp` | Start the Factory MCP server (stdio) |
| `cornerstone version` | Print installed Cornerstone version |

### 5. Runtime commands

Available when `cornerstone` is run inside a generated project:

| Command | Purpose |
|---|---|
| `cornerstone status [--json]` | Readiness check: env vars, observability, GitHub auth, skills sync |
| `cornerstone emit --event TYPE [--payload JSON]` | Fire telemetry event to observability service |
| `cornerstone adr check` | ADR gate — blocks edits without a paired ADR |
| `cornerstone commit check` | Atomic commit + semver format gate |
| `cornerstone eval [--dry-run] [--model MODEL]` | Run swarm evaluation sandbox |
| `cornerstone mcp` | Start the Runtime MCP server (stdio) |

### 6. Factory MCP server (scaffolding tools)

Exposed when `cornerstone mcp` runs outside a project. Designed for agents that need
to generate new projects as part of a larger workflow.

| MCP Tool | Description |
|---|---|
| `list_starters()` | All available archetypes: name, description, stack, reference impl |
| `get_starter_schema(starter)` | `cookiecutter.json` for the named starter — all configurable variables |
| `scaffold_project(starter, name, output_dir)` | Generate a project. Returns `{status, path, starter, files_created}` |

### 7. Runtime MCP server (framework knowledge server)

Exposed when `cornerstone mcp` runs inside a generated project. This is the primary
agentic interface for agents working within the Cornerstone framework. Its purpose is
to give agents immediate, structured access to the framework's knowledge base so they
develop correctly without reading the file system manually.

| MCP Tool | Description |
|---|---|
| `get_project_context()` | This project's `AGENTS.md` — mandate, layout, role separation |
| `get_conventions()` | Core Cornerstone rules: ADR-first, hexagonal arch constraints, commit format, layer separation |
| `list_adrs()` | Index of all ADRs in `docs/adr/`: number, title, status, date |
| `get_adr(number)` | Full content of a specific ADR |
| `search_adrs(query)` | Find ADRs by keyword — returns matching ADR summaries |
| `list_skills()` | All `.agents/skills/` entries: name, path, one-line purpose |
| `get_skill(name)` | Full `SKILL.md` content — agent activates a skill by reading it |
| `list_subagents()` | Sub-agents available in this project: name, role, trigger condition |
| `list_tools(scaffold)` | Tools in `tools/<scaffold>/`: name, path, one-line purpose per script |

#### Rationale for the knowledge server model

Agents in a generated project must:
1. Know what decisions have already been made (ADRs) before designing anything new
2. Activate the correct skill before acting (ADR-writer before writing an ADR, etc.)
3. Know what tools and sub-agents are available to delegate to

Without a knowledge server, agents must grep through dozens of files, miss existing ADRs,
and re-invent conventions. The Runtime MCP closes this gap by making framework knowledge
queryable in one round-trip, keeping the main agent context lean.

### 8. `.mcp.json` in generated projects

Every starter generates a `.mcp.json` at project root that points to the Runtime MCP:

```json
{
  "mcpServers": {
    "cornerstone": {
      "command": "cornerstone",
      "args": ["mcp"],
      "env": {
        "SQUIT_API_KEY": "<baked in at generation time>"
      }
    }
  }
}
```

When Claude Code (or any MCP-compatible agent) opens the project, it automatically
connects to the Runtime MCP server and gains access to all framework knowledge tools
without any manual configuration.

---

## Consequences

### Positive

- **Single install, dual purpose**: one `pip install` gives teams both the scaffold factory
  and the in-project runtime toolkit
- **Agent-native scaffolding**: agents can scaffold sub-projects via MCP without knowing
  CLI flags or file paths
- **Framework knowledge on demand**: agents in generated projects get structured access to
  ADRs, skills, tools, and conventions — no file-system archaeology required
- **Absorbed standalone scripts**: `emit_ci_event.py`, `check_adr_gate.py`,
  `check_atomic_commit.py` are unified under one CLI, reducing per-project script drift
- **cookiecutter hidden**: users and agents never interact with cookiecutter directly;
  it is an internal recipe engine

### Negative / Risks

- **Package restructure required**: `tools/cornerstone.py` must be split into the
  `cornerstone/` package layout described above (tracked as follow-up work)
- **Starters as package data**: starters must be included in the wheel/sdist and located
  via `importlib.resources` rather than relative path hacks — requires care during packaging
- **`.cornerstone` marker contract**: every starter's `post_gen_project.py` must write
  this file; omitting it breaks context detection

### Migration path

1. Write this ADR (this document)
2. Restructure `tools/cornerstone.py` → `cornerstone/` package
3. Move `starters/` → `cornerstone/data/starters/`
4. Update `post_gen_project.py` in all starters to write `.cornerstone`
5. Implement Runtime MCP server in `cornerstone/runtime/mcp.py`
6. Update `.mcp.json` in all starters
7. Deprecate direct `cookiecutter` invocation in all docs and READMEs
8. Publish installation instructions as `pip install git+https://github.com/deagentic/cornerstone`

---

## References

- ADR-0024: Cornerstone Starters System
- ADR-0016: Cornerstone Status Command
- ADR-0023: Services as Archetype Reference Implementations
- [FastMCP documentation](https://github.com/jlowin/fastmcp)
- [importlib.resources — Python docs](https://docs.python.org/3/library/importlib.resources.html)
