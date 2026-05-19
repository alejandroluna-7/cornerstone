# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Maintain and evolve this skill library. Every skill ships with eval coverage. Every structural decision has an ADR.

## 2. Skill Repository Rules
- **ADR-First:** Write an ADR before adding a new skill domain, changing path conventions, or restructuring capabilities.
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
- **Eval-First:** Write `evals/evals.json` before or alongside any new `SKILL.md`. CI blocks skills with no evals.
- **Path Convention (ADR-0052):** `common/<domain>/<skill>/SKILL.md` for universal skills. `capabilities/<cap>/<domain>/<skill>/SKILL.md` for capability-specific skills.
- **Universal vs. Capability-Specific:** A skill used by >1 capability belongs in `common/`. Doubt? Put it in `common/`.

## 3. Context Routing
| Working in...                  | Load before acting                                      |
|--------------------------------|---------------------------------------------------------|
| `common/` or `capabilities/`   | This file is sufficient — skills are self-documenting   |
| `tools/`                       | `.agents/skills/software/quality/code-reviewer/SKILL.md`|
| New skill domain               | `.agents/skills/software/architecture/architect/SKILL.md`|
| Writing ADRs (`docs/adr/`)     | `.agents/skills/software/architecture/adr-writer/SKILL.md`|

## 4. Skill Authoring Checklist
Before opening a PR with a new or modified skill:
- [ ] `SKILL.md` has all required sections: `## Role`, `## Core Responsibilities`, `## Activation Criteria`
- [ ] `evals/evals.json` exists with ≥ 2 eval cases (happy path + out-of-scope)
- [ ] Path follows convention: `<root>/<domain>/<skill-name>/SKILL.md`
- [ ] `python tools/validate_skill.py path/to/SKILL.md` passes
- [ ] `python tools/validate_evals.py` passes
- [ ] `python tools/validate_paths.py` passes

## 5. Dev Commands
```bash
# Validate all skills
python tools/validate_skill.py $(find common capabilities -name SKILL.md)
python tools/validate_evals.py
python tools/validate_paths.py

# Test the validator tools themselves
pytest tests/ -v

# Lint
ruff check tools/ tests/
```

## 6. Universal Agent Runtime Rules
- **Memory-first:** Before acting, check for prior session state.
- **3-tier model routing:** Trivial (search, format) → no LLM; Simple → Haiku; Complex (architecture, new domain) → Sonnet/Opus.
- **Concurrency mandate:** Run independent sub-tasks in parallel.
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
