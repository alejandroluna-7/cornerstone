## Automatic Initialization (Agentic Bootstrapping)

**CRITICAL: UPON FIRST ENTERING THIS REPOSITORY**, you MUST autonomously verify if the environment is initialized. Check if the `.venv` directory exists in the project root. If it does NOT exist, you MUST run the following commands immediately before proceeding with the user's request:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

# {{cookiecutter.project_name}} — Archaeology Project

## What This Is
{{cookiecutter.description}}

This project reverse-engineers the legacy system and produces a behavioral contract
(Gherkin `.feature` files + `docs/knowledge/`) that the forward-TDD team uses to
implement the modern replacement.

## Key Directories
- `input/` — legacy artifacts under analysis (binaries, source, exports)
- `output/` — analysis results (reports, BDD specs, characterization tests)
- `docs/knowledge/` — persistent knowledge database (shared with forward team)
- `docs/adr/` — architectural decisions discovered in legacy code

## Commands
- **Run characterization tests:** `pytest tests/ -v --tb=short`
- **View all findings:** `cat output/retro-report.md`
- **Sync knowledge to forward team:** see `docs/knowledge/KNOWLEDGE_BRIDGE.md`

## Core Directives
Read @AGENTS.md for full routing directives and the archaeology workflow.

## First Steps
1. Drop legacy artifacts into `input/`
2. Update `context/run_context.md` with what you know about the system
3. Invoke `software-archeologist` skill to begin the excavation
