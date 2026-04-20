# ADR-0052: Agentic Toolkit Parity Across All Starter Templates

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Architect (Claude)
**Date:** 2026-04-14
**Technical Story:** Agentic toolkit audit — all five starters (base, cli, mcp, api, pipeline) are missing swarm coordination, context routing files, and consistent hook enforcement. CLI/MCP/API/Pipeline starters ship Claude/Gemini hooks without ADR gates. MCP and Pipeline starters are missing the Claude PreToolUse hook entirely. API starter has no pre-commit configuration. No starter ships the `.swarm/` protocol.

---

## Context and Problem Statement

Cornerstone is two things: a governance framework (CI/CD quality gates) and an agentic toolkit (the infrastructure that makes AI-assisted development productive, governed, and multi-agent capable). ADR-0049 established that templates are the delivery vehicle for governance. The same principle applies to the agentic toolkit: **a generated project that lacks the agent infrastructure is not a Cornerstone project — it is a project with a Cornerstone-flavored `pyproject.toml`.** Concretely: which agentic toolkit components must every generated project ship, and which starters are missing them?

---

## Decision Drivers

- DeAcero teams adopting Cornerstone do so specifically to leverage AI-assisted development at governed quality. If the agent infrastructure is missing, the primary value proposition is lost.
- The agent hook system (ADR gate, GitOps gate, SessionStart bootstrap) is the runtime enforcement layer for governance at the agent tool level. Missing hooks means agents can bypass governance silently.
- The swarm coordination protocol (`.swarm/`) enables multi-agent sessions (Claude + Gemini) without merge conflicts or context drift. Without it, multi-agent work is uncoordinated.
- Context routing files (`.agents/AGENTS.cli.md`, `.agents/AGENTS.server.md`, `.agents/AGENTS.archaeology.md`) are referenced by the SessionStart bootstrap hook — without them the bootstrap resolves to a no-op context load.
- `cornerstone sync` is the mechanism for updating agent skills from the canonical skill library. The toolkit is incomplete without it being wired into both CI and the SessionStart hook.

---

## Considered Options

- **Option 1 — Full toolkit parity: all starters ship the complete agentic infrastructure**
  Every generated project includes: `AGENTS.md`, complete `.agents/` with context routing files and baseline skills, `.claude/settings.json` with all three hooks (SessionStart, PreToolUse[ADR gate], PreToolUse[GitOps gate]), `.gemini/settings.json` with equivalent hooks, `.mcp.json` with `cornerstone-runtime`, `.swarm/` protocol, and `.pre-commit-config.yaml`.

- **Option 2 — Toolkit delivered via `cornerstone sync` post-generation**
  Templates ship only `AGENTS.md` and minimal hooks. Running `cornerstone sync` after generation populates `.agents/`, `.swarm/`, and context files. Hooks and settings are the team's responsibility to wire.

- **Option 3 — Tiered toolkit: base gets full toolkit, others get minimal**
  Only the `base` starter (the reference implementation) ships the full toolkit. Specialized starters (cli, mcp, api, pipeline) ship reduced toolkits appropriate to their scope.

---

## Decision Outcome

**Chosen option: Option 1 — Full toolkit parity across all starters.**

Because: the agentic toolkit is not optional scaffolding — it is the core of what Cornerstone delivers. Option 2 requires a post-generation manual step, which creates the same opt-in problem as Option 2 in ADR-0049 (it will not be done consistently). Option 3 is architecturally inconsistent: the governance mandate (AGENTS.md, hook enforcement) applies equally to all project types, and the swarm protocol is needed whenever two agents work together regardless of project type. A DeAcero team building an MCP server needs the ADR gate just as much as a team building a CLI.

The `cornerstone sync` step is wired into the SessionStart bootstrap hook and should also run in CI — but it **supplements** the toolkit, it does not replace the template-shipped baseline.

### Positive Consequences

- Every generated project can be immediately operated by AI agents with full hook enforcement from day zero.
- ADR-First mandate is enforced at the agent tool level across all project types, not just `base`.
- Multi-agent sessions (Claude + Gemini) are coordinated via `.swarm/` from the start.
- Context routing files enable the SessionStart bootstrap to load domain-appropriate context, reducing per-session hallucination risk.
- The GitOps gate (ADR-0047) propagates to all generated projects — agents in generated projects cannot bypass Gitflow either.

### Negative Consequences

- Template maintenance surface increases: changes to the agent hook system (new gates, prompt updates) must be reflected in all five starters.
- Templates become larger; `cookiecutter` generation produces more files.
- `.swarm/` in templates must be initialized with empty but valid structure (no inbox content, empty LEDGER).
- Skills synced via `cornerstone sync` are not in the template — they arrive post-generation; the `.agents/` shipped in the template is a baseline, not the full canonical skill library.

---

## Pros and Cons of the Options

### Option 1 — Full toolkit parity

- Good, because every generated project is immediately AI-ready with governance enforced
- Good, because no post-generation manual steps required
- Good, because multi-agent coordination and context routing work from day one
- Bad, because template maintenance surface is larger
- Bad, because template size increases

### Option 2 — Toolkit via `cornerstone sync` post-generation

- Good, because templates stay minimal
- Good, because `cornerstone sync` always delivers the latest skill versions
- Bad, because post-generation step is not guaranteed to run
- Bad, because between generation and sync, the project has no agent infrastructure
- Bad, because hooks and settings must be manually wired — they cannot be synced

### Option 3 — Tiered toolkit by starter type

- Good, because specialized starters stay lean
- Bad, because governance mandate applies equally to all project types
- Bad, because teams using non-base starters receive an inferior governance experience
- Bad, because inconsistency across starters creates confusion about what Cornerstone delivers

---

## Standard Agentic Toolkit Checklist

Every starter template **MUST** ship the following, verified at roundtrip test time:

### Mandatory (governance enforcement layer)
- [ ] `AGENTS.md` — supreme mandate, project-type-specific content
- [ ] `.claude/settings.json` — SessionStart bootstrap + PreToolUse[ADR gate] + PreToolUse[GitOps gate]
- [ ] `.gemini/settings.json` — SessionStart bootstrap + BeforeTool[ADR gate] + BeforeTool[GitOps gate]
- [ ] `.pre-commit-config.yaml` — ruff, ruff-format, cognitive complexity, ADR gate, commit gate

### Mandatory (agent context infrastructure)
- [ ] `.agents/AGENTS.cli.md` — CLI domain context file
- [ ] `.agents/AGENTS.server.md` — server/service domain context file
- [ ] `.agents/AGENTS.archaeology.md` — general/exploration context file
- [ ] `.agents/skills/` — baseline skills appropriate to the starter type (from `cornerstone sync`)
- [ ] `.mcp.json` — `cornerstone-runtime` MCP server at minimum

### Mandatory (multi-agent coordination)
- [ ] `.swarm/claude.inbox` — initialized empty
- [ ] `.swarm/gemini.inbox` — initialized empty
- [ ] `.swarm/LEDGER.md` — initialized with empty table
- [ ] `.swarm/notify.sh` — tmux notification script

### Starter-type-specific additions
- `mcp` starter: `.mcp.json` should also include `cornerstone-factory` reference
- `pipeline` starter: `.agents/skills/` should include pipeline-domain skills
- `api` starter: `.agents/skills/` should include security-auditor skill (ADR-0042)

---

## Implementation Note

The roundtrip tests in `tests/test_starters.py` (or equivalent) must be extended to assert the presence of all mandatory toolkit files after generation. A missing `.swarm/LEDGER.md` or absent ADR gate in `.claude/settings.json` must fail the roundtrip test — this is the CI enforcement mechanism for toolkit parity.

---

## Links

- Implements ADR-0049 (templates as governance delivery vehicle — both governance AND toolkit)
- Requires ADR-0047 (GitOps gate) to be propagated to starter settings templates
- Requires ADR-0048 (fix Gemini hook storm) to be reflected in starter `.gemini/settings.json`
- Relates to ADR-0005 (session start skill sync)
- Relates to ADR-0038 (Ruflo agentic infrastructure)
- Relates to ADR-0042 (MCP server security standards)
