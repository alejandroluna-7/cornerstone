# ADR-0029: Composable Capability Layers and the Shared Agents Repository

- **Status:** Accepted
- **Date:** 2026-03-28
- **Deciders:** DeAcero Agentic Team

---

## Context

Cornerstone currently ships agent skills as a monolithic flat copy inside each
generated project. This creates three compounding problems:

**1. Duplication and drift.**
The CLI repo (`.agents/skills/`) and the `base` starter share 32 of the same 33
skill files — maintained independently. The `mcp` and `api` starters reference
skills in their `AGENTS.md` that don't exist on disk in the generated project.
Any improvement to a skill must be manually propagated to every copy.

**2. Monolithic starters don't compose.**
A project that needs `archaeology + pipeline` or `server + frontend` cannot be
expressed without creating an explicit combinatorial starter. With 5 capability
domains and their pairwise integrations, this explodes to an unmanageable matrix.

**3. Learnings die at the project boundary.**
The learning-protocol already mandates pushing general knowledge to the
`deagentic` upstream organisation (§ 4, Upstream Knowledge Sharing). However,
there is no canonical repository to receive these pushes, no declared structure
for what "general" means, and no mechanism for other projects to pull selectively.

**4. Token waste from untargeted context.**
Loading all 33 skills into every session regardless of the active task burns
tokens. A Kedro pipeline session has no need for `bluetooth-specialist`. A
frontend session has no need for `cobol-analyst`. Without a selection mechanism,
every session pays the full cognitive tax.

---

## Decision

### 1. Create `deagentic/cornerstone-agents` — the shared brain

Extract all agent skills into a standalone repository:
`https://github.com/deagentic/cornerstone-agents`

This repo is the single source of truth for all Cornerstone skills, capability
layers, and integration glue. It is the target of all learning-protocol upstream
pushes and the source for all `cornerstone sync` pulls.

### 2. Three-layer capability taxonomy

Skills are organised into three layers, each a directory in the agents repo:

```
cornerstone-agents/
├── common/                      # Ships to EVERY project, always
│   ├── software/architecture/   # adr-writer, architect, decision-logger
│   ├── software/quality/        # bdd-writer, code-reviewer, technical-writer,
│   │                            # characterization-tester
│   ├── security/                # security-expert
│   ├── core/                    # learning-protocol, telemetry, tool-writer
│   └── infrastructure/          # gitops-expert
│
├── capabilities/                # One directory per domain — additive, no conflicts
│   ├── cli/                     # version-manager (Cornerstone CLI only)
│   ├── archaeology/             # software-archeologist, retro-engineer,
│   │                            # cobol-analyst, problem-intake,
│   │                            # unknown-domain-protocol, squit
│   ├── server/                  # database-expert, hexagonal-architect,
│   │                            # fastmcp-specialist (new)
│   ├── frontend/                # stitch/*, shadcn-ui, react-components,
│   │                            # design-md, enhance-prompt
│   ├── hardware/                # embedded-specialist, hardware-analyst,
│   │                            # smart-card-specialist, serial-specialist,
│   │                            # usb-hid-specialist, bluetooth-specialist,
│   │                            # nfc-rfid-specialist
│   └── pipeline/                # kedro-builder (new), deacero-domain (new),
│                                # squit-data (new), kedroviz-specialist (new)
│
└── integrations/                # Emergent glue for specific capability pairs
    ├── server+pipeline/         # kedro-mcp-adapter, kedro-mcp-architect
    ├── server+frontend/         # bff-architect, shared-auth-patterns
    ├── archaeology+pipeline/    # legacy-to-kedro migration patterns
    └── archaeology+server/      # legacy-api-wrapper patterns
```

**Rule: capabilities are additive and non-conflicting.** A skill file path is
unique across all capability directories. If two capabilities need the same
concept, it belongs in `common/`.

**Integrations activate automatically** when the `cornerstone sync` command
detects two or more matching capabilities declared in `.cornerstone`. They are
not user-selected — they are inferred from the capability set.

### 3. Capability declaration in `.cornerstone`

The project marker file gains a `capabilities` field:

```json
{
  "starter": "server",
  "capabilities": ["server", "pipeline"],
  "agents_repo": "https://github.com/deagentic/cornerstone-agents",
  "agents_ref": "v2.1.0",
  "cornerstone_version": "0.13.0",
  "generated_at": "2026-03-28T00:00:00Z"
}
```

`capabilities` is the project's declared subset. `agents_ref` pins the version
of the agents repo used — enabling reproducible environments and controlled
upgrades.

### 4. `cornerstone sync` — sparse checkout as the selection mechanism

`cornerstone sync` resolves the declared capabilities into git sparse-checkout
paths and pulls exactly those directories from the agents repo:

```
declared: ["server", "pipeline"]
inferred integrations: ["server+pipeline"]

sparse-checkout paths:
  common/
  capabilities/server/
  capabilities/pipeline/
  integrations/server+pipeline/
```

The files that are NOT checked out simply do not exist on disk. No suppression
logic, no token-budget enforcement, no runtime filtering needed — the file system
is the filter.

```bash
# Executed by `cornerstone sync` internally:
git -C .agents/agents-repo sparse-checkout set \
  common/ \
  capabilities/server/ \
  capabilities/pipeline/ \
  integrations/server+pipeline/
```

On `cornerstone new`, an initial sync is performed automatically after
generation. Subsequent syncs are user-triggered via `cornerstone sync` or via
a pre-session hook.

### 5. Hierarchical AGENTS.md — router, not knowledge dump

The generated project's root `AGENTS.md` is minimal (target: < 60 lines). It
contains only:
- Project identity and core objective
- Universal rules (ADR-first, BDD-first, hexagonal)
- A routing table mapping working context → capability sub-context

Each capability contributes a `AGENTS.<capability>.md` fragment, placed at
`.agents/AGENTS.<capability>.md`. The root AGENTS.md routes to these:

```markdown
## Context Routing

| Working in...              | Load before acting                         |
|----------------------------|--------------------------------------------|
| `pipelines/` or `kedro/`   | READ `.agents/AGENTS.pipeline.md`          |
| `src/` or `services/`      | READ `.agents/AGENTS.server.md`            |
| legacy code / stored procs | READ `.agents/AGENTS.archaeology.md`       |
| `frontend/` or `ui/`       | READ `.agents/AGENTS.frontend.md`          |
| hardware / device code     | READ `.agents/AGENTS.hardware.md`          |
```

The capability sub-context files are dense and domain-specific. They are only
loaded when that context is active, keeping the default session token cost to
the root AGENTS.md plus `common/` skills only.

To properly map cross-cutting and universal capabilities, the root AGENTS.md also maintains a **Common Skills** routing table. This is critical for skills that dictate structural governance (like the `architect` acting before structural changes) and the knowledge feedback loop (like the built-in `skill-creator` feeding the `learning-protocol`).

```markdown
### Common Skills

| Task / Context                        | Use Agent Skill                             |
|---------------------------------------|---------------------------------------------|
| Architecture & System Design          | `architect`                                 |
| Writing ADRs (`docs/adr/`)            | `adr-writer`                                |
| Documenting Technical Decisions       | `decision-logger`                           |
| Code Review & Tests (`tests/`)        | `code-reviewer`                             |
| Characterization Testing              | `characterization-tester`                   |
| Writing BDD Specs                     | `bdd-writer`                                |
| Refactoring & Complexity              | `refactor-complexity`                       |
| Writing Documentation                 | `technical-writer`                          |
| Security Reviews                      | `security-expert`                           |
| CI/CD & Infrastructure                | `gitops-expert`                             |
| Custom Tool Creation (`tools/`)       | `tool-writer`                               |
| Instrumentation & Telemetry           | `telemetry`                                 |
| Learning & Pattern Sharing            | `learning-protocol`                         |
| Creating & Updating Skills            | `skill-creator` (Built-in)                  |
```

### 6. Named starters become capability presets

Starters are no longer monolithic templates. They are **named presets** — a
convenience alias for a capability combination plus a project scaffold:

```
cornerstone/data/presets/
├── archaeology.json          → capabilities: ["archaeology"]
├── server.json               → capabilities: ["server"]
├── full-stack.json           → capabilities: ["server", "frontend"]
├── legacy-modernization.json → capabilities: ["archaeology", "pipeline"]
├── iot.json                  → capabilities: ["hardware", "server"]
└── pipeline.json             → capabilities: ["pipeline"]
```

`cornerstone new --starter full-stack` resolves to
`--capabilities server,frontend` and generates the appropriate scaffold.

The existing `base`, `mcp`, and `api` starters map to:
- `base` → no capability (common only) — kept for minimal projects
- `mcp` → `server` preset
- `api` → `server` preset (MCP + API are unified; pure-MCP is a configuration)

### 7. Learning protocol target

The learning-protocol's existing § 4 (Upstream Knowledge Sharing) is updated:
the upstream push target is `deagentic/cornerstone-agents`, not
`deagentic/cornerstone`. The Cornerstone CLI repo receives ADRs and CLI
improvements; the agents repo receives skill improvements and new skills.

The push flow becomes:

```
Agent in Project X learns a generalizable Kedro pattern
  → writes SKILL.md locally via skill-creator workflow
  → learning-protocol § 4: push to cornerstone-agents/capabilities/pipeline/
  → all projects running `cornerstone sync` receive the improvement
    on their next sync
```

This closes the continuous growth loop: every project is both a consumer and
a contributor to the shared brain.

---

## Considered Alternatives

### A. CLI carries all agents (current state)
Skills ship inside the pip package. No external repo needed.

**Rejected because:** Agents version is pinned to CLI version. Updating a skill
requires a CLI release. A pipeline team cannot improve their Kedro skill without
a Cornerstone release. Growth is bottlenecked by the CLI release cycle.

### B. Git submodule pointing to agents repo
`.agents/` is a git submodule tracking `deagentic/cornerstone-agents`.

**Rejected because:** Submodule state diverges easily. `git pull
--recurse-submodules` is non-obvious. Detached HEAD states confuse teams.
Sparse checkout is not available without additional configuration. Previously
evaluated and rejected in ADR-0005.

### C. pip package for agents (`pip install cornerstone-agents`)
Skills are a versioned Python package. Projects declare a version dependency.

**Rejected because:** Skills are Markdown files, not Python code. Packaging them
as pip introduces an artificial dependency on PyPI infrastructure and forces
semver releases for what are essentially documentation updates. Git is the right
transport for file trees.

### D. Full sparse checkout submodule
Submodule + sparse checkout configured at generation time.

**Partially adopted:** The sparse checkout mechanism is adopted (Option D) but
without the submodule tracking (rejected per ADR-0005). `cornerstone sync` owns
the checkout operation, not git submodule machinery.

---

## Consequences

### Positive
- **Single source of truth.** Skills live in one place. Improvements propagate
  to all projects on next sync.
- **Zero token waste.** Skills not relevant to declared capabilities are never
  checked out and never loaded.
- **Continuous growth.** The learning-protocol push flow now has a clear target.
  Every project contributes back.
- **Emergent integrations are first-class.** `server+pipeline` producing the
  Kedro MCP adapter is a defined artifact, not an ad-hoc arrangement.
- **Named presets simplify onboarding.** `cornerstone new --starter
  legacy-modernization` is self-documenting.

### Negative / Risks
- **Requires `deagentic/cornerstone-agents` to exist.** This repo must be
  created and bootstrapped from the current `.agents/skills/` content before
  any project can sync. This is the immediate next step.
- **Network dependency for sync.** Projects cannot sync offline. Mitigated by
  caching: `cornerstone sync --cache` uses the last successful checkout.
- **`agents_ref` pinning requires discipline.** Teams must decide when to
  upgrade their agents ref. An unpinned `main` ref gives latest skills but
  risks instability. Recommendation: pin to semver tags; upgrade intentionally.
- **Integration layer is manually curated.** Inferred integrations are only
  available if someone has written the integration glue. Missing integrations
  fall back gracefully (common + individual capabilities only).

---

## Implementation Plan

This ADR authorises the following work, to be tracked in separate issues:

1. **Create `deagentic/cornerstone-agents`** — migrate current `.agents/skills/`
   content into the `common/` and `capabilities/` taxonomy. Tag `v1.0.0`.
2. **Extend `.cornerstone` schema** — add `capabilities`, `agents_repo`,
   `agents_ref` fields. Update `cornerstone/runtime/init_cmd.py`.
3. **Implement `cornerstone sync`** — sparse checkout logic in
   `cornerstone/runtime/sync.py`. Wire into `cornerstone sync` CLI command.
4. **Generate hierarchical AGENTS.md** — post-gen hook builds root AGENTS.md
   (router) + per-capability fragment files from capability metadata.
5. **Define capability metadata** — each capability directory contains
   `capability.json` declaring its name, description, required integrations,
   and AGENTS fragment path.
6. **New skills for `pipeline`** — `kedro-builder`, `deacero-domain`,
   `squit-data`, `kedroviz-specialist` (separate ADR per skill).
7. **New integration: `server+pipeline`** — Kedro MCP adapter design
   (ADR-0030).
8. **Update learning-protocol** — change upstream push target from
   `deagentic/cornerstone` to `deagentic/cornerstone-agents`.

---

## References

- ADR-0005: Session-start skill sync (rejected submodule option)
- ADR-0023: Archetype reference implementations in `services/`
- ADR-0025: Cornerstone pip-first dual-mode CLI
- Learning Protocol: `.agents/skills/core/learning-protocol/SKILL.md § 4`
