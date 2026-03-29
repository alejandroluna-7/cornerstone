# ADR-0033: Cornerstone Doctor and Retro-compatible Updates

- **Status:** Proposed
- **Date:** 2026-03-29
- **Deciders:** Gemini CLI, DeAcero Agentic Team

---

## Context

As Cornerstone projects evolve, they may drift from the recommended environmental configurations or the latest improvements in the starter templates.
Users frequently encounter environment-specific warnings (e.g., Node.js deprecations, missing dependencies) and want a way to keep their projects up-to-date with the latest template features without losing their custom code.

## Decision

We will implement two new CLI capabilities:

1.  **`cornerstone doctor`**: A diagnostic and self-healing tool.
    - **Checks**:
        - Node.js version and common deprecation patterns in the environment.
        - Python version and missing required dependencies (`pytest-cov`, `import-linter`, etc.).
        - Git configuration and authentication status.
        - Validity of the `.cornerstone` marker.
        - Presence of mandatory `.env` variables.
    - **Fixes**: Automatically applies remediations for known issues (e.g., updating `pyproject.toml`, installing missing packages).

2.  **`cornerstone update`**: A retro-compatible template upgrade mechanism.
    - **Persistence**: We will extend the `.cornerstone` marker to store the `cookiecutter_vars` used during the initial generation.
    - **Re-generation**: The command will re-run the bundled starter template using the stored variables into a temporary directory.
    - **Merging**: It will use a "smart merge" approach (similar to `cruft`) to apply template changes to the existing project while preserving user modifications.

## Proposed Changes

### 1. Schema Update
The `.cornerstone` file will now include:
```json
{
  "starter": "mcp",
  "cookiecutter_vars": {
    "project_name": "My Service",
    "package_name": "my_service",
    ...
  },
  "template_version": "0.13.0"
}
```

### 2. Implementation of `cornerstone/runtime/doctor.py`
This module will contain the diagnostic logic.

### 3. Implementation of `cornerstone/runtime/update.py`
This module will handle the template re-generation and merging logic.

## Consequences

- **Improved Developer Experience**: Users can quickly fix environment issues.
- **Maintenance**: We need to ensure that starters remain compatible with the update mechanism.
- **Dependency**: The update mechanism might require external diff/merge tools or libraries like `cruft` (or we implement a lightweight version).
