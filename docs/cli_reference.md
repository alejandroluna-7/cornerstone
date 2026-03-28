# CLI Reference

The Cornerstone CLI is a dual-mode, context-aware tool. Its behavior changes automatically depending on whether you run it outside or inside a generated project.

- **Factory Mode:** Active when run outside a project. It acts as a scaffold factory.
- **Runtime Mode:** Active when run inside a project (detected via the `.cornerstone` marker file). It acts as a runtime toolkit and agent knowledge server.

---

## Factory Commands

These commands are available when `cornerstone` is run outside a generated project. They are primarily used for generating new projects and discovering archetypes.

### `cornerstone new`
Scaffolds a new project from a selected starter.
- **Usage:** `cornerstone new [--starter NAME] [--name NAME]`
- **Description:** Generates a project structure based on the specified archetype. It manages all templating and initial environment configuration without exposing the internal recipe engine.

### `cornerstone starters`
Lists all available project starters.
- **Usage:** `cornerstone starters`
- **Description:** Displays the gallery of available archetypes, including their descriptions, technology stacks, and reference implementations.

### `cornerstone mcp` (Factory)
Starts the Factory MCP (Model Context Protocol) server.
- **Usage:** `cornerstone mcp`
- **Description:** Exposes scaffolding tools via standard input/output (stdio) for agents that need to generate new projects as part of a larger workflow.

### `cornerstone version`
Prints the installed Cornerstone version.
- **Usage:** `cornerstone version`

---

## Runtime Commands

These commands are available when `cornerstone` is run inside a generated project. They provide essential health checks, telemetry emission, and enforcement of framework rules.

### `cornerstone status`
Performs a comprehensive readiness check.
- **Usage:** `cornerstone status [--json]`
- **Description:** Validates environment variables, observability configuration, GitHub authentication, and agent skill synchronization to ensure project health.

### `cornerstone emit`
Fires a telemetry event to the observability service.
- **Usage:** `cornerstone emit --event TYPE [--payload JSON]`
- **Description:** Used to securely record critical lifecycle events, errors, or custom metrics from within the project.

### `cornerstone adr check`
Enforces the ADR (Architecture Decision Record) gate.
- **Usage:** `cornerstone adr check`
- **Description:** Blocks code modifications unless they are paired with a documented and accepted ADR, ensuring strict architectural consistency.

### `cornerstone commit check`
Validates atomic commits and semantic versioning.
- **Usage:** `cornerstone commit check`
- **Description:** Ensures that all commits follow the atomic commit policy and strictly adhere to semantic versioning format gates.

### `cornerstone eval`
Runs the swarm evaluation sandbox.
- **Usage:** `cornerstone eval [--dry-run] [--model MODEL]`
- **Description:** Executes agentic evaluations to functionally test and validate agent behaviors, tools, and workflows within the local project context.

### `cornerstone mcp` (Runtime)
Starts the Runtime MCP Knowledge Server.
- **Usage:** `cornerstone mcp`
- **Description:** Provides agents with immediate, structured access to the framework's knowledge base (ADRs, conventions, skills, tools) over stdio.
