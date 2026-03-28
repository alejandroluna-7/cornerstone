# AGENTS.md — Cornerstone
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate

* **Repository:** `github.com/deagentic/cornerstone`
* **Description:** Cornerstone — the Cookiecutter template that scaffolds Python projects with Agentic CI infrastructure for DeAcero.
* **Core Objective:** Evolve, document, and improve Cornerstone, including its core agent skills (`.agents/skills/`) and ADR mandate enforcement.

## 1b. Collaborative Agentic Philosophy (The Golden Rule)
All agents operating in this repository MUST act as a unified, evolving team. We strictly adhere to the following principles:
- **Share the Knowledge:** Every time you learn a new domain quirk, solve a recurring issue, or figure out a workaround, you MUST update the `learning-protocol` o tu propio `SKILL.md`. Knowledge hoarding is an anti-pattern.
- **Unknown Domains (Zero-Day Knowledge):** If an entirely new domain or operational problem appears, you MUST instantly trigger the `learning-protocol` to document it and propose the creation of a new specialized agent skill.
- **Architectural Gatekeeping:** BEFORE writing or rewriting structural code, components, or major logic, any agent MUST first analyze the approach alongside the `architect` to govern strict compliance with existing ADRs (like Hexagonal Architecture invariants).
- **Domain Specialization:** Do not hallucinate skills outside your domain. If you are a database-expert, do not write React UI code — instead, delegate to the `stitch-design` agents.
- **Use and Improve:** Always read the available `SKILL.md` pool to check if another agent has already solved part of your problem. If an existing agent's skill is flawed or lacking, **refactor and improve that agent's `SKILL.md`** rather than bypassing them.
- **Just-In-Time Instantiation:** Agents must be invoked exactly when their specific domain context is needed, avoiding massive monolithic contexts.

## 2. Core Routing Directives
You are operating within the Agentic CI template repository itself. Your behavior must be highly structured and strictly delegated to specialized sub-agents. All agent skills and instructions are located in `.agents/skills/`.

Depending on your platform (Gemini, Claude, Cursor), either use the `/activate_skill` tool OR read the corresponding `SKILL.md` file before proceeding:

1. **Reverse Engineering & Analysis**: If asked to reverse engineer, analyze, GENERATE THE EXECUTIONS GRAPH, or BACKTRACK the template or hooks, you MUST read/activate `.agents/skills/software/discovery/software-archeologist/SKILL.md`.
2. **Tool Creation**: If you determine a new tool or script is needed, or if instructed to create one, DO NOT write it yourself. You MUST read/activate `.agents/skills/core/tool-writer/SKILL.md` and delegate the task.
3. **Architecture**: If asked to design a system, review component boundaries, or make structural trade-offs, you MUST read/activate `.agents/skills/software/architecture/architect/SKILL.md`.
4. **Behavior Driven Development**: If asked to write Gherkin specs or BACKTRACK TO BDD FEATURE FILES, you MUST read/activate `.agents/skills/software/quality/bdd-writer/SKILL.md`.
5. **Decision Logging**: If analyzing code to extract why a hardcoded value or architectural choice was made, read/activate `.agents/skills/software/architecture/decision-logger/SKILL.md`.
6. **Architecture Decision Records**: If an architectural decision is made or confirmed, read/activate `.agents/skills/software/architecture/adr-writer/SKILL.md` to document it.
7. **The Learning Protocol**: If you learn a new domain concept, solve a recurring issue, discover a reusable pattern, or create a new generalized sub-agent, you MUST read/activate `.agents/skills/core/learning-protocol/SKILL.md` and persist the knowledge to the repository.
8. **Self-Repair Mandate**: If you detect any discrepancies in agent documentation or configurations (e.g., outdated file paths pointing to `skills/` instead of `.agents/skills/`), follow this protocol exactly to avoid duplicate PRs:

   1. **Acquire local sentinel** — Before starting, write `.agents/.repair_in_progress` with a timestamp and a brief description of the discrepancy. If the file already exists and is less than 30 minutes old, abort with a message: "Self-repair already in progress — skipping to avoid duplicate." If it is stale (> 30 min), overwrite it.
   2. **Apply local fix** — Fix the references across the workspace and commit locally with message `fix(agents): self-repair <description>`.
   3. **Check for open upstream PR** — Run: `gh pr list --repo deagentic/cornerstone --search "self-repair" --state open --json number,title`. If any result is returned, log the existing PR number to stderr and **skip opening a new one**.
   4. **Open upstream PR** (only if step 3 returned no results) — Clone `git@github.com:deagentic/cornerstone.git`, apply the same fix, and open a PR. Title format: `fix(agents): self-repair <description>`.
   5. **Release sentinel** — Delete `.agents/.repair_in_progress` after the PR is opened or skipped.

## 2a. Skill Scope Classification

Not all skills apply equally to DeAcero's primary SQL Server modernization workflow. Use this table to prioritize:

| Category | Skills | DeAcero primary? |
|---|---|---|
| **Core** | `learning-protocol`, `tool-writer`, `telemetry`, `version-manager` | Yes — always active |
| **Software** | `architect`, `adr-writer`, `decision-logger`, `software-archeologist`, `retro-engineer`, `bdd-writer`, `code-reviewer`, `cobol-analyst` | Yes — primary workflow |
| **Infrastructure** | `database-expert`, `gitops-expert` | Yes — SQL modernization & GCP |
| **Security** | `security-expert` | Yes — recommended on all projects |
| **Hardware** | `hardware/systems/*`, `hardware/wired/*`, `hardware/wireless/*` | Optional — available for hardware-adjacent projects; not part of the standard SQL modernization flow |
| **Design** | `stitch-design` (+ stitch-skills pipeline: `enhance-prompt`, `design-md`, `stitch-loop`, `react-components`, `shadcn-ui`, `remotion`) | Optional — activate for any UI/frontend work |

Hardware skills are included for completeness and future hardware-adjacent use cases. Do not route SQL modernization tasks to hardware skills.

## 2b. Search & Analysis Exclusions (MANDATORY)

When performing any codebase search, file traversal, or analysis — Glob, Grep, AST parsing, dependency mapping — you MUST **always exclude** the following paths:

```
.venv/
venv/
env/
__pycache__/
*.egg-info/
.git/
node_modules/
dist/
build/
```

These are generated artefacts, not source code. Traversing them wastes context tokens, produces false positives, and can cause runaway recursion in large dependency trees.

**Rule:** Any Glob pattern must be scoped to source directories (e.g., `src/**/*.py`, `tools/**/*.py`) or must explicitly exclude the above paths. Never run `**/*.py` bare against the repo root.

## 3. DEDUPLICATION MANDATE
Before writing any new tool, script, or proposing a new agent, you MUST consult this `AGENTS.md` and `docs/tools/index.md`. Reuse and refine existing capabilities. If merging two similar tools, keep the CLI contract compatible.

## 4. Initialization & Setup

This repository is a cookiecutter template. No automated setup scripts are present at the root level.
Ensure you test changes to the template by generating a local project:
`cookiecutter . --no-input`

## 5. Context & Knowledge Management

```
Raw discovery
    |
docs/findings/FINDINGS.md  <-  append entry
    |
context/run_context.md        <-  update confirmed facts
    |
docs/knowledge/                    <-  canonical reference docs
    |
docs/adr/    <-  open ADR only when a decision is made
```

## 6. ADR-First Mandate

**HARD STOP. No exceptions. No bypasses except trivial fixes.**
> **You must write an ADR before changing any template architecture or core agent skill.**

1. **Discovery** -- identify the design decision or integration change needed
2. **Write the ADR** -- create `docs/adr/ADR-NNNN-<decision-title>.md`
3. **Then write the code** -- commit the ADR and the code change together


9. **COBOL Analysis**: If asked to parse COBOL copybooks, you MUST read/activate `.agents/skills/software/discovery/cobol-analyst/SKILL.md`.
10. **Frontend & UI Design**: If asked to generate UI screens, design a frontend, convert designs to React components, build a website, or iterate on a UI, you MUST read/activate `.agents/skills/design/stitch/stitch-design/SKILL.md`.
11. **Characterization Testing**: If working with `.feature` files marked `# status: hypothesis`, or if asked to verify inferred SP behavior, build a regression suite from legacy SQL, or surface undocumented behavior, you MUST read/activate `.agents/skills/software/quality/characterization-tester/SKILL.md`.
12. **Dependency Management Rule**: At the beginning of EVERY session, you MUST install the project's dependencies automatically locally (e.g. `pip install -e ".[dev,lint]"`). Furthermore, if you require a new library, you MUST add it explicitly to the project's `pyproject.toml` (and not standalone `requirements.txt`).
13. **Technical Documentation**: If asked to build, structure, or update MkDocs sites, static documentation, or READMEs, you MUST read/activate `.agents/skills/software/quality/technical-writer/SKILL.md`.
14. **Semantic Versioning**: If asked about the current version, the next version, how to cut a release, or how to configure the versioning hook, you MUST read/activate `.agents/skills/core/version-manager/SKILL.md`.

## 7. Archetype Reference Implementations (`services/`)

`services/` contains **live, working examples** of each Cornerstone archetype.
They are simultaneously real deployed services AND the canonical examples agents
use when generating a new project of that type. See ADR-0023.

| Service | Archetype | Stack | Deployed at |
|---------|-----------|-------|-------------|
| `services/graph-service/` | `mcp-only` | FastMCP + hexagonal architecture | internal |
| `services/observability/` | `api` | FastAPI + PostgreSQL + Alembic + dashboard | kronosb.com (pending) |

When adding a new archetype, add its reference implementation to `services/` and its
stack dependencies to the `[lint]` extras in `pyproject.toml`.

## 8. Starter Quality Gate (MANDATORY)

**Every Cornerstone starter shipped in `cornerstone/data/starters/` MUST satisfy the following quality gate before being merged or released. No exceptions.**

### 8.1 What "operative and 100% coverage" means

A starter is considered valid only when ALL of the following hold:

1. **It generates a working project** — `cornerstone new` (or `cookiecutter`) completes without error.
2. **Unit tests pass at generation time** — `pytest tests/unit/ -v` exits 0 on the freshly generated project (no modifications).
3. **BDD scenarios pass at generation time** — `pytest tests/step_defs/ -v` exits 0 (Gherkin features + step defs fully wired via `scenarios()`).
4. **Coverage is 100%** — `pytest --cov=<package> --cov-fail-under=100` passes; every line in `src/` is exercised by either a unit or BDD test.
5. **The scaffold is RED-then-GREEN** — stubs are intentionally minimal but MUST already implement enough to make the scaffold example tests pass. The first sprint goal is to go green on the *domain* tests, not to survive a broken scaffold.

### 8.2 Validation protocol for a new or modified starter

When you create or significantly change a starter, follow this exact sequence:

```bash
# 1. Generate the project into a temp dir
python -c "
from cookiecutter.main import cookiecutter
cookiecutter('cornerstone/data/starters/<starter>', no_input=True, output_dir='/tmp/starter_qa')
"

# 2. Install deps (no asyncpg, no real services needed — stubs cover all I/O)
cd /tmp/starter_qa/<project_slug>
pip install -e ".[dev]"          # or: pip install <required deps manually>

# 3. Run full test suite with coverage
PYTHONPATH=. pytest tests/ -v --cov=<package_name> --cov-fail-under=100

# 4. Verify all tests pass, exit 0
```

If step 3 fails:
- **Import errors** → fix lazy initialization / missing stubs in the template.
- **BDD scenarios not collected** → ensure `tests/step_defs/test_<feature>.py` calls `scenarios("../features/<feature>.feature")`.
- **Assertions fail** → the scaffold implementation must return a real (non-error) response for example inputs.

### 8.3 Patterns that MUST exist in every starter

| Pattern | Purpose |
|---------|---------|
| `tests/features/<domain>.feature` | Gherkin contract (immutable spec) |
| `tests/step_defs/conftest.py` | Shared fixtures (stub store, app factory) |
| `tests/step_defs/test_<domain>.py` | `scenarios()` binding — **required or BDD never runs** |
| `tests/unit/test_service.py` | Pure domain unit tests (no I/O) |
| `pyproject.toml` with `[tool.pytest.ini_options]` | `testpaths = ["tests"]` configured |

### 8.4 CI enforcement

The Cornerstone CI suite (`tests/test_starters_live.py`) generates each starter,
installs its deps, and runs `pytest` against it. A starter that breaks this test
MUST NOT be merged. To add a new starter to the live test matrix, append it to
`STARTERS_UNDER_TEST` in `tests/test_starters_live.py`.

### 8.5 Technology constraints for starters

- **No `asyncpg` at import time** — DB engines must use lazy initialization so tests run without a real database (see `api` starter `app/db.py`).
- **No sync `httpx.Client` + `ASGITransport`** — use `starlette.testclient.TestClient` for sync BDD step defs in FastAPI starters.
- **No relative `StaticFiles` paths** — always resolve from `Path(__file__).resolve()` so tests pass regardless of `cwd`.
- **fastmcp `call_tool()` returns `CallToolResult`** (v3.x) — check `hasattr(result, "data")` before indexing.

### 8.6 Routing

When scaffolding or reviewing a starter, activate:
- `.agents/skills/software/quality/bdd-writer/SKILL.md` for feature file authorship.
- `.agents/skills/software/quality/code-reviewer/SKILL.md` for coverage review.
