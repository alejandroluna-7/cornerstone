# `cornerstone adopt` — Brownfield Migration Guide

> **ADR:** [ADR-0055](adr/ADR-0055-cornerstone-adopt-brownfield-migration.md)

Cornerstone assumes greenfield projects by default. `cornerstone adopt` is the path for
bringing an existing (brownfield) project into Cornerstone governance without breaking it.

---

## Quick Start

```bash
# Analyze a project and print the migration plan (no changes made)
cornerstone adopt ./my-legacy-app --plan-only

# Run full adoption non-interactively (CI / scripted use)
cornerstone adopt ./my-legacy-app --yes

# Interactive adoption (recommended for production codebases)
cornerstone adopt ./my-legacy-app
```

---

## The 5-Phase Pipeline

```
cornerstone adopt <path>
        │
        ▼
Phase 1 — ARCHAEOLOGY (automated)
        │  detect.py walks the project tree
        │  Produces: language, frameworks, test state, CI shape, architecture style
        ▼
Phase 2 — TARGET DESIGN (automated)
        │  Maps findings → target archetype (base/cli/api/pipeline/agents/mcp)
        │  Drafts ordered, reversible migration steps
        ▼
Phase 3 — HUMAN CHECKPOINT (interactive)
        │  Shows current state vs. target diff
        │  User approves / modifies / aborts
        │  Creates git branch: adopt/<project-name>
        ▼
Phase 4 — USER-PILOTED EXECUTION + AGENT SWARM (interactive)
        │  Human pilots step-by-step
        │  project-adopter skill orchestrates parallel agents
        │  Gates in WARN mode (CI exits 0, non-blocking)
        ▼
Phase 5 — GOVERNANCE APPLICATION (automated)
           Writes .cornerstone marker
           Gates graduate: warn → enforce
```

---

## Options

| Flag | Description |
|---|---|
| `--plan-only` | Run Phases 1–2 only; print the migration plan without making changes |
| `--yes` / `-y` | Non-interactive: auto-approve Phase 3 and apply Phase 5 immediately |
| `--branch NAME` | Custom git branch name (default: `adopt/<project-name>`) |

---

## Gate Graduation

Adopted projects enter a **probationary** state. Gates enforce incrementally:

| `adoption_stage` | Gates in WARN | Enforcement |
|---|---|---|
| `pre-adoption` | adr-gate, coverage-gate, gitops-gate, commit-gate | — |
| `phase-4` | adr-gate, coverage-gate, gitops-gate | — |
| `phase-5` | coverage-gate, gitops-gate | ADR gate: ENFORCE |
| `adr-enforced` | coverage-gate, gitops-gate | Coverage gate: ENFORCE |
| `coverage-enforced` | gitops-gate | GitOps gate: ENFORCE |
| `graduated` | none | All gates: ENFORCE |

Check current graduation status at any time:

```bash
cornerstone doctor
```

---

## Missing Tests Protocol

When the archaeology phase finds zero tests, adoption runs a full characterization
pipeline **before any refactoring**:

```
software-archeologist  →  bdd-writer  →  characterization-tester  →  tests/
```

Refactoring starts only after `characterization-tester` produces a green test suite.

This is enforced by the `project-adopter` skill (Phase 4 orchestrator).

---

## Phase 4: The `project-adopter` Skill

Phase 4 is user-piloted. After `cornerstone adopt` creates the `adopt/<name>` branch,
invoke the `project-adopter` skill in your agent:

```
cornerstone sync   # ensure project-adopter skill is available
# Then ask your agent: "Run the project-adopter skill on this project"
```

The skill pilots the swarm, asks for human approval at each step, and never
restructures code before a green test baseline exists.

---

## Example: Adopting a Flask API

```bash
$ cornerstone adopt ./billing-service --plan-only

[adopt] Phase 1 — Archaeology
  language:     python
  frameworks:   flask
  has_tests:    False
  has_ci:       False
  architecture: flat
  recommended:  api

[adopt] Phase 2 — Target Design
  target_starter: api
  migration_steps: 4

PHASE 3 — HUMAN CHECKPOINT
Current State:
  Language:     python
  Architecture: flat
  Has tests:    False
  Has CI:       False

Target starter: api

Migration Steps:
  1. [LOW]  Run characterization pipeline
  2. [HIGH] Refactor from 'flat' to hexagonal architecture
  3. [LOW]  Scaffold CI pipeline for Cornerstone gates
  4. [LOW]  Initialize ADR directory
  5. [MED]  Apply Cornerstone governance

[adopt] --plan-only: stopping after Phase 2
```

---

## See Also

- [ADR-0055](adr/ADR-0055-cornerstone-adopt-brownfield-migration.md) — Architecture decision
- [Getting Started](getting_started.md) — Greenfield project setup
- [CLI Reference](cli_reference.md) — Full CLI documentation
