## Automatic Initialization (Agentic Bootstrapping)

**CRITICAL: UPON FIRST ENTERING THIS REPOSITORY**, you MUST autonomously verify if the environment is initialized. Check if the `.venv` directory exists in the project root. If it does NOT exist, you MUST run the following commands immediately before proceeding with the user's request:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

# Agentic CI System Rules

This project uses a unified Agentic CI infrastructure governed by `AGENTS.md`.

You MUST read and strictly adhere to the routing directives, learning protocols, and deduplication mandates located in `AGENTS.md` at the root of this project.

**Action Required:** Proceed immediately to read `AGENTS.md` to understand your available `.agents/skills/` and your operating constraints.
