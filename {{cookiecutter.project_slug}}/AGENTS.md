# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate

* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Understand, document, build, and evolve this codebase with full traceability.

## 2. Repository Layout

```
{{cookiecutter.project_slug}}/
├── CLAUDE.md            <- Claude Code entry point (imports this file)
├── AGENTS.md            <- single source of truth for all AI agents
├── .agents/skills/              <- agent skill files
├── tools/               <- project tooling (ADR gate, analysis scripts)
├── .github/workflows/   <- CI/CD
│
├── {{cookiecutter.library_path}}/           <- LIBRARY
│   ├── {{cookiecutter.package_name}}/       <- Python package
│   ├── tests/
│   ├── pyproject.toml
│   └── README.md
│
└── {{cookiecutter.adr_path}}/               <- ARCHITECTURE DECISIONS
    └── index.md
```

## 3. Initialization & Setup

**CRITICAL: UPON FIRST ENTERING THIS REPOSITORY**, you MUST autonomously verify if the environment is initialized. Check if the `.venv` directory exists in the project root. If it does NOT exist, you MUST run the following commands immediately before proceeding with the user's request:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

Run environment setup before any analysis. Do not ask the user.

* **Windows:** `setup\install.bat`
* **Linux / macOS:** `bash setup/install.sh`
* **Install dependencies**: `pip install -e ".[dev]"`
* **Lint**: `ruff check {{cookiecutter.package_name}}/ tests/`
* **Type check**: `mypy {{cookiecutter.package_name}}/`
* **Run tests**: `pytest tests/ -v`

**Semantic Code Search:** If a Semantic Code Search MCP is configured for this project, consult `.agents/skills/semantic-code-search.md` to use it. Query by business meaning to find relevant code, then start the Archeologist flow and output lineage and `.feature` BDD files. If no MCP is configured, use `tools/software/discovery/` tools directly.

**Setup Failure Protocol:** Run setup silently. Continue with available tools and note gaps.

## 3b. Search & Analysis Exclusions (MANDATORY)

When performing any codebase search, file traversal, or analysis, **always exclude**:

```
.venv/   venv/   env/   __pycache__/   *.egg-info/
.git/    node_modules/   dist/   build/
```

Scope Glob patterns to source directories (e.g., `src/**/*.py`). Never run `**/*.py` bare from the repo root.

## 4. Execution Directives & Permissions

The following actions are assumed granted. **NEVER block progress waiting for confirmation on these.**

* **Traceability Mandate:** Every legacy function or transformation must be "Excavated" — its meaning must be documented in Markdown specs using `sql_logic_parser.py` before re-implementation. No placeholders are permitted in the final archaeology output.
* **Bottom-Up Protocol:** Analysis MUST start from the "Leaf" procedures (those that call no others) to build a foundation of understanding before tackling orchestrators.
* **Environment:** Auto-install missing Python packages via `pip`. Execute internal tools.
* **Self-Repair Mandate:** If you detect discrepancies in agent documentation or configurations, follow this protocol to avoid duplicate upstream PRs:
  1. **Acquire sentinel** — Write `.agents/.repair_in_progress` with timestamp + description. If the file exists and is < 30 min old, abort. If stale, overwrite.
  2. **Apply local fix** — Fix and commit: `fix(agents): self-repair <description>`.
  3. **Check upstream** — Run `gh pr list --repo deagentic/cornerstone --search "self-repair" --state open --json number,title`. If a PR exists, log it and skip.
  4. **Open upstream PR** (only if step 3 returned empty) — Clone `git@github.com:deagentic/cornerstone.git`, apply fix, open PR titled `fix(agents): self-repair <description>`.
  5. **Release sentinel** — Delete `.agents/.repair_in_progress`.

**STOP & ASK PERMISSION ONLY FOR:**
* Writing outside this repository.
* Modifying system configurations.
* Executing destructive write-operations to hardware or external services.

## 5. Context & Knowledge Management

```
Raw discovery
    |
output/findings/FINDINGS.md  <-  append entry
    |
context/run_context.md        <-  update confirmed facts
    |
knowledge/                    <-  canonical reference docs
    |
{{cookiecutter.adr_path}}/    <-  open ADR only when a decision is made
```

## 6. Agent Skills (`.agents/skills/`)

| Skill                          | Purpose                                          |
| ------------------------------ | ------------------------------------------------ |
| [[squit]].md                   | Initial environment workflow & semantic SQL DB   |
| [[architect]].md               | System design, component boundaries, ADR-first   |
| [[code-reviewer]].md           | Code quality, security, ADR coverage check       |
| [[adr-writer]].md              | Write and maintain Architecture Decision Records |
| [[decision-logger]].md         | Extract decisions embedded in code               |
| [[unknown-domain-protocol]].md | What to do when encountering something unknown   |

## 7. Role Separation

| Role                 | Skill              | Handles                                     |
| -------------------- | ------------------ | ------------------------------------------- |
| **[[Archeologist]]** | domain specialists | Reading, probing, documenting existing code |
| **[[Architect]]**    | `architect`        | Designing and writing NEW code              |
| **[[Reviewer]]**     | `code-reviewer`    | Reviewing all changes before merge          |

## 8. Output Standards

* `output/findings/FINDINGS.md` -- archaeology ledger (update on every finding)
* `output/probe_results.json` -- hardware/system probe output
* `output/retro-report.md` -- codebase analysis report

## 9. Layer Separation

| Layer | Location | What it is |
|-------|----------|------------|
| **Library** | `{{cookiecutter.library_path}}/` | Reusable package |
| **Experiment** | `experiments/` | Isolated probes to test behavior |

Rules:
* Libraries must be importable independently
* Install with `pip install -e "{{cookiecutter.library_path}}/.[extras]"` from repo root
* Every component must have its own ADR trail

## 10. Experiment Isolation

All code executions for testing behavior run in Docker containers.

* Experiment Dockerfiles live in `experiments/docker/`
* Results are written to `output/` via volume mounts
* Exception: hardware experiments may run natively when Docker cannot pass through the device

## 11. ADR-First Mandate

**HARD STOP. No exceptions. No bypasses except trivial fixes.**

> **You must write an ADR before changing any library source code.**

This applies to:
- Any file in `{{cookiecutter.library_path}}/{{cookiecutter.package_name}}/*.py`
- Any new library module added to `{{cookiecutter.library_path}}/`

### The rule

1. **Discovery** -- identify the design decision or integration change needed
2. **Write the ADR** -- create `{{cookiecutter.adr_path}}/ADR-NNNN-<decision-title>.md`
   - Next sequence number from `{{cookiecutter.adr_path}}/index.md`
   - Document: context, considered options, decision, positive/negative consequences
   - Include `Implementation: {{cookiecutter.library_path}}/...` link
   - Add to `{{cookiecutter.adr_path}}/index.md`
3. **Then write the code** -- commit the ADR and the code change together

### CI enforcement

`tools/check_adr_gate.py` runs on every push and PR.
It exits 1 (blocks merge) if library files change without a new `ADR-*.md`.

**Bypass** (trivial fixes only): add `[skip-adr]` to the commit message.

### Decision table

| Requires ADR | `[skip-adr]` OK |
|---|---|
| New public API | Typo fix in docstring |
| Changed behavior of existing API | Comment clarification |
| New cryptographic primitive | Test addition for existing behavior |
| New threading model | Dependency version bump |
| Any breaking change | Lint/format fix |
