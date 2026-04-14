## Mandatory Initialization — Every Session, No Exceptions

**Step 1 — Read AGENTS.md**
Read `AGENTS.md` immediately. It is the Supreme Mandate for this project.

**Step 2 — Verify environment**
Check if `.venv` exists. If not, run:
```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/cornerstone --mode runtime init
.venv/bin/cornerstone --mode runtime sync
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
- **Lint**: `ruff check {{cookiecutter.package_name}}/ tests/`
- **Type check**: `mypy {{cookiecutter.package_name}}/`
- **Run tests**: `pytest tests/ -v`

# Code Style & Guidelines
- **ADR-First Mandate**: You must write an Architecture Decision Record (ADR) in `{{cookiecutter.adr_path}}/` before changing any library source code.
- **Verification Criteria**: Always include tests (e.g., Gherkin specs or pytest) to verify code changes.
- **Context Management**: Use specialized subagents from `.agents/skills/` to keep this main context window lean and focused.
- **Plan Before Coding**: Use Plan Mode to research and design complex implementations before writing code.

# Core Directives
Read @AGENTS.md for complete routing directives, deduplication mandates, and learning protocols.
