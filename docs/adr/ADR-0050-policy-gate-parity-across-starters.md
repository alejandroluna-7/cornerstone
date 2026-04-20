# ADR-0050: Policy-Gate Parity Across All Starter Templates

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Architect (Claude)
**Date:** 2026-04-14
**Technical Story:** All five starter templates (base, cli, mcp, api, pipeline) were missing Gitflow enforcement, SemVer validation, and Conventional Commits checking — three of the four Cornerstone policy gates. ADR-0049 mandated full governance delivery; this ADR defines exactly what that means for CI policy gates.

---

## Context and Problem Statement

Cornerstone enforces four policy gates in its own CI pipeline (`ci.yml` → `policy-gates` job): ADR mandate, Gitflow branch naming, Semantic Versioning, and Conventional Commits format. The starter templates ship CI pipelines for generated projects — but only some templates include the ADR gate, and none include the other three. Per ADR-0049, templates are the governance delivery vehicle. **Which policy gates must every generated project's CI enforce, and how should they be implemented in the template?**

---

## Decision Drivers

- ADR-0049 mandates full governance delivery — partial gate inclusion defeats the purpose.
- The four Cornerstone policy gates are not framework-specific; they apply equally to any DeAcero software project (Gitflow is a branching strategy, not a Cornerstone implementation detail).
- Generated project CI must be self-contained — it cannot depend on calling back to the Cornerstone repo for enforcement scripts. Scripts must be shipped with the template or invocable via `cornerstone` CLI.
- The `cornerstone` CLI is already a dependency in generated projects (used for `emit-event`, `sync`, etc.); policy gate scripts can be exposed as `cornerstone` subcommands rather than copied files.
- Templates must be maintainable — five separate copies of `enforce_gitflow.py` would diverge over time.

---

## Considered Options

- **Option 1 — Copy enforcement scripts into each generated project**
  `tools/enforce_gitflow.py`, `tools/enforce_semver.py`, etc. are copied into `{{cookiecutter.project_slug}}/tools/` and invoked directly in CI.

- **Option 2 — Expose policy gates as `cornerstone` CLI subcommands**
  Policy gate logic lives in `cornerstone/runtime/gates/` (or similar). Generated project CI calls `cornerstone gate gitflow`, `cornerstone gate semver`, etc. Since `cornerstone` is a declared dependency (`pip install cornerstone`), this works in any environment with the venv active.

- **Option 3 — Use pre-commit hooks only, no CI enforcement**
  Policy gates run only at commit time via pre-commit. No CI job needed.

---

## Decision Outcome

**Chosen option: Option 2 — Expose policy gates as `cornerstone` CLI subcommands.**

Because: it keeps enforcement logic in one place (the Cornerstone package) rather than copied into every generated project. When a gate is improved in Cornerstone, a `pip install --upgrade cornerstone` propagates the improvement to all governed projects without template regeneration. Option 1 creates 5× maintenance surface and guarantees drift. Option 3 is insufficient — pre-commit hooks are bypassable via `--no-verify`, and CI is the authoritative enforcement layer per the Cornerstone security posture (ADR-0007).

### Positive Consequences

- All four policy gates enforced in every generated project's CI from day zero.
- Gate improvements propagate via `cornerstone upgrade`, not template regeneration.
- CI YAML templates stay thin — a single `cornerstone gate <name>` call per gate.
- Consistency guaranteed: all DeAcero projects run identical gate logic at the same version.

### Negative Consequences

- Policy gates require `cornerstone` CLI to be installed in the CI environment (already true for `emit-event` and `sync` usage).
- Implementing `cornerstone gate` subcommands is additional work before templates can be updated.
- Generated projects are now pinned to the Cornerstone version at install time for gate behavior — upgrading Cornerstone may change gate behavior (intentional, but teams must be aware).

---

## Pros and Cons of the Options

### Option 1 — Copy scripts into generated projects

- Good, because projects are fully self-contained (no Cornerstone version dependency at runtime)
- Bad, because 5 copies of each script diverge over time
- Bad, because bug fixes require template regeneration or manual patching of existing projects

### Option 2 — `cornerstone gate` CLI subcommands

- Good, because single source of truth for all gate logic
- Good, because improvements propagate via `pip install --upgrade cornerstone`
- Good, because CI YAML is thin and readable
- Bad, because `cornerstone` must be available in CI (`pip install cornerstone[dev]`)
- Bad, because `cornerstone gate` subcommands must be implemented first

### Option 3 — Pre-commit only

- Good, because no CI changes needed
- Bad, because `git commit --no-verify` bypasses all gates
- Bad, because CI is the authoritative enforcement layer (ADR-0007)
- Bad, because CI runners that don't install pre-commit are ungoverned

---

## Implementation Plan

1. Add `cornerstone/runtime/gates/` module with subcommands:
   - `cornerstone gate adr` — checks for pending ADR file (currently in `tools/check_adr_gate.py`)
   - `cornerstone gate gitflow` — Gitflow branch naming validation (from `tools/enforce_gitflow.py`)
   - `cornerstone gate semver` — SemVer bump validation (from `tools/enforce_semver.py`)
   - `cornerstone gate commits` — Conventional Commits format check
2. Update all starter templates' `ci.yml` to add `policy-gates` job calling `cornerstone gate <name>` for all four gates.
3. Update all starter templates' `sonar-project.properties` per ADR-0051.

---

## Links

- Implements ADR-0049 (templates as governance delivery vehicle)
- Relates to ADR-0007 (OWASP CI/CD security posture)
- Relates to ADR-0014 (atomic commit policy — Conventional Commits)
- Relates to ADR-0036 (GitHub branch strategy — Gitflow)
- Leads to ADR-0051 (SonarQube multi-tool configuration standard)
- Relates to ADR-0025 (cornerstone pip-first dual-mode CLI)
