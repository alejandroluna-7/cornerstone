# ADR-0026: Cornerstone CLI — Implementation Plan and Contract Specifications

**Date:** 2026-03-27
**Status:** Accepted
**Deciders:** DeAcero Agentic CI team
**Supersedes / extends:** ADR-0025 (Cornerstone pip-first dual-mode CLI)

---

## Context

ADR-0025 established the architectural vision: `cornerstone` becomes a pip-installable,
context-aware CLI that operates as a scaffold factory outside projects and as a runtime
toolkit and agent knowledge server inside generated projects. This ADR captures the
precise implementation contracts, invariants, and pre-conditions that must be satisfied
before and during execution of that vision.

Three concurrent analyses revealed that the current codebase has defects that would
cause the migration to fail silently if not addressed first, ambiguities in the context
detection algorithm that would produce non-deterministic behaviour, and missing
specifications for credential handling, import isolation, and version skew. This ADR
resolves all of those gaps.

---

## Decision

### 1. Pre-conditions: defects that block migration

The following defects MUST be remediated before any package restructure begins.
Attempting migration before these are fixed will produce broken CI, broken starters,
and a broken dual-mode detection foundation.

#### 1.1 Broken MCP starter hook

`starters/mcp/hooks/post_gen_project.py` is a verbatim copy of the builder hook. It
references `{{ cookiecutter.archetype }}` at line 16, which does not exist in
`starters/mcp/cookiecutter.json`. Every generation of the MCP starter today crashes the
post-gen hook with a Jinja rendering error.

Fix: replace the entire file with a purpose-built hook that:
- Does NOT reference `archetype` at all
- Calls `cleanup_archetype()` with no arguments (the MCP starter has no sub-archetype)
- Calls `copy_features()` if `features_path` is set
- Calls `patch_files()` for CI workflow substitutions
- Calls `install_git_hooks()`
- Calls `write_cornerstone_marker("mcp")`  (see section 3)
- Calls `emit_event()`

#### 1.2 Duplicate ADR numbers

Two ADRs share the number 0020 and two share 0021:
- `ADR-0020-agentic-semantic-versioning.md` (correct)
- `ADR-0020-sonarqube-self-hosted-quality-gate.md` (must be renumbered to ADR-0027)
- `ADR-0021-cornerstone-eval-command.md` (correct)
- `ADR-0021-skill-files-as-executable-prompt-logic.md` (must be renumbered to ADR-0028)

Renumber the duplicate files and update any cross-references in other ADRs and
`docs/adr/index.md`. The canonical numbering must be restored before new ADRs are
written, since the duplicate state causes confusion in the `list_adrs()` Runtime MCP tool.

#### 1.3 Missing `.cornerstone` marker

The `.cornerstone` marker file is the foundation of dual-mode context detection. As of
today, no hook writes it. The three starter hooks (`base`, `mcp`, `api`) must all be
updated to write it as the final step of project generation. Without it,
`context.py`'s `detect_context()` function will never return `Runtime` mode for any
generated project.

#### 1.4 Hand-rolled YAML parser

`tools/cornerstone.py:_parse_starters_yaml()` has a statefulness defect: when the
`_parse_starters_line` function detects a new starter name, it updates `starters[current_name]`
and resets `current`, but the outer `_parse_starters_yaml` loop also re-sets `current_name`
unconditionally on the same condition, causing the last starter in the file to be written
twice and any starter immediately before a final entry to potentially be overwritten.
`PyYAML` is already in `dev` dependencies; it must be promoted to hard `[project.dependencies]`
and the fallback parser must be removed entirely.

#### 1.5 `_REPO_ROOT` path hack

`tools/cornerstone.py` line 46: `_REPO_ROOT = Path(__file__).resolve().parent.parent`
resolves correctly when running from a source checkout but resolves to a path inside the
pip wheel cache when installed via `pip install`. This makes `_load_starters()` and all
starter path resolution fail for any non-editable install. The fix is to use
`importlib.resources` (see section 6).

#### 1.6 `.agents/.last_sync` never written

`tools/sync_agents.sh` in the `base` starter writes the timestamp to
`.agents/skills/.last_sync`. `_check_skills_sync()` in `tools/cornerstone.py` checks
`.agents/.last_sync` (without `skills/`). The path mismatch means `cornerstone status`
always reports `skills_sync: false`. The sync script must write to `.agents/.last_sync`
(project root relative), not `.agents/skills/.last_sync`.

#### 1.7 `services/observability/requirements.txt` violates ADR-0017

ADR-0017 mandates that all dependencies are declared in the root `pyproject.toml`. The
standalone `requirements.txt` in `services/observability/` violates this rule. This is
a pre-existing violation that must be tracked but does not block the migration (it is
in a reference service, not in the CLI package itself). It must be resolved in Phase 5
when the reference service documentation is updated.

---

### 2. Package structure

The canonical `cornerstone/` package layout, with every file:

```
cornerstone/
  __init__.py            # exports __version__
  cli.py                 # entry point: parse --mode flag, call detect_context(), route
  context.py             # detect_context(), find_project_root(), find_factory_root(), ContextMode enum
  factory/
    __init__.py
    new.py               # scaffold_project(), list_starters(), get_starter_schema()
    mcp.py               # Factory MCP server (3 tools)
  runtime/
    __init__.py
    status.py            # check_status() — absorbed from tools/cornerstone.py
    emit.py              # emit_event() — absorbed from tools/emit_ci_event.py
    adr.py               # check_adr_gate() — absorbed from tools/check_adr_gate.py
    commit.py            # check_atomic_commit() — absorbed from tools/check_atomic_commit.py
    eval.py              # run_eval() — absorbed from tools/run_swarm_eval.py
    mcp.py               # Runtime MCP server (9 tools)
    init_cmd.py          # cornerstone init — retroactive .cornerstone writer
  data/
    starters.yml         # moved from repo root
    starters/
      base/              # moved from starters/base/
        cookiecutter.json
        prompts.yml
        hooks/
          post_gen_project.py
        {{cookiecutter.project_slug}}/
          ...
      mcp/               # moved from starters/mcp/ (with fixed hook)
        ...
      api/               # moved from starters/api/
        ...
```

`pyproject.toml` must declare:

```toml
[project]
dependencies = [
    "cookiecutter>=2.1",
    "PyYAML>=6.0",
    "fastmcp>=2.0",
    "click>=8.1",
]

[project.scripts]
cornerstone = "cornerstone.cli:main"

[tool.setuptools.package-data]
cornerstone = [
    "data/starters.yml",
    "data/starters/**/*",
    "data/starters/**/.*",
    "data/starters/**/.github/**/*",
]

[tool.setuptools.packages.find]
include = ["cornerstone*"]
```

The glob `data/starters/**/*` does NOT capture dotfiles on all platforms. The additional
`data/starters/**/.*` pattern captures `.mcp.json`, `.env.example`, `.pre-commit-config.yaml`,
`.claude/`, and `.agents/`. On Windows, directory names containing `{{` may require
special MANIFEST.in handling (see section 6).

---

### 3. Context detection specification

#### 3.1 `ContextMode` enum

```python
class ContextMode(enum.Enum):
    FACTORY = "factory"
    RUNTIME = "runtime"
```

#### 3.2 `detect_context()` algorithm

`detect_context(cwd: Path | None = None, mode_override: str | None = None) -> ContextMode`

```
1. If mode_override is "factory": return FACTORY
2. If mode_override is "runtime": return RUNTIME
3. Walk from cwd upward to filesystem root:
   a. At each directory D:
      i.  If D/.cornerstone exists: return RUNTIME
      ii. If D/starters.yml exists: return FACTORY
4. Raise ContextError with actionable message
```

Priority rule: `.cornerstone` wins over `starters.yml` because it is a closer signal.
If both exist in the same directory (pathological case during development in the
Cornerstone repo itself), `.cornerstone` still wins. Engineers working inside the
Cornerstone repo itself MUST use `--mode factory` to force factory mode.

#### 3.3 Decision table

| `.cornerstone` in tree | `starters.yml` in tree | `--mode` flag | Result |
|---|---|---|---|
| Yes | No | omitted | RUNTIME |
| No | Yes | omitted | FACTORY |
| Yes | Yes (same dir) | omitted | RUNTIME |
| Yes | Yes (different dirs) | omitted | RUNTIME |
| No | No | omitted | ContextError |
| Yes | No | `factory` | FACTORY (override) |
| No | Yes | `runtime` | RUNTIME (override) |
| No | No | `factory` | FACTORY (override) |
| No | No | `runtime` | RUNTIME (override) |
| Yes | Yes | `factory` | FACTORY (override) |
| Yes | No | `runtime` | RUNTIME |

#### 3.4 `--mode` flag contract

`cornerstone --mode [factory|runtime] <command>`

- Accepted at the global argument level, before the subcommand name
- Valid values: `factory`, `runtime`
- When omitted: `detect_context()` algorithm runs
- Invalid value: error with usage message
- The flag is intended for three specific use cases:
  1. Engineers working in the Cornerstone repo (inside `starters.yml` dir) who want `runtime` mode
  2. Long-lived MCP server processes where context re-detection on every request is undesirable
  3. CI pipelines that must invoke a known mode regardless of directory structure

#### 3.5 `.mcp.json` must specify `--mode runtime`

Every generated project's `.mcp.json` must pass `--mode runtime` explicitly so the MCP
server process never re-detects context from cwd. Long-lived processes started by Claude
Code may be invoked from an unexpected working directory.

```json
{
  "mcpServers": {
    "cornerstone": {
      "command": "cornerstone",
      "args": ["--mode", "runtime", "mcp"],
      "envFile": ".env",
      "description": "Cornerstone Runtime knowledge server — ADRs, skills, conventions, sub-agents, tools"
    }
  }
}
```

#### 3.6 `find_project_root()` for Runtime mode

`find_project_root(cwd: Path | None = None) -> Path`

Walks upward from `cwd` to find the directory containing `.cornerstone`. This is the
canonical project root for all Runtime MCP tools. NEVER use `os.getcwd()` directly
inside Runtime MCP tool handlers; always call `find_project_root()`.

#### 3.7 `find_factory_root()` for Factory mode

`find_factory_root(cwd: Path | None = None) -> Path`

Walks upward from `cwd` to find the directory containing `starters.yml`. When
`cornerstone` is pip-installed, this function is only needed for the deprecation shim in
`tools/cornerstone.py`. In the package, starters are loaded from
`importlib.resources` (see section 6), not from `find_factory_root()`.

---

### 4. Factory MCP contract

Activated when `cornerstone --mode factory mcp` (or auto-detected as factory).

#### 4.1 MCP server identity

```python
mcp = FastMCP(
    "cornerstone-factory",
    instructions=(
        "Cornerstone scaffold factory. Call list_starters first to discover "
        "available archetypes, then get_starter_schema to inspect variables, "
        "then scaffold_project to generate. Always use list_starters first."
    ),
)
```

#### 4.2 Tools

| Tool | Signature | Returns | Error cases |
|---|---|---|---|
| `list_starters()` | `() -> list[dict]` | `[{name, description, stack, reference}]` | Returns `[]` if `starters.yml` unreadable |
| `get_starter_schema(starter: str)` | `(starter: str) -> dict` | Full `cookiecutter.json` contents | `ValueError` if unknown starter; `FileNotFoundError` if schema missing |
| `scaffold_project(starter: str, name: str, output_dir: str = ".")` | `(starter, name, output_dir) -> dict` | `{status, path, starter, files_created}` | `ValueError` for unknown starter; `FileNotFoundError` if template missing; `RuntimeError` on cookiecutter failure |

#### 4.3 Error response convention

All errors are raised as Python exceptions. FastMCP serialises them as MCP error
responses. Do NOT catch and swallow exceptions inside tool handlers.

#### 4.4 Starters resolution in pip-installed context

In `cornerstone/factory/new.py`, starters are resolved via:

```python
import importlib.resources as pkg_resources
with pkg_resources.as_file(
    pkg_resources.files("cornerstone").joinpath("data/starters.yml")
) as p:
    starters_yml_path = p
```

The starters directory itself is resolved relative to the `starters.yml` file's parent.

---

### 5. Runtime MCP contract

Activated when `cornerstone --mode runtime mcp` (or auto-detected as runtime).

#### 5.1 MCP server identity

```python
mcp = FastMCP(
    "cornerstone-runtime",
    instructions=(
        "Cornerstone Runtime knowledge server for this generated project. "
        "Query ADRs before designing anything new. Activate the correct skill "
        "before acting. Use list_tools and list_subagents to understand what "
        "is available to delegate to."
    ),
)
```

#### 5.2 `project_root` resolution

Every tool handler must resolve `project_root` as the first action:

```python
project_root = find_project_root()  # walks up from cwd to find .cornerstone
```

If `.cornerstone` is not found, the handler must raise `ContextError` with the message:
`"Not inside a Cornerstone project. Run 'cornerstone init' to initialise."`

#### 5.3 Tools

| Tool | Reads | Returns |
|---|---|---|
| `get_project_context()` | `{project_root}/AGENTS.md` | Full file content as string |
| `get_conventions()` | Inline constants in `runtime/mcp.py` | Structured dict of core rules |
| `list_adrs()` | All `*.md` files in `{project_root}/docs/adr/` | `[{number, title, status, date}]` sorted by number |
| `get_adr(number: int)` | `{project_root}/docs/adr/ADR-{number:04d}-*.md` (glob) | Full file content as string |
| `search_adrs(query: str)` | All `*.md` files in `{project_root}/docs/adr/` | `[{number, title, excerpt}]` for files containing query (case-insensitive) |
| `list_skills()` | All `SKILL.md` files in `{project_root}/.agents/skills/` | `[{name, path, first_line}]` |
| `get_skill(name: str)` | `{project_root}/.agents/skills/{name}/SKILL.md` | Full file content as string |
| `list_subagents()` | `{project_root}/.agents/` directory | `[{name, role, trigger}]` parsed from subagent manifests |
| `list_tools(scaffold: str = "")` | `{project_root}/tools/{scaffold}/` or `{project_root}/tools/` | `[{name, path, purpose}]` |

#### 5.4 Filesystem paths by tool

| Tool | Exact path pattern |
|---|---|
| `get_project_context` | `<root>/AGENTS.md` |
| `get_conventions` | No filesystem read (embedded constants) |
| `list_adrs` | `<root>/docs/adr/*.md` |
| `get_adr` | `<root>/docs/adr/ADR-{number:04d}-*.md` |
| `search_adrs` | `<root>/docs/adr/*.md` (all, grep-style) |
| `list_skills` | `<root>/.agents/skills/*/SKILL.md` |
| `get_skill` | `<root>/.agents/skills/<name>/SKILL.md` |
| `list_subagents` | `<root>/.agents/subagents/*/manifest.yml` or `<root>/.agents/subagents/*/AGENTS.md` |
| `list_tools` | `<root>/tools/<scaffold>/*.py` or `<root>/tools/*.py` |

#### 5.5 Error cases

| Situation | Behaviour |
|---|---|
| `AGENTS.md` not found | Return `{"error": "AGENTS.md not found at <path>"}` |
| ADR number not found | Raise `FileNotFoundError` (MCP serialises as error response) |
| Skills directory empty or missing | Return `[]` |
| `.cornerstone` not found anywhere | Raise `ContextError` |

---

### 6. Package data strategy

#### 6.1 `importlib.resources.as_file()` pattern

Starters are shipped as package data inside the wheel. At runtime they must be extracted
to a temporary directory before `cookiecutter` can operate on them (cookiecutter requires
a real filesystem path, not a package resource handle).

```python
import importlib.resources as pkg_resources
import tempfile
import shutil

def get_starter_path(starter_name: str) -> Path:
    """Return a real filesystem path to the named starter, valid for this call's scope."""
    src = pkg_resources.files("cornerstone").joinpath(f"data/starters/{starter_name}")
    with pkg_resources.as_file(src) as p:
        # p is a Path; valid only inside the 'with' block for zip-imported packages
        # Copy to a tempdir so callers can use it after the context manager exits
        tmp = Path(tempfile.mkdtemp(prefix="cornerstone-starter-"))
        shutil.copytree(str(p), str(tmp / starter_name))
    return tmp / starter_name
```

Callers must clean up the tempdir after `cookiecutter` completes.

#### 6.2 MANIFEST.in

```
recursive-include cornerstone/data *
recursive-include cornerstone/data .*
```

The second line is required to include dotfiles (`.mcp.json`, `.env.example`, etc.)
which `setuptools` excludes by default.

#### 6.3 Ruff and pre-commit exclusions

`pyproject.toml [tool.ruff] exclude` must add `cornerstone/data/starters/` to prevent
ruff from linting template files containing Jinja syntax:

```toml
[tool.ruff]
exclude = [
    "*cookiecutter.project_slug*",
    "builder",
    "cornerstone/data/starters",
]
force-exclude = true
```

`.pre-commit-config.yaml` exclude patterns must be updated to include
`^cornerstone/data/starters/` wherever `^starters/` currently appears.

#### 6.4 Windows path consideration

Directory names containing `{{` and `}}` (e.g., `{{cookiecutter.project_slug}}`) may be
mangled by Windows file systems or some ZIP-based packaging tools. The `as_file()` context
manager approach mitigates this because the extraction happens to a normal temp path.
If issues arise during packaging, an alternative is to name template directories with
`__cookiecutter_project_slug__` and add a pre-generation hook that renames them. This is
tracked as a future risk; no action required for Phase 2.

---

### 7. Credential strategy for `SQUIT_API_KEY`

#### 7.1 Problem

All three starters currently bake `{{ cookiecutter.squit_api_key }}` as a plaintext
value inside `.mcp.json`. This means the API key appears in committed version control
if the user accepts the default generation-time prompt.

#### 7.2 Decision

`.mcp.json` in generated projects MUST NOT contain a plaintext `SQUIT_API_KEY` value.
Two acceptable strategies:

**Strategy A (preferred): `envFile` reference**

```json
{
  "mcpServers": {
    "cornerstone": {
      "command": "cornerstone",
      "args": ["--mode", "runtime", "mcp"],
      "envFile": ".env",
      "description": "Cornerstone Runtime knowledge server"
    }
  }
}
```

The `.env` file is gitignored. `SQUIT_API_KEY` lives only there.

**Strategy B (fallback): user-level Claude Code config**

The user adds `SQUIT_API_KEY` to their `~/.claude/settings.json` `env` block. Generated
`.mcp.json` carries no env section at all. A `# NOTE` comment in the generated `.env.example`
explains the requirement.

Strategy A is preferred because it is self-contained in the project and does not require
user-level Claude Code configuration knowledge.

#### 7.3 Implementation

In the starter cookiecutter templates, remove the `env.SQUIT_API_KEY` key from `.mcp.json`
and add `"envFile": ".env"` instead. The `squit_api_key` variable in `cookiecutter.json`
is written to `.env` (which is already gitignored), not to `.mcp.json`.

---

### 8. Import isolation

#### 8.1 Rule

`cornerstone/factory/` MUST NOT import from `cornerstone/runtime/`.
`cornerstone/runtime/` MUST NOT import from `cornerstone/factory/`.

Both may import from `cornerstone/context.py` and `cornerstone/__init__.py`.

#### 8.2 Enforcement

`import-linter` is added to `[project.optional-dependencies] dev` and to CI. The
`.importlinter` config file at repo root:

```ini
[importlinter]
root_packages = cornerstone

[importlinter:contract:factory-isolation]
name = Factory must not import Runtime
type = forbidden
source_modules =
    cornerstone.factory
forbidden_modules =
    cornerstone.runtime

[importlinter:contract:runtime-isolation]
name = Runtime must not import Factory
type = forbidden
source_modules =
    cornerstone.runtime
forbidden_modules =
    cornerstone.factory
```

CI step: `lint-check-imports` runs `lint-imports` and fails the build on violation.

---

### 9. Thin shim strategy

Generated project `tools/` scripts (`check_adr_gate.py`, `check_atomic_commit.py`,
`emit_ci_event.py`) are standalone scripts today that duplicate logic from the
Cornerstone package. After Phase 2, the package is the source of truth. The generated
scripts become thin shims:

```python
#!/usr/bin/env python3
"""Thin shim: delegates to cornerstone CLI. Generated by Cornerstone."""
import subprocess, sys
sys.exit(subprocess.run(["cornerstone", "adr", "check"] + sys.argv[1:]).returncode)
```

Benefits: zero logic in generated projects; bug fixes in Cornerstone CLI propagate
automatically on `pip install --upgrade`. Agents can still call the script paths they
already know.

The `tools/sync_agents.sh` script remains a bash script (not a shim) because it uses
`rsync` and `gh` directly. However, its `.last_sync` write path must be fixed (see 1.6).

---

### 10. Migration covenant for existing projects

#### 10.1 `cornerstone init` command

A new subcommand available in Runtime mode:

```bash
cornerstone init [--starter NAME]
```

Behaviour:
1. Check if `.cornerstone` already exists in cwd. If yes, print current manifest and exit 0.
2. Detect the starter from directory structure heuristics (presence of `src/*/adapters/` implies `mcp`; presence of `alembic/` implies `api`; otherwise `base`).
3. Write `.cornerstone` JSON marker to cwd:

```json
{
  "starter": "<detected_or_specified>",
  "cornerstone_version": "<installed_version>",
  "generated_at": "<ISO8601>",
  "retroactive": true
}
```

4. Print confirmation and instruct the user to commit the file.

#### 10.2 Commit requirement

The `.cornerstone` file MUST be committed to version control. It is the single source
of truth for project identity. `.gitignore` files generated by starters must NOT
include `.cornerstone`.

---

### 11. Version skew policy

#### 11.1 Definitions

- **Generation version**: the `cornerstone_version` field in `.cornerstone`
- **Installed version**: `cornerstone.__version__` at runtime

#### 11.2 Policy

| Condition | Runtime MCP behaviour |
|---|---|
| Installed == generation | Normal operation |
| Installed > generation (minor bump) | Log warning at startup: `"Project was generated with Cornerstone X.Y; installed is A.B. Run cornerstone init --update to refresh .cornerstone."` Continue normally. |
| Installed > generation (major bump) | Emit structured warning in every tool response: `{"_skew_warning": "Major version skew. Some conventions may differ."}`. Continue. |
| Installed < generation | Refuse to start. Error: `"Installed Cornerstone A.B is older than project's generation version X.Y. Upgrade: pip install --upgrade cornerstone"` |

The `.cornerstone` `cornerstone_version` field uses semantic versioning. Major version
comparison is the gate; minor/patch divergence is advisory only.

---

### 12. CI test requirements

#### 12.1 Roundtrip generation tests

Before any Phase 2 restructure commit may land, all three starters must pass a
roundtrip generation test. The test:
1. Calls `cookiecutter <starter_path> --no-input --output-dir <tmpdir>`
2. Asserts exit code 0
3. Asserts `.cornerstone` exists in the generated project root
4. Asserts `.mcp.json` exists
5. Asserts `"envFile"` appears in `.mcp.json` (credential strategy check)
6. Asserts `SQUIT_API_KEY` does NOT appear as a plaintext value in `.mcp.json`
7. Asserts `--mode runtime` appears in `.mcp.json` args
8. Asserts the hook's ARCHETYPE reference does NOT appear in the mcp starter (regression guard)

These tests live in `tests/test_starters_roundtrip.py`.

#### 12.2 Import isolation in CI

`lint-imports` (from `import-linter`) runs in the `lint` CI job after all phases.

#### 12.3 Context detection unit tests

`tests/test_context.py` must cover all rows of the decision table in section 3.3,
using a temporary directory tree with and without `.cornerstone` and `starters.yml`.

---

## Consequences

### Positive

- All defects in the pre-migration analysis are addressed before restructure begins — no hidden failures
- The dual-mode algorithm is fully specified with a decision table, leaving no ambiguity
- Factory and Runtime MCP contracts are precise enough to implement without further design
- Credential handling is safe by construction in all new generated projects
- Import isolation is machine-enforced, not advisory
- Version skew is handled gracefully rather than silently

### Negative / Risks

- Phase 0 (pre-conditions) adds work before any visible architectural progress — this is
  intentional and non-negotiable
- The `.cornerstone` file write in hooks adds a small coupling: if the hook fails before
  writing it, the project is generated but context detection will be broken. The hook
  must write `.cornerstone` BEFORE emitting telemetry so it is resilient to telemetry failures.
- The `importlib.resources.as_file()` + `shutil.copytree()` pattern creates a temp
  directory on every `cornerstone new` invocation. This is safe but slightly slower than
  a direct path reference. Cleanup must be in a `try/finally` block.

---

## References

- ADR-0024: Cornerstone Starters System
- ADR-0025: Cornerstone pip-first dual-mode CLI
- ADR-0016: Cornerstone Status Command
- ADR-0017: Root pyproject.toml dependency management
- [importlib.resources — Python 3 docs](https://docs.python.org/3/library/importlib.resources.html)
- [import-linter](https://import-linter.readthedocs.io/)
- [FastMCP documentation](https://github.com/jlowin/fastmcp)
