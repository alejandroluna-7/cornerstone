# AGENTS.md — {{cookiecutter.project_name}}
**READ THIS FIRST. Every agent, every session, no exceptions.**

## 1. Project Mandate
* **Repository:** `github.com/{{cookiecutter.github_username}}/{{cookiecutter.project_slug}}`
* **Description:** {{cookiecutter.description}}
* **Core Objective:** Implement the stubs in `src/` until all BDD tests pass. Every behavior must trace to a `.feature` file or an ADR.

## 2. Universal Rules
- **ADR-First:** Write an ADR before changing any file in `src/{{cookiecutter.package_name}}/`. CI enforces this via `cornerstone adr-gate`.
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
- **BDD-First:** All features must be driven by `.feature` files.
- **Hexagonal Architecture:** Strictly separate domain logic from frameworks and I/O.
- **Security-First (MCP):** Every `@mcp.tool()` must be reviewed by `mcp-security-auditor` before merge. `tools/red_team_mcp.py` is a required CI gate.

## 3. Context Routing
| Working in...                          | Load before acting                                                    |
|----------------------------------------|-----------------------------------------------------------------------|
| `src/` or `adapters/`                  | READ `.agents/AGENTS.server.md`                                       |
| `tests/` or `docs/`                    | Use standard `common/` skills                                         |
| Starting a new feature                 | `.agents/skills/software/quality/tech-lead/SKILL.md`                  |
| Writing tests                          | `.agents/skills/software/quality/tdd-developer/SKILL.md`              |
| Writing BDD scenarios                  | `.agents/skills/software/quality/bdd-writer-greenfield/SKILL.md`                 |
| Reviewing code                         | `.agents/skills/software/quality/code-reviewer/SKILL.md`              |
| Validating before merge                | `.agents/skills/software/quality/qa-validator/SKILL.md`               |
| Writing any `@mcp.tool()` definition   | `.agents/skills/security/mcp-security-auditor/SKILL.md` — **MANDATORY** |
| Reviewing inbound adapter / MCP layer  | `.agents/skills/security/mcp-security-auditor/SKILL.md` — **MANDATORY** |
| Running pre-merge security gate        | `tools/red_team_mcp.py` must pass before merging any `src/` change    |

## 3a. Universal Agent Runtime Rules
- **Memory-first:** Before acting, check session memory.
- **3-tier model routing:** Trivial tasks → no LLM; Simple tasks → Haiku; Complex → Sonnet/Opus.
- **Concurrency mandate:** Run independent sub-tasks in parallel.

## 3b. Token Optimization (RTK)
- **Global Proxy:** Use `rtk` to filter and compress CLI outputs (60-90% reduction).
- **Mandatory Usage:** All agents MUST run commands through RTK if installed.
- **Diagnostics:** Run `cornerstone status` to verify RTK health.

## 3a. TDD+BDD Development Workflow (mandatory for all new features)

```
Story
 ├── 1. tech-lead            → define ACs and DoD (BLOCK if ACs are vague)
 ├── 2. mcp-security-auditor → threat model the tool BEFORE any code (BLOCK on CRITICAL)
 ├── 3. bdd-writer-greenfield → write Gherkin scenarios (BEFORE any code)
 ├── 4. tdd-developer        → write failing unit tests (RED phase)
 ├── 5. tdd-developer        → implement until green (GREEN + REFACTOR)
 ├── 6. code-reviewer        → review diff + TDD discipline check
 ├── 7. mcp-security-auditor → post-implementation audit (BLOCK on HIGH+)
 ├── 8. qa-validator         → scenario coverage audit + exploratory testing
 └── 9. crisol-register      → post-merge to main — `cornerstone mcp register` opens PR to deagentic/crisol-gateway/catalog/ (ADR-0063)
```

**Invariant:** No implementation without prior failing tests. The `.feature` files
in `tests/features/` are the source of truth — do not modify them without tech-lead approval.

## 4. Environment
{% if cookiecutter.graph_service_url %}
- **graph-service MCP**: `{{cookiecutter.graph_service_url}}` — query dependency graphs
{% endif %}
- **ADR gate timeout**: 60s (configurable in `.claude/settings.json`)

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

See `cornerstone rtk status --json` for machine-readable health output.
{% endif %}
