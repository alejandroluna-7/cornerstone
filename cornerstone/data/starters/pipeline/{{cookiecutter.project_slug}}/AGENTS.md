# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Automatic Initialization

**UPON FIRST ENTERING THIS REPOSITORY**, autonomously run:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

## 2. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Build and evolve Kedro pipelines. Every behavior must trace to a `.feature` file or an ADR. Nodes are pure functions. The catalog handles all I/O.

## 3. Universal Rules

- **ADR-First:** Write an ADR before changing any file in `src/{{cookiecutter.package_name}}/`. CI enforces this via `cornerstone adr-gate`.
- **ADR Reserve-First Protocol:** Before writing an ADR, reserve its number on the `adrs` ledger branch first:
  ```bash
  git worktree add /tmp/adrs-ledger adrs
  echo "# ADR-NNNN — reserved" > /tmp/adrs-ledger/docs/adr/ADR-NNNN-<title>.md
  git -C /tmp/adrs-ledger add docs/adr/ADR-NNNN-<title>.md
  git -C /tmp/adrs-ledger commit --no-verify -m "chore: reserve ADR-NNNN — <title>"
  git push origin adrs          # fast-forward rejection = number taken — bump and retry
  git worktree remove /tmp/adrs-ledger
  ```
  Then write the full ADR on your feature branch using the reserved number.
- **ADR Gate Bypass:** For trivial fixes (bug, typo, formatting), add `[skip-adr]` as a comment in your staged change to bypass the gate. Every bypass is logged to `.adr-gate-bypasses.log`.
- **BDD-First:** All pipeline behaviors driven by `.feature` files in `tests/features/`.
- **100% Coverage:** No merge without `--cov-fail-under=100`. Tests test USAGE (given inputs → expected outputs), not implementation internals.
- **Kedronic:** Nodes are pure functions. The DataCatalog handles ALL I/O. Parameters come from `conf/base/parameters.yml` via `params:key`. Never put I/O inside a node.
- **Hexagonal MCP layer:** FastMCP tools are inbound adapters. KedroSession is the outbound adapter. Nodes never import from adapters.

## 4. Context Routing

| Working in... | Load before acting |
|---|---|
| `src/{{cookiecutter.package_name}}/domain/` | `.agents/skills/software/quality/` (Kedronic patterns: pure nodes, no I/O) |
| `src/{{cookiecutter.package_name}}/adapters/` | Read kedro-docs-mcp skill for MCP adapter patterns |
| `conf/` | Catalog/parameters changes — check `docs/adr/` for DataCatalog decisions |
| `tests/` | `.agents/skills/software/quality/tdd-developer/SKILL.md` |
| `docs/` | `.agents/skills/software/quality/` technical-writer |
| Starting a new pipeline | `.agents/skills/software/quality/tech-lead/SKILL.md` |
| Writing BDD scenarios | `.agents/skills/software/quality/bdd-writer-greenfield/SKILL.md` |
| Writing node tests | `.agents/skills/software/quality/tdd-developer/SKILL.md` |
| Reviewing code | `.agents/skills/software/quality/code-reviewer/SKILL.md` |
| Pre-merge validation | `.agents/skills/software/quality/qa-validator/SKILL.md` |
| Architecture / new pipeline | `adr-writer` skill — WRITE THE ADR FIRST |
| Kedro concepts / patterns | kedro-docs-mcp skill (or MCP server if configured) |

## 4a. TDD+BDD Workflow (mandatory for every new pipeline or node)

```
Story
 ├── 1. tech-lead      → define ACs: "given catalog inputs X, pipeline produces Y"
 ├── 2. bdd-writer-greenfield → Gherkin scenario BEFORE any code (tests/features/)
 ├── 3. tdd-developer  → write failing pytest (RED) using MemoryDataset
 ├── 4. tdd-developer  → implement pure node until green (GREEN + REFACTOR)
 ├── 5. code-reviewer  → verify node purity, no I/O, catalog entries correct
 └── 6. qa-validator   → coverage ≥ 100%, all scenarios have step defs, no regressions
```

**Invariants:**
- No node implementation without a prior failing test
- No test that mocks internals — use `MemoryDataset` to test observable outputs
- No `pd.read_csv()`, `BigQueryClient()`, or `os.getenv()` inside a node function

## 5. Kedro Conventions

### Directory structure
```
src/{{cookiecutter.package_name}}/
├── pipeline_registry.py    ← ONLY entry point for pipeline registration
├── settings.py             ← hooks and plugins
├── pipelines/<name>/
│   ├── pipeline.py         ← create_pipeline() returns Pipeline
│   └── nodes.py            ← pure transformation functions
├── adapters/inbound/mcp.py ← FastMCP tools (inbound)
├── adapters/outbound/
│   ├── runner.py           ← KedroSession adapter (outbound)
│   └── catalog.py          ← DataCatalog query adapter (outbound)
├── ports/interfaces.py     ← IPipelineRunner abstract port
└── server.py               ← composition root
```

### catalog.yml patterns
```yaml
# Pure file datasets (dev/test)
raw_data:
  type: pandas.CSVDataset
  filepath: data/01_raw/raw.csv

# Versioned datasets (automatically versioned on each run)
model:
  type: pickle.PickleDataset
  filepath: data/06_models/model.pkl
  versioned: true

# BigQuery (production — DeAcero stack)
bigquery_table:
  type: kedro_datasets.pandas.GBQTableDataset
  dataset: "{{cookiecutter.bigquery_project}}.dataset.table"
  project: "{{cookiecutter.bigquery_project}}"
  credentials: gcp_credentials
```

### Parameter access in nodes
```python
# conf/base/parameters.yml has: chunk_size: 6000
# Node signature:
def process(data: pd.DataFrame, chunk_size: int) -> pd.DataFrame: ...
# Pipeline wiring:
node(process, inputs=["raw_data", "params:chunk_size"], outputs="processed")
```

## 6. Environment & MCP Tools
{% if cookiecutter.squit_api_key %}
- **SQUIT MCP**: `squit_search`, `squit_dependencies`, `squit_impact` — legacy SQL object search
{% endif %}
{% if cookiecutter.graph_service_url %}
- **graph-service MCP**: `{{cookiecutter.graph_service_url}}` — dependency graph queries
{% endif %}
- **kedro-docs MCP**: `kedro_concept`, `kedro_pattern`, `kedro_example` — Kedro deep knowledge
- **cornerstone runtime MCP**: ADRs, skills, commit hooks

## 7. Pre-commit is the contract

All gates run locally before push. If pre-commit fails, CI will fail. There is no path to merge that bypasses pre-commit:

```
ruff lint → ruff format → mypy → import-linter → ADR gate → tests (100% coverage)
```

Run before every commit:
```bash
pre-commit run --all-files
pytest tests/ --cov=src --cov-fail-under=100
```

## Toolkit & Governance
- **Gates**: GitOps (pre-tool), ADR, SemVer, GitFlow, and Atomic Commits (CI).
- **Tools**: `.swarm/` for coordination, `tools/gitops_gate.py` for safety.
- **CLI**: Uses `cornerstone` CLI for gates instead of standalone scripts.
{% if cookiecutter.enable_rtk %}

## Token Optimisation (RTK)

RTK (Rust Token Killer) is enabled for this project. It reduces LLM token consumption
by 60–90% by filtering verbose command output before it enters the agent context window.

**Activate for this session:**
```bash
source activate_rtk.sh   # scope=project (recommended)
```
*Or, if globally initialised:* ensure `cornerstone rtk init --scope global` was run.

| Command | Purpose |
|---------|---------|
| `cornerstone rtk status` | Check installation, version, and alias state |
| `cornerstone rtk install --method binary --version <pinned>` | Install / reinstall binary |
| `cornerstone rtk init --scope project` | (Re-)generate `activate_rtk.sh` |
| `cornerstone rtk uninstall` | Remove aliases and activation script |

See `cornerstone rtk status --json` for machine-readable health output.
{% endif %}
