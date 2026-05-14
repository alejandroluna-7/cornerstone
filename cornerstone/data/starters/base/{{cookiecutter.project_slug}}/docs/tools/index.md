---
name: tools-index
schema_version: "1.0"
description: >
  Registry of every tool available in this project.
  Agents MUST consult this index before proposing or creating any new tool.
  Reuse and refine existing tools; create new entries only after the Tool Writer
  Agent (see .agents/skills/core/tool-writer/SKILL.md) has confirmed no overlap.
maintained_by: Tool Writer Agent (.agents/skills/core/tool-writer/SKILL.md)
adr_mandate: Every new tool or breaking change to an existing tool requires an ADR in {{ cookiecutter.adr_path }}/
---

# Tool Index — {{ cookiecutter.project_name }}

> **Agents:** Read this file **before** writing any new tool. If the capability
> you need already exists, extend it. If you must create a new tool, add an
> entry here as part of the same commit (Tool Writer Phase 3).

---

## Schema Reference

Each entry below follows this schema:

```yaml
# Required fields
path:         # path relative to project root
domain:       # top-level domain bucket (ci | software/discovery | hardware/systems | ...)
status:       # stable | experimental | deprecated
output:       # where final payload goes: json-stdout | markdown-file | sqlite-db | text-stdout
dependencies: # Python packages or external binaries required beyond stdlib
invoked_by:   # agent skills that call this tool
```

---

## Domain: `ci` — CI/CD Gate & Telemetry

### `check_adr_gate`

```yaml
path:         tools/check_adr_gate.py
domain:       ci
status:       stable
output:       text-stdout   # human-readable; exits 0 (pass) or 1 (fail)
dependencies: [stdlib]
invoked_by:   [.github/workflows/ci.yml, PreToolUse hook]
```

**How to Use**

```bash
# Pipe changed-file list from git
git diff --name-only HEAD~1 | python tools/check_adr_gate.py \
    --new-files "$(git diff --name-only --diff-filter=A HEAD~1)" \
    --commit-message "feat: add new feature"

# Explicit file lists
python tools/check_adr_gate.py \
    --changed-files "{{ cookiecutter.library_path }}/{{ cookiecutter.package_name }}/module.py" \
    --new-files     "{{ cookiecutter.adr_path }}/ADR-0001-new-decision.md" \
    --commit-message "feat: add new feature"

# Bypass for trivial fixes (typos, comments)
python tools/check_adr_gate.py --skip-adr
# OR: include [skip-adr] in the commit message
```

**When to Use**

- Automatically in CI (`adr-gate` job, blocks merge on failure).
- As a local pre-push check before opening a PR.
- Never call manually during development; the `PreToolUse` hook handles real-time enforcement.

**Constraints**

- Guarded patterns are hardcoded to `{{ cookiecutter.library_path }}/{{ cookiecutter.package_name }}/**/*.py`. Edit `GUARDED_PATTERNS` in the script to add new protected paths.
- `--skip-adr` is a bypass mechanism for trivial fixes only; misuse defeats the ADR mandate.
- Reads from `stdin` when `--changed-files` is omitted and stdin is not a TTY.

**Example**

```bash
# In .github/workflows/ci.yml:
{% raw %}
git diff --name-only ${{ github.event.before }} ${{ github.sha }} | \
  python tools/check_adr_gate.py \
    --new-files "$(git diff --name-only --diff-filter=A ${{ github.event.before }} ${{ github.sha }})" \
    --commit-message "${{ github.event.head_commit.message }}"
{% endraw %}
```

---

### `install_hooks`

```yaml
path:         tools/install_hooks.sh
domain:       ci
status:       stable
output:       text-stdout   # confirmation messages; exits 0 on success
dependencies: [bash, git]
invoked_by:   [hooks/post_gen_project.py (auto), manual]
```

**How to Use**

```bash
# Run once after cloning or generating the project
bash tools/install_hooks.sh
```

**When to Use**

- Automatically called by `hooks/post_gen_project.py` at generation time.
- Call manually after cloning the repository on a new machine, or after accidentally deleting `.git/hooks/`.

**Constraints**

- Requires a `.git/` directory (must be inside a git repository).
- Overwrites any existing `.git/hooks/pre-commit` without backup. If you have custom pre-commit logic, merge it with the generated hook before running.
- The installed hook calls `python tools/check_adr_gate.py` — Python must be on PATH.

**Example**

```bash
# After cloning
git clone git@github.com:myuser/my-project.git && cd my-project
bash tools/install_hooks.sh
# Expected output:
# [cornerstone:hooks] Installed: /path/to/.git/hooks/pre-commit
# [cornerstone:hooks] ADR gate will run on every commit.
```

---

### `emit_ci_event`

```yaml
path:         tools/emit_ci_event.py
domain:       ci
status:       stable
output:       text-stdout   # silent on success; warnings to stderr
dependencies: [stdlib]      # no third-party imports — runs before pip install
invoked_by:   [.github/workflows/ci.yml]
```

**How to Use**

```bash
python tools/emit_ci_event.py \
    --adr-gate-passed true \
    --tests-passed    true \
    --lint-passed     true \
    --run-id    "$GITHUB_RUN_ID" \
    --ref       "$GITHUB_REF" \
    --commit-sha "$GITHUB_SHA" \
    --duration-ms 12000
```

**When to Use**

- At the end of the `test` job in CI to push a `ci.run` event to the Observability Service.
- No-op when `AGENTIC_TELEMETRY_URL` is unset — safe to call unconditionally.

**Constraints**

- Fires-and-forgets over HTTP in a background thread; waits at most 4 s for delivery.
- Requires `AGENTIC_TELEMETRY_URL` environment variable (set in GitHub Actions secrets).
- Intentionally uses only stdlib — must not import project packages.

**Example**

```bash
# Emit after test suite completes
python tools/emit_ci_event.py \
    --adr-gate-passed "$ADR_PASSED" \
    --tests-passed    "$TESTS_PASSED" \
    --lint-passed     "$LINT_PASSED" \
    --duration-ms     "$DURATION_MS"
```

---

### `sync_agents`

```yaml
path:         tools/sync_agents.sh
domain:       ci
status:       stable
output:       text-stderr   # progress/warnings; exit 0 always (never blocks session)
dependencies: [gh CLI (authenticated)]
invoked_by:   [.claude/settings.json UserPromptSubmit hook]
```

**How to Use**

```bash
# Normal sync (throttled to once per 24 h)
bash tools/sync_agents.sh

# Force sync regardless of timestamp
bash tools/sync_agents.sh --force
```

**When to Use**

- Automatically at session start via the `UserPromptSubmit` hook. Do not call manually unless forcing a refresh after a template release.
- Use `--force` after a Cornerstone template release to pull updated skills immediately.

**Constraints**

- Requires `gh` CLI installed and `gh auth login` completed.
- Silent skip (exit 0) when `gh` is missing or unauthenticated — never blocks the session.
- Writes `.agents/.last_sync` timestamp; sync is skipped if age < 86 400 s.
- Overwrites `.agents/skills/` content; local-only skill additions survive only if they are not present in the upstream template.

**Example**

```bash
# Force refresh after a new Cornerstone release
bash tools/sync_agents.sh --force
# Expected output (stderr): [cornerstone:sync] Skills synced successfully.
```

---

## Domain: `software/discovery` — Codebase Analysis

> All tools in this domain are **stateless** (read-only) unless they write to
> a SQLite database. They are invoked by the `software-archeologist` and
> `retro-engineer` skills. Output goes to `stdout` (JSON/Markdown/DOT) or a
> SQLite file; all logging goes to `stderr`.

---

### `retro-engineer` (`main.py`)

```yaml
path:         tools/software/discovery/main.py
domain:       software/discovery
status:       stable
output:       markdown-file | json-stdout | dot-stdout
dependencies: [stdlib]   # delegates to other modules in this directory
invoked_by:   [software-archeologist, retro-engineer]
```

**How to Use**

```bash
python tools/software/discovery/main.py [PATH] [OPTIONS]

Options:
  --output, -o  Output file path          (default: output/retro-report.md)
  --format, -f  markdown | json | dot     (default: markdown)
  --depth,  -d  Max call tree depth       (default: 6)
  --json        Also emit .json alongside the markdown report
```

**When to Use**

- Entry point for full-codebase archaeology. Start here when a new codebase arrives.
- Delegates to `language_detector`, `structure_mapper`, `call_tree`, `api_mapper`, `decision_extractor`, `reporter` in sequence.
- Use `--format dot` to pipe into Graphviz for a visual call graph.

**Constraints**

- Does not parse binary files; hand off to `decompiler_manager` first.
- Call tree depth > 10 may produce very large outputs on deeply nested codebases.
- SQL-heavy codebases: run `sql_procedure_analyzer` separately for richer SQL topology.

**Example**

```bash
python tools/software/discovery/main.py /path/to/legacy \
    --output output/retro-report.md \
    --format markdown \
    --depth 8
```

---

### `language_detector`

```yaml
path:         tools/software/discovery/language_detector.py
domain:       software/discovery
status:       stable
output:       json-stdout
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py), software-archeologist]
```

**How to Use**

```python
# Used as a library module by main.py; not a CLI tool
from language_detector import detect_language
tech_stack = detect_language(Path("/path/to/codebase"))
```

**When to Use**

- First step in any archaeology pipeline to identify languages, build systems, and framework fingerprints before deeper analysis.
- Returns a `tech_stack` dict consumed by `structure_mapper`, `call_tree`, and `api_mapper`.

**Constraints**

- Detection is heuristic (file extensions + filename patterns). May misidentify polyglot projects.
- Does not execute code; safe to run on untrusted codebases.

**Example**

```python
tech_stack = detect_language(Path("."))
# {"primary_language": "Python", "languages": [...], "build_system": "pyproject", ...}
```

---

### `structure_mapper`

```yaml
path:         tools/software/discovery/structure_mapper.py
domain:       software/discovery
status:       stable
output:       json-stdout   # dict: {tree, modules, entry_points, public_api}
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py)]
```

**How to Use**

```python
from structure_mapper import map_structure
structure = map_structure(path=Path("/codebase"), tech_stack=tech_stack)
# Returns: {tree, modules:[{name, path, classes, functions, imports}], entry_points, public_api}
```

**When to Use**

- After `language_detector`. Produces the module/class map consumed by `call_tree` and `reporter`.
- Use when you need to enumerate public API surface or discover entry points.

**Constraints**

- Python parsing uses AST — syntax errors in target code will cause that file to be skipped (logged to stderr).
- C/C#/Java support is regex-based and less precise than the Python AST parser.

**Example**

```python
structure = map_structure(Path("/legacy"), tech_stack)
entry_points = structure["entry_points"]   # ["main.py", "cli.py"]
```

---

### `call_tree`

```yaml
path:         tools/software/discovery/call_tree.py
domain:       software/discovery
status:       stable
output:       json-stdout   # dict: {edges, graph, dot, entry_flows, external_calls}
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py)]
```

**How to Use**

```python
from call_tree import build_call_tree
graph = build_call_tree(path=Path("/codebase"), tech_stack=tech_stack, structure=structure)
# graph["dot"] → Graphviz DOT string; pipe to: dot -Tsvg > callgraph.svg
```

**When to Use**

- After `structure_mapper`. Reveals execution flow from entry points to leaves.
- Use `graph["dot"]` output with Graphviz to produce a visual execution graph.
- `graph["external_calls"]` identifies hardware/API boundaries.

**Constraints**

- Call resolution is static (no runtime tracing). Dynamic dispatch (e.g., `getattr`, decorators) will be missed.
- DOT output may be very large for codebases with > 1 000 functions; consider filtering by depth.

**Example**

```bash
python tools/software/discovery/main.py /legacy --format dot | dot -Tsvg > docs/call-graph.svg
```

---

### `api_mapper`

```yaml
path:         tools/software/discovery/api_mapper.py
domain:       software/discovery
status:       stable
output:       json-stdout   # dict keyed by API group (winscard, libnfc, pyserial, ...)
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py)]
```

**How to Use**

```python
from api_mapper import map_apis
api_calls = map_apis(path=Path("/codebase"), tech_stack=tech_stack)
# {"winscard": [{function, file, line, args}], "libnfc": [...], ...}
```

**When to Use**

- To inventory which external system APIs (hardware, network, OS) a codebase calls, and from where.
- Extend `API_GROUPS` in the source if the target codebase uses APIs not in the default list.

**Constraints**

- Pattern matching is regex-based. Aliased imports or indirect calls will be missed.
- Adding new API groups requires editing `api_mapper.py` and writing a new ADR.

**Example**

```python
api_calls = map_apis(Path("/legacy"), tech_stack)
smart_card_calls = api_calls.get("winscard", [])
```

---

### `decision_extractor`

```yaml
path:         tools/software/discovery/decision_extractor.py
domain:       software/discovery
status:       stable
output:       json-stdout   # list of Decision objects: {kind, description, file, line, snippet, rationale}
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py), decision-logger skill]
```

**How to Use**

```python
from decision_extractor import extract_decisions
decisions = extract_decisions(path=Path("/codebase"), tech_stack=tech_stack)
# [{"kind": "constant", "description": "...", "file": "...", "line": 42, ...}]
```

**When to Use**

- When the `decision-logger` skill needs to surface implicit architectural choices embedded in code.
- Run on leaf procedures first (bottom-up protocol) to build a foundation before tackling orchestrators.
- All findings must be logged to `output/findings/FINDINGS.md` using the F-XXX format.

**Constraints**

- Extracts only statically visible decisions. Runtime-computed constants are not detected.
- Comment-based rationale extraction relies on proximity (comment immediately before the constant).

**Example**

```python
decisions = extract_decisions(Path("/legacy"), tech_stack)
hardcoded = [d for d in decisions["decisions"] if d["kind"] == "constant"]
```

---

### `reporter`

```yaml
path:         tools/software/discovery/reporter.py
domain:       software/discovery
status:       stable
output:       markdown-file | json-stdout | dot-stdout
dependencies: [stdlib]
invoked_by:   [retro-engineer (main.py)]
```

**How to Use**

```python
from reporter import generate_report
report = generate_report(
    target=Path("/codebase"),
    tech_stack=tech_stack,
    structure=structure,
    call_tree=graph,
    api_calls=api_calls,
    decisions=decisions,
    fmt="markdown",   # "markdown" | "json" | "dot"
)
```

**When to Use**

- Final step in the `retro-engineer` pipeline. Synthesizes all upstream analysis artifacts into a single report.
- Do not call in isolation; run `main.py` instead, which orchestrates the full pipeline.

**Constraints**

- Input dicts must come from the other discovery tools; arbitrary dicts may produce incomplete sections.

---

### `sql_procedure_analyzer`

```yaml
path:         tools/software/discovery/sql_procedure_analyzer.py
domain:       software/discovery
status:       stable
output:       sqlite-db     # output/analysis_dbs/codebase_index.db
dependencies: [stdlib]
invoked_by:   [software-archeologist, retro-engineer]
```

**How to Use**

```bash
python tools/software/discovery/sql_procedure_analyzer.py \
    --path /path/to/sql/procedures \
    --db   output/analysis_dbs/codebase_index.db
```

**When to Use**

- When the target system is SQL Server–heavy. Run **before** `sql_topology` and `query_trace`.
- Builds `sql_dependencies` and `sql_metrics` tables used by the SQL topology chain.
- Always start from leaf procedures (bottom-up protocol per AGENTS.md).

**Constraints**

- Parses T-SQL syntax only. PL/pgSQL or MySQL dialects require extending the parser.
- Default DB path is `output/analysis_dbs/codebase_index.db`; pass `--db` to override.
- SQLite DB is ephemeral — not committed to the repository.

**Example**

```bash
python tools/software/discovery/sql_procedure_analyzer.py \
    --path /mnt/legacy/sql/StoredProcedures \
    --db   output/analysis_dbs/codebase_index.db
```

---

### `sql_topology`

```yaml
path:         tools/software/discovery/sql_topology.py
domain:       software/discovery
status:       stable
output:       text-stdout   # tabular: procedure name, complexity, line count
dependencies: [stdlib]
invoked_by:   [software-archeologist]
```

**How to Use**

```bash
python tools/software/discovery/sql_topology.py \
    --db        output/analysis_dbs/codebase_index.db \
    --limit     20 \
    --max-lines 200     # optional: filter by max line count
```

**When to Use**

- After `sql_procedure_analyzer` has populated the DB.
- To identify **leaf procedures** (those that call no others) — the correct starting point for bottom-up archaeology.
- Higher `complexity_score` = analyze first.

**Constraints**

- Reads from the `sql_metrics` and `sql_dependencies` tables written by `sql_procedure_analyzer`.
- `--max-lines` filter is useful for finding manageable entry points when working with large codebases.

**Example**

```bash
# Find the top 10 leaf procedures with ≤ 100 lines (good archaeology starting points)
python tools/software/discovery/sql_topology.py \
    --db output/analysis_dbs/codebase_index.db \
    --limit 10 --max-lines 100
```

---

### `sql_logic_parser`

```yaml
path:         tools/software/discovery/sql_logic_parser.py
domain:       software/discovery
status:       stable
output:       markdown-file | json-stdout
dependencies: [stdlib]
invoked_by:   [software-archeologist]
```

**How to Use**

```bash
python tools/software/discovery/sql_logic_parser.py \
    --file /path/to/procedure.sql \
    --output output/specs/procedure_spec.md
```

**When to Use**

- On individual T-SQL stored procedures after identifying them via `sql_topology`.
- Produces a structured Markdown specification of fields, filters, joins, and complex transformations.
- Required by the **Traceability Mandate**: every legacy transformation must be "excavated" before re-implementation.

**Constraints**

- Regex-based; complex nested CTEs or dynamic SQL may not parse fully. Log gaps in `output/findings/FINDINGS.md`.
- Designed for T-SQL (SQL Server). PostgreSQL or MySQL syntax may need parser extension.

**Example**

```bash
python tools/software/discovery/sql_logic_parser.py \
    --file /legacy/procedures/usp_CalculateWPC.sql \
    --output output/specs/usp_CalculateWPC_spec.md
```

---

### `query_trace`

```yaml
path:         tools/software/discovery/query_trace.py
domain:       software/discovery
status:       stable
output:       text-stdout   # tabular match list with metrics
dependencies: [stdlib]
invoked_by:   [software-archeologist]
```

**How to Use**

```bash
python tools/software/discovery/query_trace.py \
    --db   output/analysis_dbs/codebase_index.db \
    --proc "usp_CalculateWPC"   # partial name; uses LIKE matching
```

**When to Use**

- After `sql_procedure_analyzer` has populated the DB.
- To trace a specific procedure by name and retrieve its metrics (line count, CRUD ops, complexity score).
- Useful when you know a procedure name from domain knowledge and need its analysis metadata.

**Constraints**

- Fuzzy LIKE search: partial names will match multiple procedures. Narrow the name if results are noisy.
- Requires both `sql_metrics` and `files` tables (created by `sql_procedure_analyzer`).

**Example**

```bash
python tools/software/discovery/query_trace.py \
    --db output/analysis_dbs/codebase_index.db \
    --proc "CalculateWPC"
```

---

### `squit_client`

```yaml
path:         tools/software/discovery/squit_client.py
domain:       software/discovery
status:       stable
output:       json-stdout
dependencies: [requests]
invoked_by:   [software-archeologist, squit skill]
```

**How to Use**

```bash
# Requires SQUIT_API_KEY in .env or environment
export SQUIT_API_KEY="your-key-here"

python tools/software/discovery/squit_client.py \
    --query "WPC calculation stored procedures" \
    --limit 10
```

**When to Use**

- When semantic search over DeAcero's 5.7 M legacy SQL objects is needed.
- Preferred over filesystem search when the exact procedure name is unknown but the business domain is known.
- Consult `.agents/skills/squit.md` for the full SQUIT workflow.

**Constraints**

- Requires `SQUIT_API_KEY` environment variable. If missing, the call fails with an HTTP error — check `.env` and `.env.example`.
- Requires network access to `squit-mcp.example.com`. Not usable in air-gapped environments.
- `requests` package must be installed (`pip install requests`).

**Example**

```bash
python tools/software/discovery/squit_client.py \
    --query "batch processing inventory reconciliation" \
    --domains "supply_chain" \
    --types "StoredProcedure" \
    --limit 5
```

---

### `cluster_deps`

```yaml
path:         tools/software/discovery/cluster_deps.py
domain:       software/discovery
status:       stable
output:       json-stdout   # {file: [dependencies]} grouped by manifest type
dependencies: [stdlib]
invoked_by:   [software-archeologist, retro-engineer]
```

**How to Use**

```bash
python tools/software/discovery/cluster_deps.py \
    --path /path/to/codebase \
    --output output/deps_clusters.json
```

**When to Use**

- To discover and group external package dependencies across multiple manifest files (`package.json`, `requirements.txt`, `pom.xml`, `Cargo.toml`, etc.).
- Useful for assessing migration cost and identifying shared vs. unique dependencies across sub-projects.

**Constraints**

- Reads dependency manifests only; does not resolve transitive dependencies.
- Supports: `package.json`, `requirements.txt`, `pom.xml`, `Cargo.toml`, `go.mod`, `*.csproj`. Other formats are ignored.

**Example**

```bash
python tools/software/discovery/cluster_deps.py \
    --path /legacy/monorepo \
    --output output/deps_clusters.json
```

---

### `dedup_minhash`

```yaml
path:         tools/software/discovery/dedup_minhash.py
domain:       software/discovery
status:       stable
output:       json-stdout   # list of duplicate groups: [{files: [...], similarity: 0.94}]
dependencies: [datasketch]
invoked_by:   [software-archeologist]
```

**How to Use**

```bash
pip install datasketch   # if not already installed

python tools/software/discovery/dedup_minhash.py \
    --path      /path/to/codebase \
    --threshold 0.9 \
    --num-perm  128 \
    --output    output/duplicates.json
```

**When to Use**

- To identify near-duplicate code files before re-implementation (avoids re-implementing the same logic multiple times).
- Run after `structure_mapper` when suspecting copy-paste proliferation in the legacy system.

**Constraints**

- N-gram tokenization (n=5) after stripping comments and whitespace. Purely structural duplicates (same logic, different variable names) may score below threshold.
- `datasketch` must be installed; not in stdlib.
- Large codebases (> 50 000 files) may require significant memory.

**Example**

```bash
python tools/software/discovery/dedup_minhash.py \
    --path /legacy/procedures \
    --threshold 0.85 \
    --output output/proc_duplicates.json
```

---

### `code_indexer`

```yaml
path:         tools/software/discovery/code_indexer.py
domain:       software/discovery
status:       stable
output:       sqlite-db     # output/analysis_dbs/codebase_index.db
dependencies: [datasketch]
invoked_by:   [software-archeologist]
```

**How to Use**

```bash
python tools/software/discovery/code_indexer.py \
    --path /path/to/codebase \
    --db   output/analysis_dbs/codebase_index.db
```

**When to Use**

- To build a searchable SQLite index of file hashes and MinHash signatures for the full codebase.
- Used as the persistence layer consumed by `dedup_minhash`, `query_trace`, and `sql_topology`.
- Run once at the start of an archaeology session; re-run with `--force` if source files change.

**Constraints**

- Shares the same default DB path as `sql_procedure_analyzer` (`output/analysis_dbs/codebase_index.db`). Run both against the same DB.
- `datasketch` required.
- DB is ephemeral and not committed to the repository.

**Example**

```bash
python tools/software/discovery/code_indexer.py \
    --path /legacy \
    --db   output/analysis_dbs/codebase_index.db
```

---

### `decompiler_manager`

```yaml
path:         tools/software/discovery/decompiler_manager.py
domain:       software/discovery
status:       stable
output:       files         # output/decompiled/dotnet/<name>/ or output/decompiled/java/<name>/
dependencies: [ilspycmd (.NET), cfr-cli (Java)]   # external binaries
invoked_by:   [software-archeologist]
```

**How to Use**

```python
from decompiler_manager import DecompilerManager
dm = DecompilerManager(output_base="output/decompiled")

dm.decompile_dotnet("legacy.dll")   # requires ilspycmd
dm.decompile_java("legacy.jar")     # requires cfr CLI
```

**When to Use**

- When source code is unavailable and only compiled binaries (`.dll`, `.exe`, `.jar`, `.class`) are present.
- Run **before** `retro-engineer`/`main.py` — decompile first, then point the analysis tools at the output directory.

**Constraints**

- `ilspycmd` installation: `dotnet tool install -g ilspycmd`
- `cfr` installation: download `cfr-<version>.jar` from GitHub releases; wrap in a shell script named `cfr` on PATH.
- Decompiled output is not always equivalent to original source — treat as approximate.
- Output directories may be large for complex assemblies.

**Example**

```bash
# Step 1: decompile
python -c "
from tools.software.discovery.decompiler_manager import DecompilerManager
dm = DecompilerManager()
dm.decompile_dotnet('/mnt/legacy/bin/LegacyApp.dll')
"
# Step 2: run full analysis on decompiled output
python tools/software/discovery/main.py output/decompiled/dotnet/LegacyApp/
```

---

### `dll_unpacker`

```yaml
path:         tools/software/discovery/dll_unpacker.py
domain:       software/discovery
status:       stable
output:       files         # output/unpacked_dll/<name>/ — version info, resources, symbols
dependencies: [pefile]
invoked_by:   [software-archeologist]
```

**How to Use**

```python
from dll_unpacker import DLLUnpacker
unpacker = DLLUnpacker(output_base="output/unpacked_dll")
unpacker.unpack("legacy.dll")
```

**When to Use**

- To extract metadata, resources, import tables, and export symbols from Windows `.dll` or `.exe` files **without decompiling**.
- Use before `decompiler_manager` to quickly assess what a binary exposes (APIs, version strings, embedded manifests).
- Feeds into `api_mapper` by revealing import/export lists.

**Constraints**

- `pefile` required: `pip install pefile`.
- Windows PE format only — does not handle ELF (Linux) or Mach-O (macOS) binaries.
- Does not decompile code; combine with `decompiler_manager` for full source recovery.

**Example**

```bash
python -c "
from tools.software.discovery.dll_unpacker import DLLUnpacker
DLLUnpacker().unpack('/mnt/legacy/bin/SmartCardDriver.dll')
"
# Output: output/unpacked_dll/SmartCardDriver/{version_info.json, exports.json, imports.json}
```

---

### `kedro_lineage_builder`

```yaml
path:         tools/software/discovery/kedro_lineage_builder.py
domain:       software/discovery
status:       stable
output:       files         # YAML pipeline definitions + Markdown lineage docs in output/<dir>/
dependencies: [stdlib, pyyaml]
invoked_by:   [software-archeologist, retro-engineer]
```

**How to Use**

```python
from kedro_lineage_builder import KedroLineageBuilder
builder = KedroLineageBuilder(db_path="output/analysis_dbs/codebase_index.db")
builder.build(output_dir="output/kedro_pipelines")
```

**When to Use**

- After `sql_procedure_analyzer` has populated the DB — derives Kedro-compatible pipeline YAML and lineage documentation from the SQL dependency graph.
- Use when the modernization target is a Kedro data pipeline (standard for DeAcero GCP migrations).

**Constraints**

- Requires the `sql_metrics` table populated by `sql_procedure_analyzer`.
- `pyyaml` required: `pip install pyyaml`.
- SQL summary heuristic (`summarize_sql`) is pattern-based — verify generated pipeline semantics manually.

**Example**

```python
builder = KedroLineageBuilder("output/analysis_dbs/codebase_index.db")
builder.build("output/kedro_pipelines")
# Produces: output/kedro_pipelines/pipeline.yml + lineage.md
```

---

## Domain: `hardware/*` — Hardware Interfacing

> **Per the New Stack Mandate** (see `tools/hardware/systems/INDEX.md`):
> hardware tool directories are intentionally empty. When an agent needs to
> interface with embedded systems, smart cards, serial ports, BLE, NFC, or
> USB HID, it MUST invoke the **Tool Writer Agent**
> (`.agents/skills/core/tool-writer/SKILL.md`) to generate a new tool in the
> appropriate subdirectory. Do not create hardware tools directly.

| Subdirectory | Purpose | Status |
|---|---|---|
| `tools/hardware/systems/` | Embedded systems, smart card interfacing | Empty — Tool Writer generates on demand |
| `tools/hardware/wireless/` | BLE, NFC/RFID interfacing | Empty — Tool Writer generates on demand |

---

## Adding a New Tool

1. Invoke the Tool Writer Agent (`.agents/skills/core/tool-writer/SKILL.md`).
2. Tool Writer confirms no existing tool covers the need (deduplication check against this index).
3. Tool Writer writes the tool to `tools/<domain>/<subdomain>/<tool-name>/`.
4. Tool Writer writes an ADR: `tools/<domain>/<subdomain>/<tool-name>/ADR/<NNNN>_<name>_adr.md`.
5. Tool Writer adds an entry to **this file** following the schema at the top.
6. All three files (tool + ADR + index update) are committed together.

> Commit message convention: `feat(tools): add <tool-name> for <purpose>`
