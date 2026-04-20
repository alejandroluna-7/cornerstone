# ADR-0024: Cornerstone Starters System — `cornerstone new --starter`

**Date:** 2026-03-27
**Status:** Accepted
**Deciders:** DeAcero Agentic CI team
**Inspired by:** Kedro starters (github.com/kedro-org/kedro-starters)

---

## Context

Cornerstone currently has two template mechanisms:

1. **Main template** (`{{cookiecutter.project_slug}}/`) — general discovery/modernization project,
   no archetype concept, invoked with `cookiecutter .`
2. **Builder template** (`builder/`) — MCP-focused, 14 archetypes implemented as a single template
   that conditionally deletes directories at post-gen time, invoked with `cookiecutter ./builder`

Problems with this approach:
- No CLI entry point — users must know to run `cookiecutter` directly
- A single bloated template with all archetype directories baked in, then pruned — confusing for agents reading the code
- The 14 "archetypes" in the builder are not all real or tested (most are stubs)
- No naming convention or discoverability mechanism
- `services/graph-service/` and `services/observability/` are reference implementations but have no formal connection to the templates that generate them

## Decision

**Replace the monolithic template approach with a Kedro-style starters system:**

### 1. `starters/` gallery — one complete directory per flavor

Each starter is a **self-contained cookiecutter template** with its own
`cookiecutter.json` and (optionally) `prompts.yml`. No conditional cleanup, no pruning.

```
starters/
├── base/                   # General discovery/modernization project
│   ├── {{cookiecutter.project_slug}}/
│   ├── cookiecutter.json
│   ├── prompts.yml
│   └── hooks/
│       └── post_gen_project.py
├── mcp/                    # MCP server — hexagonal architecture
│   ├── {{cookiecutter.project_slug}}/
│   ├── cookiecutter.json
│   ├── prompts.yml
│   └── hooks/
│       └── post_gen_project.py
└── api/                    # FastAPI + PostgreSQL microservice
    ├── {{cookiecutter.project_slug}}/
    ├── cookiecutter.json
    ├── prompts.yml
    └── hooks/
        └── post_gen_project.py
```

**Reference implementations** in `services/` stay as they are — they are the ground truth
that starters are kept in sync with (not generated from them).

### 2. `starters.yml` registry

```yaml
starters:
  base:
    description: "General-purpose discovery and modernization project"
    directory: starters/base
    reference: null
  mcp:
    description: "MCP-only server with hexagonal architecture (ports/adapters)"
    directory: starters/mcp
    reference: services/graph-service
  api:
    description: "FastAPI + PostgreSQL microservice with Alembic migrations"
    directory: starters/api
    reference: services/observability
```

### 3. `cornerstone new` CLI command

```bash
# Interactive (prompts for starter, then project details)
cornerstone new

# Select starter explicitly
cornerstone new --starter mcp
cornerstone new --starter api --name "my-service"

# List available starters
cornerstone new --list
```

**Implementation in `tools/cornerstone.py`:**
- `--starter`/`-s` — starter alias (from `starters.yml`)
- `--name`/`-n` — project name (skips that prompt)
- `--list` — print available starters and exit
- Without `--starter`: shows interactive picker listing all registered starters
- Delegates to `cookiecutter(template=".", directory="starters/<name>", ...)`

### 4. `prompts.yml` per starter

Each starter defines its own user-facing prompts (like Kedro).
The `base` starter prompts for: project name, description, github username.
The `mcp` starter adds: package name, graph service URL, squit API key.
The `api` starter adds: database config, dashboard auth.

## Migration

- The existing root `{{cookiecutter.project_slug}}/` template becomes `starters/base/`
- The existing `builder/` template becomes a starting point for `starters/mcp/`
  (its MCP stub-generation logic moves to `starters/mcp/hooks/post_gen_project.py`)
- The root `cookiecutter.json` and `hooks/` remain as the **default** for bare
  `cookiecutter .` invocations (backwards compatibility)
- The `builder/` directory is deprecated once `starters/mcp/` is complete

## Consequences

### Positive
- Agents can discover and read each starter independently — no pruned-directory confusion
- Reference implementations (`services/`) map 1:1 to starters
- `cornerstone new` is the single entry point for project creation (no raw `cookiecutter`)
- New flavors (e.g., `microservice`, `worker`) are added by adding a directory to `starters/`
- Starters are complete, testable, runnable templates

### Negative
- Some duplication of boilerplate across starters (shared `tools/`, `docs/adr/` structure)
  — mitigated by keeping shared content minimal and documented
- Migration effort to split the monolithic builder template into separate starters

## Implementation Plan

1. Create `starters/base/` from current main template
2. Create `starters/mcp/` from builder template (MCP-relevant archetypes only)
3. Create `starters/api/` from `services/observability/` structure
4. Create `starters.yml` registry
5. Add `cornerstone new` command to `tools/cornerstone.py`
6. Add `prompts.yml` to each starter
7. Deprecate `builder/` with a notice pointing to `starters/mcp/`
