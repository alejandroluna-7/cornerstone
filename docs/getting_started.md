# Getting Started

Welcome to Cornerstone! This guide will help you install the Cornerstone CLI and scaffold your first project.

## Prerequisites

Before installing Cornerstone, ensure you have the following installed on your system:
- **Python 3.11+**: Required for the Cornerstone CLI and runtime tools.
- **GitHub CLI (`gh`)**: Required for authentication and repository management during scaffolding.

## Installation

Cornerstone is distributed as a context-aware Python package. You can install it directly from the GitHub repository using `pip`:

```bash
pip install git+https://github.com/deagentic/cornerstone
```

This single installation gives you access to both the factory scaffolding tools (when run outside a project) and the runtime toolkit (when run inside a generated project).

## Scaffolding Your First Project

Once installed, you can use the `cornerstone` CLI to scaffold a new project from one of our available starters.

1. **List Available Starters:**
   To see the gallery of available archetypes, run:
   ```bash
   cornerstone starters
   ```

2. **Generate a Project:**
   Use the `new` command to scaffold a project. For example, to create a new API project:
   ```bash
   cornerstone new --starter api --name my-new-api
   ```

This will create a new directory named `my-new-api` with a complete, context-aware project structure. The generated project includes everything you need, from observability configuration to specialized agent skills.

### Available Starters

| Starter | Best for |
|---------|----------|
| `base` | General-purpose discovery and modernization |
| `cli` | Building dual-mode CLI + MCP tools |
| `mcp` | MCP-only servers (no CLI) |
| `api` | FastAPI + PostgreSQL microservices |
| `archaeology` | Reverse-engineering legacy systems — produces BDD specs handed off to the TDD team |

Example commands:
```bash
# Start a legacy archaeology project
cornerstone new --starter archaeology --name my-legacy-system

# Start a modern CLI tool
cornerstone new --starter cli --name my-new-tool
```

### Starting a New Feature (TDD+BDD Workflow)

Every generated project comes with a full **TDD+BDD development team** pre-configured in `.agents/skills/software/quality/`. The workflow is:

1. **tech-lead** — Define acceptance criteria and Definition of Done (blocks if ACs are vague)
2. **bdd-writer** — Write Gherkin scenarios *before* any code
3. **tdd-developer** — Write failing unit tests (RED phase)
4. **tdd-developer** — Implement until green (GREEN + REFACTOR)
5. **code-reviewer** — Review diff + verify TDD discipline
6. **qa-validator** — Scenario coverage audit + exploratory testing (last gate before merge)

Load the appropriate skill from `.agents/skills/software/quality/` at each phase.

## Next Steps
- Review the [CLI Reference](cli_reference.md) to understand the available commands.
- Read the [MCP Guide](mcp_guide.md) to learn how agents interact with your project.
