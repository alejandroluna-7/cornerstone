# ADR-0054: Agents Starter — Cornerstone Archetype for Skill Repositories

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Architect (Claude)
**Date:** 2026-04-16
**Technical Story:** `cornerstone-agents` — the canonical skill library that is the heart of Cornerstone — is a bare git repo with no `.cornerstone` file, no CI/CD, no ADR gate, no eval coverage gate, and no GitOps policy. The tool that enforces quality everywhere else has zero quality enforcement on itself. This is resolved by adding an `agents` starter archetype that scaffolds governed skill repositories.

---

## Context and Problem Statement

Cornerstone generates two fundamentally different things:

1. **Software projects** — Python packages with `src/`, `tests/`, `pyproject.toml`, entry points. Covered by `base`, `cli`, `api`, `mcp`, `pipeline`, `archaeology` starters.
2. **Skill repositories** — Collections of `SKILL.md` files, `evals/`, and `capability.json` manifests that are synced into projects by `cornerstone sync`. Currently no starter exists for this archetype.

`cornerstone-agents` is the only skill repository in the DeAcero ecosystem, and it holds the skills that enforce quality everywhere else. Its current state:
- No `.cornerstone` (not a Cornerstone project)
- No CI/CD (any SKILL.md can merge with no validation)
- No eval coverage requirement (skills ship with zero eval cases)
- No ADR gate (skill design decisions are not governed)
- No GitOps policy (direct push to main is possible)
- No path structure enforcement (the duplicate path problem in issue #1 was caught only at sync time, not at authoring time)

**What is the Cornerstone starter archetype for skill repositories, and how does it enforce the same quality bar that Cornerstone imposes on all other project types?**

---

## Decision Drivers

- A skill repo that ships bad skills degrades every project that runs `cornerstone sync`. The blast radius is org-wide.
- Skill design decisions (which skills are universal vs. capability-specific, path conventions, eval schema) are architectural decisions — they require ADR governance.
- The eval gate in downstream projects can reject a semantically weak skill, but it cannot reject a structurally broken SKILL.md (missing required sections, no eval cases). That validation must happen at authoring time, in the skill repo's own CI.
- SonarQube covers the Python validator tools (the "source code" of a skill repo). Coverage of those tools matters because they are the quality gate themselves — a bug in `validate_skill.py` is worse than a bug in any application code.
- Future teams may want to publish their own skill libraries. The `agents` starter must be general enough to scaffold any skill repo, not just `cornerstone-agents`.

---

## Considered Options

**Option 1 — Patch `cornerstone-agents` manually (no new starter)**
Add `.github/workflows/ci.yml`, `tools/validate_skill.py`, etc. directly. Cheap upfront but creates a one-off; future skill repos get nothing.

**Option 2 — Add `agents` starter to Cornerstone**
A full cookiecutter archetype that scaffolds the canonical structure for skill repos. Every new skill library gets CI, eval coverage gate, path validator, ADR gate, GitOps policy, and SonarQube out of the box. `cornerstone-agents` then migrates to use it.

**Option 3 — Extend the `base` starter to support skill repos via a feature flag**
Adds complexity to `base` without clear benefit. The skill repo structure is sufficiently different from a Python package that sharing a starter creates more confusion than value.

---

## Decision Outcome

**Chosen: Option 2 — Add `agents` starter to Cornerstone.**

The `agents` starter is a new first-class archetype. It does NOT scaffold a Python package. It scaffolds a skill repository with:

### Scaffold Structure

```
{{cookiecutter.project_slug}}/
├── .cornerstone                        # agents starter, common+cli capabilities
├── .github/
│   └── workflows/
│       └── ci.yml                      # skill validation + SonarQube
├── capabilities/
│   └── example/
│       ├── capability.json
│       └── example-skill/
│           ├── SKILL.md
│           └── evals/
│               └── evals.json
├── common/
│   └── .gitkeep
├── integrations/
│   └── .gitkeep
├── tools/
│   ├── validate_skill.py               # required SKILL.md sections
│   ├── validate_evals.py               # eval coverage >= 1 case per skill
│   └── validate_paths.py               # ADR-0052 path convention checker
├── docs/
│   └── adr/
│       └── index.md
├── sonar-project.properties            # tools/ as source root
├── AGENTS.md
├── CLAUDE.md
└── README.md
```

### CI Pipeline (`.github/workflows/ci.yml`)

1. **validate-skills** — `python tools/validate_skill.py $(find . -name SKILL.md)`
   - Checks required sections: `## Role`, `## Core Responsibilities`, `## Activation Criteria`
2. **validate-evals** — `python tools/validate_evals.py`
   - For every SKILL.md, verifies sibling `evals/evals.json` exists with ≥ 1 case
3. **validate-paths** — `python tools/validate_paths.py`
   - Skills under `common/` must follow `common/<domain>/<skill-name>/SKILL.md`
   - Skills under `capabilities/<cap>/` must not use flat paths (must have a sub-domain)
4. **sonarqube** — scans `tools/` with bandit, ruff, coverage (from pytest on the tools themselves)
5. **policy-gates** — ADR gate (SKILL.md design changes require an ADR), GitOps gate

### SonarQube Configuration

- `sonar.sources=tools` — the Python validator tools are the "source code"
- `sonar.tests=tests` — test suite for the validators themselves
- Full multi-tool report feed per ADR-0051: bandit, ruff, coverage
- (flake8, mypy, pylint omitted — the validator tools are intentionally simple; adding 3 more linters for ~300-line scripts is noise)

### Key Differences from Software Starters

| Dimension | Software starters (`base`, `cli`, …) | `agents` starter |
|---|---|---|
| Source root | `src/<package>/` | `common/`, `capabilities/` |
| SonarQube source | application source | `tools/` (validator scripts) |
| CI primary check | tests + lint + type check | skill schema + eval coverage + path structure |
| `pyproject.toml` | yes (Python package) | no |
| Entry points | yes | no |
| SKILL.md files | in `.agents/skills/` (runtime) | **are the product** |

### Positive Consequences

- `cornerstone-agents` can migrate to the `agents` starter, becoming a governed Cornerstone project
- Future DeAcero teams that publish custom skill libraries get the same quality bar out of the box
- Path structure violations are caught at PR time, not at sync time in downstream projects
- SonarQube covers the validator tools — the quality gate for the quality gate

### Negative Consequences / Risks

- A new starter adds maintenance surface (parity tests, roundtrip tests)
- SonarQube coverage of 3 small Python scripts is low signal; teams may disable the gate — mitigated by making the skill validators the primary CI gate and SonarQube secondary
- `cornerstone-agents` migration requires a PR that adds the `.cornerstone` file and restructures anything that deviates from the scaffold — accepted cost

---

## Compliance

- ADR-0049 (templates as governance delivery vehicle): compliant — the `agents` starter delivers the same governance infrastructure as all other starters
- ADR-0051 (SonarQube multi-tool standard): partial compliance — `tools/` as source root with bandit + ruff + coverage (mypy/pylint/flake8 skipped as justified above)
- ADR-0052 (agentic toolkit parity): compliant — the agents starter ships `AGENTS.md`, `.claude/settings.json` with ADR and GitOps gates, and `.cornerstone` for sync
