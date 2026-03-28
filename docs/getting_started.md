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

## Next Steps
- Review the [CLI Reference](cli_reference.md) to understand the available commands.
- Read the [MCP Guide](mcp_guide.md) to learn how agents interact with your project.
