## Mandatory Initialization — Every Session, No Exceptions

**Step 1 — Read AGENTS.md**
Read `AGENTS.md` immediately. It contains the skill authoring rules and path conventions.

**Step 2 — Verify environment**
Check if `.venv` exists. If not, run:
```bash
python3 -m venv .venv
.venv/bin/pip install pytest pytest-cov ruff bandit
cornerstone --mode runtime init
cornerstone --mode runtime sync
```

**Step 3 — Load context**
This is a skill repository. The "source code" is `SKILL.md` + `evals/evals.json` files.
Run `python tools/validate_skill.py $(find common capabilities -name SKILL.md 2>/dev/null)` before making changes.

**Step 4 — GitOps & Commit Policies**
- **Gitflow:** Follow Gitflow (main/staging).
- **Commits:** Use Atomic and Conventional Commits.
- **ADR-First:** New skill domains require an ADR in `{{cookiecutter.adr_path}}/`.

Do not proceed until all four steps are complete.

# Project Context
{{cookiecutter.description}}

# Skill Authoring Commands
```bash
python tools/validate_skill.py $(find common capabilities -name SKILL.md)
python tools/validate_evals.py
python tools/validate_paths.py
pytest tests/ -v
ruff check tools/ tests/
```
