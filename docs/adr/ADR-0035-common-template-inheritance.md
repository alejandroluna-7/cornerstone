# ADR-0035: Common Template Inheritance for Starters

- **Status:** Accepted
- **Deciders:** DeAcero Agentic Team
- **Date:** 2026-03-29

---

## Context and Problem Statement

Cornerstone has multiple starter templates (`base`, `mcp`, `api`, `cli`). As these templates evolve, they independently duplicate a significant amount of boilerplate code. Specifically, universal agentic infrastructure—such as the `.telemetry/` SDK, the agentic tooling in the `tools/` folder (like `check_adr_gate.py` and `install_hooks.sh`), and their associated tests—must be kept synchronized manually across all starters.

This duplication causes configuration drift. A fix or enhancement to the telemetry SDK applied in `base` would not automatically be reflected in `api`, `cli`, or `mcp`.

## Decision Drivers

- Maintainability: Reduce duplication of shared framework scripts and configurations.
- Consistency: Ensure all new Cornerstone projects start with the exact same core infrastructure, telemetry, and git hooks.
- Flexibility: Each specific starter (e.g., `mcp`) still requires the ability to overwrite or add its own specific files (like `check_hexagonal_structure.py`).

## Considered Options

1.  **Monolithic Starter:** Combine all templates into one massive parameterized template with deep Jinja conditional logic.
    - *Rejected:* Increases the complexity of `cookiecutter.json` exponentially and makes template maintainability brittle.
2.  **External Git Submodules for Common Files:** Reference `tools/` and `.telemetry/` as submodules in generated projects.
    - *Rejected:* Breaks the "no magic" and "code ownership" philosophy of Agentic CI, making the generated projects overly complex to clone and manage.
3.  **Template Inheritance via Overlay (Common Mixin):** Create a `common` starter folder. The CLI framework copies `common` into the temporary scaffolding directory first, and then copies the specific requested starter *over* it, allowing it to override or add files.
    - *Accepted:* This leverages native filesystem overlay rules (via `shutil.copytree` with `dirs_exist_ok=True`). It requires minimal modifications to the framework and keeps templates modular and declarative.

## Decision Outcome

We chose **Option 3: Template Inheritance via Overlay**.

The `cornerstone.data.get_starter_path` has been modified. When scaffolding a new project via `cornerstone new`, the CLI will now:
1. Copy the `cornerstone/data/starters/common/` mixin template into the scaffolding target.
2. Copy the specific template (e.g., `cornerstone/data/starters/mcp/`) into the same target, merging directories and overwriting any duplicate files.

All common infrastructure files—namely `.telemetry/`, `tools/`, and foundational tests—have been moved out of `base`, `api`, `cli`, and `mcp`, and centralized into `common/`.

This guarantees that every template automatically inherits the exact same basic structure and SDKs, but the specific template can still overwrite anything it needs to be uniquely differentiated.
