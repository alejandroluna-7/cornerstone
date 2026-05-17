# Runtime Dependency Graph

**Scope:** `cornerstone` Python package — internal import relationships only.
**Branch:** `feature/community-v1-beta` (superset; see [Branch Divergence](#branch-divergence-hotfixquality-vs-featurecommunity-v1-beta) for differences).

---

## Overview

The `cornerstone.runtime` package is a collection of Python modules where each module implements one CLI command or subsystem (e.g., `adopt`, `doctor`, `sync`, `mcp`). All of these modules are wired together by a single entry point, `cli.py`, which parses arguments and dispatches to the appropriate module. The `factory` sub-package operates in parallel: it provides project scaffolding utilities that the CLI also imports directly. No runtime module imports from `factory`, and no factory module imports from `runtime` — the coupling is one-way through `cli`.

Understanding the import graph matters for three concrete reasons. First, when cherry-picking a bug fix across branches, you must copy every module in the transitive closure of the fix, or the target branch will raise `ModuleNotFoundError` at import time. Second, when writing isolated unit tests or standalone scripts that import a single module, knowing which modules have no internal dependencies tells you exactly what you can safely import without pulling the entire package. Third, new modules introduced after a branch diverged are invisible to that branch, and any module that transitively depends on them becomes uncopyable without a more invasive backport — the [Branch Divergence](#branch-divergence-hotfixquality-vs-featurecommunity-v1-beta) section maps those risks precisely.

---

## Layered Architecture

Modules are organised into five tiers based on their dependency depth. A module in tier N may only import from modules in tiers 0 through N-1. Modules marked **[F]** are feature-branch-only and do not exist on `hotfix/quality`.

### Tier 0 — Foundation

No internal imports. Safe to import in any context.

| Module | Role |
|---|---|
| `context` | Project-level context object (paths, config) |
| `logger` | Logging setup and formatter |
| `data` | Starter template data access |
| `cornerstone.__init__` | Package version string only |

### Tier 1 — Core Infrastructure

Depends only on Tier 0 or stdlib. These modules are bootstrapped early and expected to be stable.

| Module | Imports from |
|---|---|
| `init_cmd` | `cornerstone.__init__` |
| `emit` | (no internal deps) |
| `detect` **[F]** | (no internal deps; feature-branch-only) |
| `patterns` **[F]** | (no internal deps; feature-branch-only) |

### Tier 2 — Domain Logic

Business logic for individual features. Each module addresses one domain area.

| Module | Imports from |
|---|---|
| `adopt` | `logger`, `init_cmd`, `detect`**[F]**, `patterns`**[F]** |
| `eval_gate` | `context` |
| `eval` | `context` |
| `commit` | (no internal deps) |
| `adr` | `adopt` |
| `semver` **[F]** | (no internal deps; feature-branch-only) |
| `booster` **[F]** | (no internal deps; feature-branch-only) |
| `memory` **[F]** | (no internal deps; feature-branch-only) |
| `gitflow` **[F]** | (no internal deps; feature-branch-only) |

> `adopt` is the critical coupling point in this tier: it pulls in two feature-branch-only modules (`detect`, `patterns`). Any higher-tier module that imports `adopt` inherits that dependency transitively.

### Tier 3 — Orchestration

Coordinates multiple Tier 2 and Tier 1 modules to implement composite behaviour.

| Module | Imports from |
|---|---|
| `rtk` | `logger`, `adopt` |
| `status` | `rtk` |
| `sync` | `eval_gate` |
| `doctor` | `logger`, `adopt`, `init_cmd`, `rtk`, `status`, `sync` |
| `mcp` | `context`, `booster`**[F]**, `memory`**[F]**, `sync` |
| `flow` **[F]** | (no internal deps listed; feature-branch-only) |
| `self_update` **[F]** | `cornerstone.__init__` |
| `adr_mgmt` | (no internal deps — confirmed: stdlib only) |
| `update` | `data` |

### Tier 4 — Entry Point

`cli.py` imports every module above and routes commands. It is the only module with package-wide import reach.

---

## Dependency Graph

The diagram below renders all import edges. Feature-branch-only nodes (absent on `hotfix/quality`) are shown in a distinct style. Factory modules occupy a separate cluster.

```mermaid
graph TD
    classDef foundation fill:#2d4a2d,color:#cfffcf,stroke:#4a7a4a
    classDef featureOnly fill:#4a2d00,color:#ffd9a0,stroke:#996600
    classDef normal fill:#1e2a3a,color:#c8d8e8,stroke:#3a5a7a

    subgraph T0["Tier 0 — Foundation"]
        ctx["context"]:::foundation
        log["logger"]:::foundation
        dat["data"]:::foundation
        init["cornerstone.__init__"]:::foundation
    end

    subgraph T1["Tier 1 — Core Infrastructure"]
        init_cmd["init_cmd"]:::normal
        emit["emit"]:::normal
        detect["detect [F]"]:::featureOnly
        patterns["patterns [F]"]:::featureOnly
    end

    subgraph T2["Tier 2 — Domain Logic"]
        adopt["adopt"]:::normal
        eval_gate["eval_gate"]:::normal
        eval["eval"]:::normal
        commit["commit"]:::normal
        adr["adr"]:::normal
        semver["semver [F]"]:::featureOnly
        booster["booster [F]"]:::featureOnly
        memory["memory [F]"]:::featureOnly
        gitflow["gitflow [F]"]:::featureOnly
    end

    subgraph T3["Tier 3 — Orchestration"]
        rtk["rtk"]:::normal
        status["status"]:::normal
        sync["sync"]:::normal
        doctor["doctor"]:::normal
        mcp_rt["mcp"]:::normal
        flow["flow [F]"]:::featureOnly
        self_update["self_update [F]"]:::featureOnly
        adr_mgmt["adr_mgmt"]:::normal
        update["update"]:::normal
    end

    subgraph T4["Tier 4 — Entry Point"]
        cli["cli"]:::normal
    end

    subgraph Factory["Factory"]
        fac_ac["factory.agent_creator"]:::normal
        fac_mcp["factory.mcp"]:::normal
        fac_new["factory.new"]:::normal
    end

    %% Tier 1 internal
    init_cmd --> init

    %% Tier 2 internal
    adopt --> log
    adopt --> detect
    adopt --> init_cmd
    adopt --> patterns
    eval_gate --> ctx
    eval --> ctx
    adr --> adopt

    %% Tier 3 internal
    rtk --> log
    rtk --> adopt
    status --> rtk
    sync --> eval_gate
    doctor --> log
    doctor --> adopt
    doctor --> init_cmd
    doctor --> rtk
    doctor --> status
    doctor --> sync
    mcp_rt --> ctx
    mcp_rt --> booster
    mcp_rt --> memory
    mcp_rt --> sync
    self_update --> init
    update --> dat

    %% Factory internal
    fac_ac --> ctx
    fac_mcp --> fac_new
    fac_new --> dat

    %% CLI → Runtime (Tier 2)
    cli --> adopt
    cli --> eval
    cli --> commit
    cli --> adr
    cli --> semver
    cli --> flow
    cli --> gitflow
    cli --> self_update

    %% CLI → Runtime (Tier 3)
    cli --> rtk
    cli --> adr_mgmt
    cli --> doctor
    cli --> emit
    cli --> eval_gate
    cli --> init_cmd
    cli --> mcp_rt
    cli --> status
    cli --> sync
    cli --> update

    %% CLI → Foundation
    cli --> init
    cli --> ctx
    cli --> log

    %% CLI → Factory
    cli --> fac_ac
    cli --> fac_mcp
    cli --> fac_new
```

**Key:**
- Dark green nodes — Tier 0 Foundation (no internal deps)
- Orange nodes — feature-branch-only modules (absent on `hotfix/quality`)
- Blue-grey nodes — standard modules present on both branches

---

## Branch Divergence: hotfix/quality vs feature/community-v1-beta

### Background

`hotfix/quality` branched from `master` before the RTK integration landed (ADR-0058) and before the related feature modules were introduced. As a result, eight runtime modules exist on `feature/community-v1-beta` but are absent on `hotfix/quality`:

`runtime.booster`, `runtime.detect`, `runtime.flow`, `runtime.gitflow`, `runtime.memory`, `runtime.patterns`, `runtime.self_update`, `runtime.semver`

### The Cascading Import Problem

Python imports are resolved at import time, not at call time. If you cherry-pick a module file onto `hotfix/quality` but any of its transitive imports resolve to a missing file, the import fails immediately with `ModuleNotFoundError` — before any function in that module is ever called.

The critical path runs through `adopt`: `adopt.py` imports `detect` and `patterns`. Because `detect` and `patterns` do not exist on `hotfix/quality`, importing `adopt` on that branch fails. Every module that imports `adopt` therefore also fails transitively:

- `rtk` imports `adopt` → fails
- `adr` imports `adopt` → fails
- `doctor` imports `adopt` (and `rtk`, `status`, `sync`) → fails
- `status` imports `rtk` (which imports `adopt`) → fails
- `mcp` imports `sync` (safe) but also `booster` and `memory` (missing) → fails

### Mitigation: Copy Sets

When backporting any of the following modules to `hotfix/quality`, copy the entire set listed in the "Must also copy" column as well.

| Module to copy | Must also copy |
|---|---|
| `rtk.py` | `adopt.py`, `detect.py`, `patterns.py` |
| `adr.py` | `adopt.py`, `detect.py`, `patterns.py` |
| `doctor.py` | `adopt.py`, `detect.py`, `patterns.py`, `rtk.py`, `status.py`, `sync.py`, `eval_gate.py` |
| `status.py` | `rtk.py`, `adopt.py`, `detect.py`, `patterns.py` |
| `mcp.py` | `sync.py`, `eval_gate.py`, `booster.py`, `memory.py` |

For `doctor.py`, the copy set is large enough that a targeted cherry-pick may introduce more risk than it resolves. Prefer applying the fix directly on `hotfix/quality` using only the modules already present there, or promote the fix through a proper merge.

---

## Standalone Modules (Safe to Copy in Isolation)

The following modules have no transitive dependency on any feature-branch-only module. They can be copied to `hotfix/quality` or imported in isolated test contexts without any additional files.

| Module | Transitive deps (internal only) |
|---|---|
| `commit.py` | none |
| `emit.py` | none |
| `eval.py` | `context` |
| `eval_gate.py` | `context` |
| `init_cmd.py` | `cornerstone.__init__` |
| `update.py` | `data` |
| `adr_mgmt.py` | none (confirmed: stdlib imports only) |

All seven modules depend exclusively on Tier 0 foundation modules, which exist on every branch.

---

## Related Documents

- [General Architecture](general_architecture.md) — package-level structure and design philosophy
- [RTK Integration](rtk.md) — ADR-0058 context for the modules introduced post-divergence
- [Brownfield Adoption](adopt.md) — user-facing documentation for the `adopt` subsystem
- [ADR-0058: RTK Integration](adr/ADR-0058-rtk-integration.md) — decision record for the RTK feature set
