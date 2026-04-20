# Agent Directives

## Mandatory Initialization — Every Session, No Exceptions

**Step 1 — Read AGENTS.md**
Read `AGENTS.md` immediately. It is the Supreme Mandate for this repository.

**Step 2 — Verify environment (§1)**
Check if `.venv` exists. If not, run:
```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m cornerstone.cli --mode runtime init
.venv/bin/python -m cornerstone.cli --mode runtime sync
```

**Step 3 — Load context file (§4)**
Run `git status --porcelain | awk '{print $2}' | head -20` to see modified files, then load:
- Files under `cornerstone/` → read `.agents/AGENTS.cli.md`
- Files under `services/` → read `.agents/AGENTS.server.md`
- Anything else → read `.agents/AGENTS.archaeology.md`

**Step 4 — GitOps & Commit Policies**
- **Gitflow:** Follow Gitflow (main/staging).
- **Semantic Versioning:** Adhere to Semantic Versioning.
- **Commits:** Use Atomic and Conventional Commits.

Do not proceed until all four steps are complete.
