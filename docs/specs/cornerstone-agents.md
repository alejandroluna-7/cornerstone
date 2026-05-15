# Spec: deagentic/cornerstone-agents

| Field | Value |
|---|---|
| **Repository** | `deagentic/cornerstone-agents` |
| **Starter** | `agents` |
| **Wave** | 1 |
| **Status** | Active — normalisation required |
| **Related ADRs** | ADR-0021, ADR-0029, ADR-0030, ADR-0050, ADR-0052, ADR-0054, ADR-0083, ADR-0085, ADR-0086 |

---

## 1. Purpose

`cornerstone-agents` is the shared skill library for the Cornerstone ecosystem. Every generated project can receive skills from this repository via `cornerstone sync`, which uses Git sparse-checkout to pull only the skills relevant to the project's declared capabilities.

The repository is the canonical source for:

- **Common skills** (`common/`) — skills applicable to any project regardless of technology stack.
- **Capability-specific skills** (`capabilities/<cap>/`) — skills tied to a specific technical capability (e.g., `database`, `mcp`, `api`, `pipeline`).
- **Integration skills** (`integrations/<a+b>/`) — skills that require two capabilities working together (e.g., `api+database`, `mcp+github`).

This repository is NOT a service. It has no runtime component. Its primary interface is `SKILL.md` files consumed by AI agents and the `cornerstone sync` command. Quality gates focus on the skill validation logic (the eval gate) rather than application code.

---

## 2. Architecture

### 2.1 Directory structure

```
cornerstone-agents/
  common/
    <skill-name>/
      SKILL.md          # skill definition and prompt logic
      soul.md           # identity and values for the agent persona
      evals.json        # evaluation cases for the eval gate
      examples/         # example inputs and expected outputs
      tests/            # pytest tests for skill validation logic
  capabilities/
    <cap>/
      <skill-name>/
        SKILL.md
        soul.md
        evals.json
        tests/
  integrations/
    <cap-a>+<cap-b>/
      <skill-name>/
        SKILL.md
        soul.md
        evals.json
        tests/
  tools/
    eval_gate.py        # CLI tool: runs evals.json and issues ACCEPT/REJECT/SPECIATE verdicts
    skill_validator.py  # validates SKILL.md schema completeness
    sync_manifest.py    # generates the sparse-checkout manifest consumed by cornerstone sync
  schema/
    skill-schema.json   # JSON Schema for SKILL.md front matter
    eval-schema.json    # JSON Schema for evals.json
  docs/
    adr/                # ADR ledger for this repository
```

### 2.2 Sparse-checkout fetch protocol used by `cornerstone sync`

`cornerstone sync` does not clone the entire repository. It uses Git sparse-checkout to pull only the directories relevant to the project's capabilities. The flow:

1. `cornerstone sync` reads `.cornerstone/sync.toml` in the project root to determine the declared capabilities.
2. It calls `sync_manifest.py` in `cornerstone-agents` to generate a list of sparse paths based on the declared capabilities.
3. Git sparse-checkout is configured to include `common/`, `capabilities/<each-declared-cap>/`, and `integrations/<relevant-pairs>/`.
4. A `git fetch --depth 1` is performed against the `cornerstone-agents` repository at the pinned commit SHA from `sync.toml`.
5. Skills are written to `.agents/skills/` in the project root.

**Pinning:** `sync.toml` pins the exact commit SHA of `cornerstone-agents` used. `cornerstone sync --upgrade` fetches the latest `main` commit, runs the eval gate, and updates the pin only if all evals pass.

```toml
# .cornerstone/sync.toml (in a generated project)
[agents]
repo = "https://github.com/<org>/cornerstone-agents"
commit = "<pinned-sha>"
capabilities = ["database", "mcp"]
```

### 2.3 Eval gate — ACCEPT / REJECT / SPECIATE

The eval gate (`tools/eval_gate.py`) is run as part of CI on every change to a skill. It evaluates each case in `evals.json` and issues one of three verdicts per skill:

| Verdict | Meaning | CI action |
|---|---|---|
| ACCEPT | All eval cases pass; skill is ready for sync | CI green; skill available for `cornerstone sync` |
| REJECT | One or more eval cases fail; skill has regressed | CI fails; PR cannot be merged |
| SPECIATE | Skill behaviour has diverged from its base; a new variant is warranted | CI creates a new branch `feature/speciate-<skill>-<hash>` (see FM-15) |

**SPECIATE semantics:** A skill SPECIATES when its eval cases pass but the outputs have diverged significantly from the baseline (measured by a configurable similarity threshold in `evals.json`). This is not a failure — it indicates the skill has evolved into a distinct variant. The eval gate opens a PR to create `capabilities/<cap>/<skill-name>-<variant>/`.

### 2.4 SKILL.md schema

Every `SKILL.md` must include a YAML front matter block conforming to `schema/skill-schema.json`:

```yaml
---
name: "<skill-name>"          # kebab-case, unique within its directory
version: "1.0.0"              # semantic version
capability: "<cap>"           # parent capability or "common"
status: active                # active | deprecated | experimental
trigger: |
  Use this skill when: <trigger condition description>
domain: |
  <domain description — what problems this skill solves>
anti_patterns:
  - "<pattern to avoid>"
model_routing:
  preferred: gemini           # gemini | claude | openai
  tier: 2                     # 1 (cheap/fast) | 2 (balanced) | 3 (expensive/slow)
dependencies: []              # list of other skill names this skill requires
eval_baseline: "<sha>"        # git SHA of last ACCEPT verdict
---
```

The body of `SKILL.md` is the prompt logic — the instructions given to the AI agent when the skill is activated. It must include:

- A clear role statement ("You are...").
- Step-by-step protocol sections.
- Anti-patterns and failure modes.
- Links to relevant ADRs.

### 2.5 soul.md schema

`soul.md` defines the persistent identity of the agent persona associated with the skill. It is optional for capability skills but mandatory for integration skills.

```markdown
# Soul: <Skill Name>

## Identity
<Who this agent is — name, role, perspective>

## Values
<3-5 core values that drive this agent's decisions>

## Communication style
<How this agent communicates — tone, verbosity, formality>

## Known failure modes
<What causes this agent to drift or produce poor outputs>
```

### 2.6 evals.json schema

```json
{
  "skill": "<skill-name>",
  "version": "1.0.0",
  "baseline_sha": "<sha>",
  "similarity_threshold": 0.85,
  "cases": [
    {
      "id": "case-001",
      "description": "Basic trigger case",
      "input": {
        "context": "<scenario description>",
        "user_request": "<what the user asked>"
      },
      "expected_outputs": {
        "contains": ["<phrase that must appear in output>"],
        "excludes": ["<phrase that must not appear>"],
        "structure": "<json-schema-string or null>"
      },
      "verdict_on_failure": "REJECT"
    },
    {
      "id": "case-002",
      "description": "Boundary case — triggers SPECIATE if output diverges",
      "input": {"context": "...", "user_request": "..."},
      "expected_outputs": {
        "contains": [],
        "excludes": [],
        "structure": null
      },
      "verdict_on_failure": "SPECIATE"
    }
  ]
}
```

---

## 3. How to Add a New Capability

A capability is a domain of expertise (e.g., `database`, `frontend`, `pipeline`). Each capability gets a directory under `capabilities/` and one or more skills under it.

**Step-by-step:**

1. **Write an ADR** on the `adrs` ledger branch describing the new capability, its trigger conditions, and why it warrants a dedicated directory rather than living in `common/`.
2. **Create the directory:** `capabilities/<cap>/`
3. **Create the first skill:** Follow the SKILL.md schema. Start with `version: "1.0.0"` and `status: experimental`.
4. **Write `evals.json`:** Add at least three eval cases covering the primary trigger, a boundary case, and a failure case.
5. **Write `tests/`:** Unit tests for the skill validation logic (schema check, eval runner). Coverage must reach >= 90%.
6. **Run the eval gate locally:** `python tools/eval_gate.py --skill capabilities/<cap>/<skill>/`
7. **Open a PR to `staging`:** Title format: `feat(cap/<cap>): add <skill-name> skill`.
8. **After merge:** Update `sync_manifest.py` to include the new capability in the sparse-checkout path list.

### 3.1 Updating an existing skill

1. Modify `SKILL.md` body (prompt logic).
2. Run `eval_gate.py` locally. If the verdict is SPECIATE, consider whether to proceed with a variant or revise the prompt.
3. Update `version` in the front matter (patch bump for prompt refinements, minor bump for behaviour changes).
4. Open a PR. CI runs the eval gate. REJECT blocks the PR.

---

## 4. How to Add a New Integration

An integration is a skill that combines two capabilities (e.g., an `api+database` skill for API services backed by a database). Integrations live under `integrations/<cap-a>+<cap-b>/` (alphabetical order of cap names).

**Step-by-step:**

1. **Write an ADR** on the `adrs` ledger branch. Integrations are complex; the ADR must justify why a combined skill is better than composing individual capability skills.
2. **Create the directory:** `integrations/<cap-a>+<cap-b>/<skill-name>/` (alphabetical: `api+database`, not `database+api`).
3. **Declare dependencies** in `SKILL.md` front matter: list the capability skills this integration depends on.
4. **Verify both capabilities exist** in `capabilities/`. An integration cannot be the first definition of a capability.
5. Follow steps 3–8 from section 3.

---

## 5. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → schema-validate → eval-gate → tests → SonarQube |
| Test coverage | >= 90% on skill validation logic (`eval_gate.py`, `skill_validator.py`, `sync_manifest.py`) |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 5.1 CI pipeline structure

```yaml
# .github/workflows/ci.yml

policy-gates:
  # cornerstone gate adr / gitflow / semver / conventional-commits

schema-validate:
  # python tools/skill_validator.py --all
  # validates all SKILL.md front matter against schema/skill-schema.json
  # validates all evals.json against schema/eval-schema.json

eval-gate:
  # python tools/eval_gate.py --all --ci
  # exits non-zero if any skill returns REJECT
  # emits SPECIATE signals as GitHub annotations (not failures)

tests:
  # pytest tests/ --cov=tools --cov-report=xml --cov-fail-under=90

sonarqube:
  # sonar-scanner
```

---

## 6. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-15 | SPECIATE verdict can generate a PR per CI run if the similarity threshold oscillates, creating PR spam | Open | Rate-limit SPECIATE PRs: at most one open SPECIATE PR per skill name at any time. Deduplication: check for existing open PR with title matching `feat(speciate): <skill-name>` before opening a new one. If one exists, push to the existing branch instead of creating a new PR. | Agents team |

### 6.1 FM-15 mitigation detail

The SPECIATE rate-limiter must be implemented in `eval_gate.py` using the GitHub API:

```python
# Pseudocode — deduplicate SPECIATE PRs
def speciate(skill_name: str, diverged_output: str) -> None:
    existing_prs = github.search_pull_requests(
        repo="<org>/cornerstone-agents",
        state="open",
        title_prefix=f"feat(speciate): {skill_name}",
    )
    if existing_prs:
        # Push updated content to the existing PR branch
        github.push_to_branch(existing_prs[0].head_ref, diverged_output)
        github.add_comment(existing_prs[0].number, "Updated with new diverged output.")
    else:
        # Open a new SPECIATE PR
        branch = f"feature/speciate-{skill_name}-{short_hash()}"
        github.create_branch(branch)
        github.push_to_branch(branch, diverged_output)
        github.open_pull_request(
            title=f"feat(speciate): {skill_name}",
            body="Eval gate detected output divergence. Review and accept or reject this variant.",
        )
```

---

## 7. Implementation Checklist

### Repository bootstrap

- [ ] Run `cornerstone new agents --name cornerstone-agents` to scaffold the repository
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring skill library architecture
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Schema

- [ ] Define `schema/skill-schema.json` (JSON Schema for SKILL.md front matter)
- [ ] Define `schema/eval-schema.json` (JSON Schema for evals.json)
- [ ] CI validates all skills and evals against schemas

### Tools

- [ ] Implement `tools/skill_validator.py` — validates SKILL.md schema completeness
- [ ] Implement `tools/eval_gate.py` — ACCEPT/REJECT/SPECIATE logic with FM-15 deduplication
- [ ] Implement `tools/sync_manifest.py` — generates sparse-checkout path list from capabilities

### Initial skills

- [ ] Migrate existing skills from any informal locations into the structured directory
- [ ] Ensure each migrated skill has `evals.json` with at least 3 cases
- [ ] Run eval gate against all migrated skills; resolve all REJECT verdicts before tagging v1

### Quality gates

- [ ] Pre-commit hooks installed
- [ ] `tools/` coverage >= 90%
- [ ] SonarQube project created; quality gate >= 90% coverage
- [ ] CI eval gate step rejects PRs with REJECT verdict

### Sparse-checkout integration

- [ ] `sync_manifest.py` tested with representative capability combinations
- [ ] `cornerstone sync` integration tested end-to-end in a generated project

### FM resolution

- [ ] FM-15: SPECIATE deduplication implemented in `eval_gate.py` and covered by tests
