# Cornerstone CLI Migration Plan

**Version:** 1.0
**Date:** 2026-03-27
**Status:** Approved for execution
**ADR reference:** ADR-0026 (Implementation Plan and Contract Specifications)

This document is the step-by-step engineering execution plan for migrating the Cornerstone
repository to the pip-first, dual-mode CLI architecture defined in ADR-0025 and specified
in ADR-0026. Engineers execute phases in sequence. No phase may begin before the previous
phase's verification checklist is complete.

---

## Phase 0 — Fix pre-existing defects (no architectural change)

**Goal:** Eliminate known breakage so every subsequent phase starts on a stable foundation.

### Files modified

| File | Change |
|---|---|
| `starters/mcp/hooks/post_gen_project.py` | Rewrite entirely: remove `ARCHETYPE` variable and all archetype-conditional logic; add `write_cornerstone_marker("mcp")` call; fix telemetry event to not reference archetype |
| `starters/base/hooks/post_gen_project.py` | Add `write_cornerstone_marker("base")` call (before `emit_project_generated_event`) |
| `starters/api/hooks/post_gen_project.py` | Add `write_cornerstone_marker("api")` call (before `emit_project_generated_event`) |
| `starters/base/{{cookiecutter.project_slug}}/tools/sync_agents.sh` | Change `.last_sync` write path from `.agents/skills/.last_sync` to `.agents/.last_sync` (project root relative) |
| `docs/adr/ADR-0020-sonarqube-self-hosted-quality-gate.md` | Rename to `ADR-0027-sonarqube-self-hosted-quality-gate.md`; update header number |
| `docs/adr/ADR-0021-skill-files-as-executable-prompt-logic.md` | Rename to `ADR-0028-skill-files-as-executable-prompt-logic.md`; update header number |
| `docs/adr/index.md` | Update index entries for renumbered ADRs; add ADR-0026 entry |
| `pyproject.toml` | Move `PyYAML>=6.0`, `cookiecutter>=2.1`, `fastmcp>=2.0` from `[dev]` to `[project.dependencies]` |
| `tools/cornerstone.py` | Remove `_parse_starters_yaml()`, `_apply_field()`, `_parse_starters_line()`, and the `try/except ImportError` YAML fallback block; always use `yaml.safe_load()` |

### `write_cornerstone_marker` helper

Each hook gains this shared helper function (copy into each hook file; it will be
deduplicated into the package in Phase 2):

```python
def write_cornerstone_marker(starter: str) -> None:
    import datetime, json
    marker = {
        "starter": starter,
        "cornerstone_version": "0.8.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
            .isoformat().replace("+00:00", "Z"),
    }
    with open(".cornerstone", "w", encoding="utf-8") as f:
        json.dump(marker, f, indent=2)
    print("  wrote: .cornerstone")
```

The version `"0.8.0"` is read from the installed package at Phase 2+; hardcoded here
for Phase 0 correctness.

### Breaking changes and mitigation

- None. No public API surface changes. All changes are internal fixes.
- ADR renumbering: any cross-references in other ADRs to ADR-0020 (SonarQube) or
  ADR-0021 (Skill Files) must be updated. Search: `grep -r "ADR-0020\|ADR-0021" docs/`
  before renaming, then update all references.

### Verification

```bash
# 1. MCP starter hook no longer crashes
cookiecutter starters/mcp --no-input --output-dir /tmp/test-mcp-p0
test -f /tmp/test-mcp-p0/my-mcp-service/.cornerstone && echo "PASS" || echo "FAIL"

# 2. Base starter writes .cornerstone
cookiecutter starters/base --no-input --output-dir /tmp/test-base-p0
test -f /tmp/test-base-p0/my-project/.cornerstone && echo "PASS" || echo "FAIL"

# 3. API starter writes .cornerstone
cookiecutter starters/api --no-input --output-dir /tmp/test-api-p0
test -f /tmp/test-api-p0/my-api-service/.cornerstone && echo "PASS" || echo "FAIL"

# 4. No duplicate ADR numbers
ls docs/adr/ | grep -E "^ADR-0020|^ADR-0021" | wc -l
# Expected: 2 (one of each)

# 5. YAML import works without fallback
python -c "from tools.cornerstone import _load_starters; print(_load_starters())"

# 6. .last_sync path fix — confirm sync_agents.sh writes to .agents/.last_sync
grep "LAST_SYNC_FILE" "starters/base/{{cookiecutter.project_slug}}/tools/sync_agents.sh"
# Must NOT show "skills/.last_sync"
```

### Rollback

```bash
git revert HEAD  # Phase 0 is a single commit
```

---

## Phase 1 — Roundtrip generation CI tests

**Goal:** Establish a CI safety net that will catch regressions in any starter before
any restructure lands.

### Files created

| File | Content |
|---|---|
| `tests/test_starters_roundtrip.py` | Parametrised pytest: generates each starter, asserts invariants |

### Files modified

| File | Change |
|---|---|
| `.github/workflows/ci.yml` | Add `roundtrip-tests` job: `pytest tests/test_starters_roundtrip.py -v` |

### Test invariants (all three starters)

Each roundtrip test asserts:
1. `cookiecutter <starter> --no-input` exits 0
2. `.cornerstone` exists in project root
3. `.cornerstone` is valid JSON with keys `starter`, `cornerstone_version`, `generated_at`
4. `.mcp.json` exists in project root
5. `.mcp.json` contains `"--mode"` and `"runtime"` in the `args` array
6. `.mcp.json` contains `"envFile"` key (NOT `env.SQUIT_API_KEY` as plaintext)
7. `SQUIT_API_KEY` does NOT appear as a value (not a key) in `.mcp.json`
8. For MCP starter only: `ARCHETYPE` does NOT appear in the hook output or generated files

### Breaking changes and mitigation

- None. Tests are additive.

### Verification

```bash
pytest tests/test_starters_roundtrip.py -v
# All tests must pass before Phase 2 begins
```

### Rollback

Delete `tests/test_starters_roundtrip.py` and revert CI config change.

---

## Phase 2 — Package restructure

**Goal:** Create the `cornerstone/` package absorbing all logic from `tools/cornerstone.py`
and related scripts; move starters into package data; update all path resolution to use
`importlib.resources`.

### Files created

| File | Notes |
|---|---|
| `cornerstone/__init__.py` | `__version__ = "0.8.0"` |
| `cornerstone/cli.py` | Global `--mode` flag; `detect_context()` call; route to factory/runtime subcommands |
| `cornerstone/context.py` | `ContextMode`, `detect_context()`, `find_project_root()`, `find_factory_root()`, `ContextError` |
| `cornerstone/factory/__init__.py` | Empty |
| `cornerstone/factory/new.py` | `scaffold_project()`, `list_starters()`, `get_starter_schema()`, `get_starter_path()` using `importlib.resources` |
| `cornerstone/factory/mcp.py` | Factory MCP server (3 tools per ADR-0026 section 4) |
| `cornerstone/runtime/__init__.py` | Empty |
| `cornerstone/runtime/status.py` | `check_status()` absorbed from `tools/cornerstone.py` |
| `cornerstone/runtime/emit.py` | `emit_event()` absorbed from `tools/emit_ci_event.py` |
| `cornerstone/runtime/adr.py` | `check_adr_gate()` absorbed from `tools/check_adr_gate.py` |
| `cornerstone/runtime/commit.py` | `check_atomic_commit()` absorbed from `tools/check_atomic_commit.py` |
| `cornerstone/runtime/eval.py` | `run_eval()` absorbed from `tools/run_swarm_eval.py` |
| `cornerstone/runtime/mcp.py` | Runtime MCP server stub (9 tools; completed in Phase 3) |
| `cornerstone/runtime/init_cmd.py` | `cornerstone init` — retroactive `.cornerstone` writer |
| `cornerstone/data/starters.yml` | Moved from repo root `starters.yml` |
| `cornerstone/data/starters/base/` | Moved from `starters/base/` (with fixed hook from Phase 0) |
| `cornerstone/data/starters/mcp/` | Moved from `starters/mcp/` (with fixed hook from Phase 0) |
| `cornerstone/data/starters/api/` | Moved from `starters/api/` |
| `.importlinter` | Import isolation contracts (factory/runtime separation) |
| `MANIFEST.in` | `recursive-include cornerstone/data *` and `recursive-include cornerstone/data .*` |
| `tests/test_context.py` | Unit tests for all rows of the decision table (ADR-0026 section 3.3) |

### Files modified

| File | Change |
|---|---|
| `pyproject.toml` | Entry point → `cornerstone.cli:main`; `packages.find` → `include = ["cornerstone*"]`; add `package-data` section; add `import-linter` to dev deps; update ruff exclude to include `cornerstone/data/starters` |
| `.pre-commit-config.yaml` | Add `^cornerstone/data/starters/` to all exclude patterns that currently have `^starters/` |
| `tools/cornerstone.py` | Replace body with deprecation shim: print deprecation warning; import and delegate to `cornerstone.cli:main` |
| `starters.yml` (root) | Replace content with redirect comment pointing to `cornerstone/data/starters.yml` |

### Files kept (not moved)

| File | Reason |
|---|---|
| `tools/check_adr_gate.py` | Used directly by `ci.yml`; becomes a shim in Phase 5 |
| `tools/check_atomic_commit.py` | Referenced by git hooks in generated projects |
| `tools/emit_ci_event.py` | Used directly by `ci.yml` |
| `tools/run_swarm_eval.py` | Updated in Phase 5 |

### `importlib.resources` migration

All occurrences of `_REPO_ROOT / "starters.yml"` in `tools/cornerstone.py` are replaced
in `cornerstone/factory/new.py` with the `get_starter_path()` function using
`importlib.resources.as_file()` (see ADR-0026 section 6.1).

### Breaking changes and mitigation

- Entry point changes from `tools.cornerstone:main` to `cornerstone.cli:main`. Any
  developer with an editable install must reinstall: `pip install -e .`
- `starters.yml` moves from repo root to `cornerstone/data/starters.yml`. Document in CHANGELOG.md.

### Verification

```bash
# 1. Package installs correctly
pip install -e . && cornerstone version

# 2. Context detection works
mkdir /tmp/factory-test && cp cornerstone/data/starters.yml /tmp/factory-test/
cd /tmp/factory-test && cornerstone starters

# 3. Roundtrip tests still pass with new package structure
pytest tests/test_starters_roundtrip.py tests/test_context.py -v

# 4. Import isolation passes
lint-imports

# 5. Shim still works
python tools/cornerstone.py starters  # must print deprecation warning + starter list

# 6. No _REPO_ROOT references remain in cornerstone/ package
grep -r "_REPO_ROOT" cornerstone/  # must return nothing
```

### Rollback

```bash
git revert HEAD~N..HEAD  # revert Phase 2 commits
pip install -e .          # reinstall with old entry point
```

---

## Phase 3 — Implement Runtime MCP knowledge server

**Goal:** Deliver the 9-tool Runtime MCP server so agents inside generated projects gain
structured access to ADRs, skills, tools, conventions, and sub-agents.

### Files created / modified

| File | Change |
|---|---|
| `cornerstone/runtime/mcp.py` | Implement all 9 tools per ADR-0026 section 5 |
| `cornerstone/data/starters/base/{{cookiecutter.project_slug}}/.mcp.json` | Update args to `["--mode", "runtime", "mcp"]`; add `"envFile": ".env"`; remove plaintext `SQUIT_API_KEY`; update description to Runtime personality |
| `cornerstone/data/starters/mcp/{{cookiecutter.project_slug}}/.mcp.json` | Same changes |
| `cornerstone/data/starters/api/{{cookiecutter.project_slug}}/.mcp.json` | Same changes |
| `cornerstone/data/starters/base/cookiecutter.json` | Write `squit_api_key` to `.env` only, not `.mcp.json` |
| `cornerstone/data/starters/mcp/cookiecutter.json` | Same |
| `cornerstone/data/starters/base/{{cookiecutter.project_slug}}/.env.example` | Add `SQUIT_API_KEY=` line with comment |
| `cornerstone/data/starters/mcp/{{cookiecutter.project_slug}}/.env.example` | Same |
| `cornerstone/data/starters/api/{{cookiecutter.project_slug}}/.env.example` | Same |

### Breaking changes and mitigation

- `.mcp.json` schema change in all starters: projects generated before Phase 3 have the
  old `env.SQUIT_API_KEY` format. Use `cornerstone init --update` to migrate. Document in CHANGELOG.

### Verification

```bash
# Runtime MCP starts cleanly inside a generated project
cookiecutter cornerstone/data/starters/base --no-input --output-dir /tmp/rt-test
cd /tmp/rt-test/my-project
cornerstone --mode runtime mcp &
sleep 1; kill %1

# Roundtrip tests pass (check .mcp.json envFile and args)
pytest tests/test_starters_roundtrip.py -v

# No SQUIT_API_KEY plaintext in generated .mcp.json
cat /tmp/rt-test/my-project/.mcp.json | python -c \
  "import json,sys; d=json.load(sys.stdin); \
   assert 'SQUIT_API_KEY' not in str(d.get('mcpServers',{}).get('cornerstone',{}).get('env',{})), \
   'PLAINTEXT KEY FOUND'"
echo "PASS"
```

### Rollback

Revert `.mcp.json` changes in all starters. `cornerstone/runtime/mcp.py` removal is safe — additive only.

---

## Phase 4 — Implement Factory MCP server

**Goal:** Refactor the existing `serve_mcp()` shim into the canonical `cornerstone/factory/mcp.py`.

### Files modified

| File | Change |
|---|---|
| `cornerstone/factory/mcp.py` | Fully implement Factory MCP server: `list_starters`, `get_starter_schema`, `scaffold_project` tools; server name `"cornerstone-factory"`; use `importlib.resources` path resolution |
| `cornerstone/cli.py` | Wire `cornerstone mcp` in Factory mode to `cornerstone.factory.mcp:serve_mcp`; Runtime mode to `cornerstone.runtime.mcp:serve_mcp` |

### Verification

```bash
# Factory MCP starts from Cornerstone repo root
cornerstone mcp &
sleep 1; kill %1

# Factory MCP starts with explicit flag from any directory
cornerstone --mode factory mcp &
sleep 1; kill %1
```

### Rollback

Revert `cornerstone/factory/mcp.py` and `cli.py` changes. The shim path from Phase 2 restores.

---

## Phase 5 — Deprecate legacy template surfaces

**Goal:** Mark `builder/` and the root `{{cookiecutter.project_slug}}/` template as
deprecated; update `run_swarm_eval.py` to use the `cornerstone new` CLI; update all docs.

### Files modified

| File | Change |
|---|---|
| `builder/README.md` | Create with DEPRECATED notice: use `cornerstone new --starter mcp` |
| `{{cookiecutter.project_slug}}/README.md` | Add DEPRECATED notice: use `cornerstone new --starter base` |
| `tools/run_swarm_eval.py` | Replace `subprocess.run(["cookiecutter", str(repo_root), ...])` with `subprocess.run(["cornerstone", "new", "--starter", "base", ...])` |
| `services/observability/requirements.txt` | Resolve ADR-0017 violation: fold into `pyproject.toml` or add documented exception |
| `README.md` (root) | Replace `cookiecutter gh:deagentic/cornerstone` with `pip install git+https://github.com/deagentic/cornerstone && cornerstone new` |
| All docs referencing `cookiecutter` CLI | Update to `cornerstone new` |
| `starters.yml` (root) | Replace with redirect comment (if not done in Phase 2) |

### Files NOT deleted yet

`builder/` and `{{cookiecutter.project_slug}}/` are marked deprecated but not deleted.
Deletion follows one release cycle.

### Verification

```bash
cornerstone eval --dry-run
cat builder/README.md | grep DEPRECATED
grep "cookiecutter gh:" README.md | wc -l  # Expected: 0
```

---

## Phase 6 — Import isolation enforcement

**Goal:** Machine-enforce the factory/runtime import boundary in CI.

### Files created / modified

| File | Change |
|---|---|
| `.importlinter` | Finalize with contracts from ADR-0026 section 8.2 |
| `pyproject.toml` | Confirm `import-linter` in dev deps |
| `.github/workflows/ci.yml` | Add `lint-check-imports` job: `pip install import-linter && lint-imports` |

### Verification

```bash
pip install import-linter
lint-imports
# Expected: "All contracts OK."
```

### Rollback

Remove `.importlinter`. Remove `lint-check-imports` from CI. Boundary becomes advisory only.

---

## Runtime MCP Filesystem Contract

All paths relative to `project_root` (directory containing `.cornerstone`).
All tools call `find_project_root()` first — never `os.getcwd()` directly.

| Tool | Path pattern | Notes |
|---|---|---|
| `get_project_context` | `<root>/AGENTS.md` | Single file; return error dict if missing |
| `get_conventions` | No filesystem read | Returns embedded constant dict |
| `list_adrs` | `<root>/docs/adr/*.md` | Sorted by filename; parse `# ADR-XXXX` heading |
| `get_adr` | `<root>/docs/adr/ADR-{n:04d}-*.md` | Glob; first match; error if no match |
| `search_adrs` | `<root>/docs/adr/*.md` | All files; case-insensitive grep |
| `list_skills` | `<root>/.agents/skills/*/SKILL.md` | One directory per skill |
| `get_skill` | `<root>/.agents/skills/<name>/SKILL.md` | Exact name match; error if missing |
| `list_subagents` | `<root>/.agents/subagents/*/manifest.yml` OR `*/AGENTS.md` | Either format accepted |
| `list_tools` | `<root>/tools/*.py` OR `<root>/tools/<scaffold>/*.py` | First comment line = purpose |

---

## Context Detection Decision Table

Implementation target for `tests/test_context.py` — all rows must be covered:

| Test ID | `.cornerstone` in tree | `starters.yml` in tree | `--mode` flag | Expected |
|---|---|---|---|---|
| CTX-01 | Yes | No | omitted | RUNTIME |
| CTX-02 | No | Yes | omitted | FACTORY |
| CTX-03 | Yes | Yes (same dir) | omitted | RUNTIME |
| CTX-04 | Yes | Yes (different dirs) | omitted | RUNTIME |
| CTX-05 | No | No | omitted | ContextError |
| CTX-06 | Yes | No | `factory` | FACTORY |
| CTX-07 | No | Yes | `runtime` | RUNTIME |
| CTX-08 | No | No | `factory` | FACTORY |
| CTX-09 | No | No | `runtime` | RUNTIME |
| CTX-10 | Yes | Yes | `factory` | FACTORY |
| CTX-11 | Yes | No | `runtime` | RUNTIME |

---

## File Inventory — All Files Touched Across All Phases

### Phase 0
- `starters/mcp/hooks/post_gen_project.py` — rewrite
- `starters/base/hooks/post_gen_project.py` — add marker write
- `starters/api/hooks/post_gen_project.py` — add marker write
- `starters/base/{{cookiecutter.project_slug}}/tools/sync_agents.sh` — fix `.last_sync` path
- `docs/adr/ADR-0020-sonarqube-self-hosted-quality-gate.md` → rename to ADR-0027
- `docs/adr/ADR-0021-skill-files-as-executable-prompt-logic.md` → rename to ADR-0028
- `docs/adr/index.md` — update references + add ADR-0026
- `pyproject.toml` — move deps to `[project.dependencies]`
- `tools/cornerstone.py` — remove fallback YAML parser

### Phase 1
- `tests/test_starters_roundtrip.py` — create
- `.github/workflows/ci.yml` — add roundtrip-tests job

### Phase 2
- `cornerstone/__init__.py` — create
- `cornerstone/cli.py` — create
- `cornerstone/context.py` — create
- `cornerstone/factory/__init__.py` — create
- `cornerstone/factory/new.py` — create
- `cornerstone/factory/mcp.py` — create (stub; completed Phase 4)
- `cornerstone/runtime/__init__.py` — create
- `cornerstone/runtime/status.py` — create
- `cornerstone/runtime/emit.py` — create
- `cornerstone/runtime/adr.py` — create
- `cornerstone/runtime/commit.py` — create
- `cornerstone/runtime/eval.py` — create
- `cornerstone/runtime/mcp.py` — create (stub; completed Phase 3)
- `cornerstone/runtime/init_cmd.py` — create
- `cornerstone/data/starters.yml` — move from `starters.yml`
- `cornerstone/data/starters/base/` — move from `starters/base/`
- `cornerstone/data/starters/mcp/` — move from `starters/mcp/`
- `cornerstone/data/starters/api/` — move from `starters/api/`
- `.importlinter` — create
- `MANIFEST.in` — create
- `tests/test_context.py` — create
- `pyproject.toml` — update entry point, packages.find, package-data, ruff excludes
- `.pre-commit-config.yaml` — update exclude patterns
- `tools/cornerstone.py` — replace with deprecation shim
- `starters.yml` — replace with redirect comment

### Phase 3
- `cornerstone/runtime/mcp.py` — complete implementation
- `cornerstone/data/starters/*/{{cookiecutter.project_slug}}/.mcp.json` — update args, envFile, description (all three starters)
- `cornerstone/data/starters/base/cookiecutter.json` — squit_api_key to .env only
- `cornerstone/data/starters/mcp/cookiecutter.json` — same
- `cornerstone/data/starters/*/.env.example` — add SQUIT_API_KEY entry (all three starters)

### Phase 4
- `cornerstone/factory/mcp.py` — complete Factory MCP implementation
- `cornerstone/cli.py` — wire factory/runtime mcp routing

### Phase 5
- `builder/README.md` — create with DEPRECATED notice
- `{{cookiecutter.project_slug}}/README.md` — add DEPRECATED notice (root template)
- `tools/run_swarm_eval.py` — update cookiecutter invocation to `cornerstone new`
- `services/observability/requirements.txt` — resolve ADR-0017 violation
- `README.md` — update installation and usage instructions
- `docs/` — update all references from `cookiecutter` CLI to `cornerstone new`

### Phase 6
- `.importlinter` — finalize contracts
- `pyproject.toml` — confirm import-linter in dev deps
- `.github/workflows/ci.yml` — add lint-check-imports job

---

## Summary of Invariants

The following must be true after every phase completes and forever after:

1. `.cornerstone` is ALWAYS written by every starter's post-gen hook, BEFORE telemetry emission.
2. `.mcp.json` in generated projects NEVER contains a plaintext `SQUIT_API_KEY` value.
3. `.mcp.json` in generated projects ALWAYS passes `--mode runtime` to the MCP server.
4. Runtime MCP tools ALWAYS resolve `project_root` from `.cornerstone` location, not cwd.
5. `cornerstone/factory/` NEVER imports from `cornerstone/runtime/`, enforced by import-linter.
6. `cornerstone/runtime/` NEVER imports from `cornerstone/factory/`, enforced by import-linter.
7. All starters pass roundtrip generation tests in CI before any Phase 2+ commit lands.
8. `PyYAML` is a hard dependency — no fallback YAML parser exists in the package.
9. Starters are loaded via `importlib.resources.as_file()` — no `_REPO_ROOT` path hacks.
10. The `.cornerstone` marker file is committed to version control in every generated project.
