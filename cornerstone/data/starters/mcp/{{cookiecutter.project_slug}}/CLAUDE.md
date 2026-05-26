## Mandatory Initialization — Every Session, No Exceptions

**Step 1 — Read AGENTS.md**
Read `AGENTS.md` immediately. It is the Supreme Mandate for this project.

**Step 2 — Verify environment**
Check if `.venv` exists. If not, run:
```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

**Step 3 — Load context file**
Run `git status --porcelain | awk '{print $2}' | head -20`, then apply the routing table in AGENTS.md to load the correct context file.

**Step 4 — GitOps & Commit Policies**
- **Gitflow:** Follow Gitflow (main/staging).
- **Semantic Versioning:** Adhere to Semantic Versioning.
- **Commits:** Use Atomic and Conventional Commits.

Do not proceed until all four steps are complete.

# Project Context
{{cookiecutter.description}}

# Build & Test Commands
- **Install dependencies**: `pip install -e ".[dev]"`
- **Lint**: `ruff check src/ tests/`
- **Type check**: `mypy src/`
- **Run tests**: `pytest tests/ -v`
- **Run server**: `python -m {{cookiecutter.package_name}}.server`

# First Sprint Goal
Make `pytest tests/ -v` go from red to green by implementing the stubs in `src/`.
Each stub corresponds to a verified `.feature` file — the test failure IS the spec.

# Code Style & Guidelines
- **ADR-First Mandate**: Write an ADR in `docs/adr/` before changing any source code in `src/`.
- **BDD contract**: Do not change `.feature` files without team review — they are the verified behavior contract.
- **Traceability**: Every tool/function must trace back to a feature file or an explicit ADR.

# Core Directives
Read @AGENTS.md for routing directives and skill activations.

# Gateway Registration (ADR-0063)
`mcp-catalog.yaml` at the project root is the gateway manifest. Keep `tools_allowlist` in sync with every `@mcp.tool()` defined in `src/`. Drift is not auto-detected — update the list whenever a tool is added, renamed, or removed. CI runs `cornerstone mcp register` on every merge to `main` to open or update the PR in `deagentic/crisol-gateway/catalog/`.
