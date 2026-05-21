# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Understand, document, build, and evolve this codebase with full traceability.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any library source code. CI enforces this via `tools/check_adr_gate.py`.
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
- **Traceability Mandate:** Every legacy function or transformation must be "Excavated" — its meaning must be documented.
- **Bottom-Up Protocol:** Analysis MUST start from the "Leaf" procedures.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `{{cookiecutter.library_path}}/` | Use standard `common/` skills        |
| `docs/` or `tests/`        | Use standard `common/` skills              |
| Starting a new feature     | `.agents/skills/software/quality/tech-lead/SKILL.md` |
| Writing tests              | `.agents/skills/software/quality/tdd-developer/SKILL.md` |
| Writing BDD scenarios      | `.agents/skills/software/quality/bdd-writer-greenfield/SKILL.md` |
| Reviewing code             | `.agents/skills/software/quality/code-reviewer/SKILL.md` |
| Validating before merge    | `.agents/skills/software/quality/qa-validator/SKILL.md` |

## 3a. Universal Agent Runtime Rules
- **Memory-first:** Before acting, check `output/` and `context/` for prior session state.
- **3-tier model routing:** Trivial tasks (formatting, search) → no LLM; Simple tasks → Haiku; Complex (architecture, review) → Sonnet/Opus.
- **Concurrency mandate:** Run independent sub-tasks in parallel whenever possible.
- **Anti-drift:** After every 10 sub-tasks, verify you are still aligned with the original story goal.

## 3c. Token Optimization (RTK)
- **Global Proxy:** Use `rtk` to filter and compress CLI outputs (60-90% reduction).
- **Mandatory Usage:** All agents MUST run commands through RTK if installed.
- **Diagnostics:** Run `cornerstone status` to verify RTK health.

## 3b. TDD+BDD Development Workflow (mandatory for all new features)

```
Story
 ├── 1. tech-lead      → define ACs and DoD (BLOCK if ACs are vague)
 ├── 2. bdd-writer-greenfield → write Gherkin scenarios (BEFORE any code)
 ├── 3. tdd-developer  → write failing unit tests (RED phase)
 ├── 4. tdd-developer  → implement until green (GREEN + REFACTOR)
 ├── 5. code-reviewer  → review diff + TDD discipline check
 └── 6. qa-validator   → scenario coverage audit + exploratory testing
```

**Invariant:** No implementation without prior failing tests. A PR with implementation
but no test evidence predating it is automatically rejected.

## 4. The Cornerstone Swarm (Ruflo-Inspired)
- **The Orchestrator:** The primary "Queen" agent skill for task decomposition and coordination.
- **Agent Booster:** Local WASM/AST-based optimization for simple code tasks (formatting, linting).
- **Context Autopilot:** Local session memory store and retrieval to overcome context limits.
- **Self-Learning Intelligence:** Automated routing based on success-rate telemetry and local logs.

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

Custom RTK filters for this project live in `tools/rtk/filters/`.
See `cornerstone rtk status --json` for machine-readable health output.
{% endif %}
