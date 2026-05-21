# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Build, test, and publish custom RTK (Rust Token Killer) filters to reduce token consumption in agentic workflows.

## 2. Universal Rules
- **RTK-First:** Every filter must have a corresponding test case in `tests/` showing the token reduction (%).
- **ADR-First:** Write an ADR for any new complex filter logic or regex pattern.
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
- **Traceability:** Document exactly which CLI tool and output format the filter is targeting.

## 3. Context Routing
| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `filters/`                 | READ `.agents/AGENTS.cli.md`               |
| `docs/` or `tests/`        | Use standard `common/` skills              |
| Designing a new filter     | `.agents/skills/software/quality/tech-lead/SKILL.md` |

## 3a. Universal Agent Runtime Rules
- **Memory-first:** Before acting, check session memory.
- **RTK mandatory:** All testing MUST be done with RTK active.

## 3b. RTK Filter Development Protocol
1. **Identify Noise:** Identify a CLI command whose output is verbose (e.g., `npm install`).
2. **Draft Filter:** Create a YAML filter definition in `filters/`.
3. **Validate:** Run the command through RTK with the new filter and measure token reduction.
4. **ADR:** Document the filter's purpose and logic.

```
Story
 ├── 1. tech-lead      → define ACs and DoD (BLOCK if ACs are vague)
 ├── 2. bdd-writer     → write Gherkin scenarios (BEFORE any code)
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
