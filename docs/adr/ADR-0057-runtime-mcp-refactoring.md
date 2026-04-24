# ADR-0057: Runtime MCP Refactoring and Agentic Capabilities Enhancement

- **Status:** Proposed
- **Date:** 2026-04-24

## Context

The Cornerstone Runtime MCP (`cornerstone/runtime/mcp.py`) is the primary local context server for autonomous agents (Claude, Gemini, Cursor) working inside generated projects. It exposes tools like `get_adr()`, `list_skills()`, and `store_memory()`. 

As the framework has grown, the current implementation in `mcp.py` has accumulated technical debt:
1. **Synchronous Blocking:** The `_sync_on_startup()` function performs a synchronous `git ls-remote` (and potentially a `git fetch`) before `mcp.run()`. Network latency directly blocks the MCP from starting, freezing the agent's context initialization.
2. **Regex-Driven Parsing:** Extracting metadata from `ADR-*.md` and `SKILL.md` files relies on brittle regular expressions (e.g., `startswith("**Status:**")`). Changes in formatting break the tools silently.
3. **Static Telemetry (Hardcoded):** The `success_rate` in `list_skills()` is currently hardcoded (e.g., `0.95`, or `0.82` for re-implementation). It does not reflect actual CI pass rates from the local Observability SQLite DB.
4. **Monolithic Structure:** The file is over 400 lines long, mixing server initialization, file parsing, and tool definitions.
5. **Path Traversal Risk:** File reading tools blindly accept string paths without strict validation against the project root boundary.

## Decision

We will refactor the Runtime MCP following these four strategic axes:

### 1. Asynchronous/Background Startup
Move the `_sync_on_startup()` logic into a non-blocking background thread (`threading.Thread` or `asyncio.create_task`). The MCP server must start instantly using the local cache in `.agents/skills/`. Once the background sync completes, it will silently log the outcome.

### 2. YAML Frontmatter for Metadata
Replace regex-based parsing with robust YAML frontmatter extraction using a standard library approach (or `python-frontmatter`). 
- Tools will look for `---` YAML blocks at the top of ADRs and Skills. 
- A fallback regex parser will be kept temporarily for backwards compatibility with older ADRs.

### 3. Dynamic Skill Scoring via Telemetry
Connect the `list_skills()` tool to the local `.cornerstone_memory.db` or local telemetry cache to query actual `ci.run` success rates for specific skills. This transforms the static `routing_score` into an empirical feedback loop for the agent.

### 4. Modularization and Path Jailing
- Split `cornerstone/runtime/mcp.py` into a modular package: `cornerstone/runtime/mcp_server/`.
  - `__init__.py`: Server setup and FastMCP instance.
  - `tools_knowledge.py`: ADRs and Conventions.
  - `tools_agents.py`: Skills and Subagents.
  - `tools_workspace.py`: Booster, Memory, Tools listing.
- Implement a strict `require_safe_path(path_str)` helper that calls `pathlib.Path.resolve()` and asserts `is_relative_to(project_root)`.

## Consequences

- **Pros:** Zero-latency agent startup, robust metadata extraction resistant to formatting drift, safer file access, and data-driven agentic routing.
- **Cons:** Slight increase in codebase complexity (multi-threading for sync, frontmatter parsing dependencies).
- **Migration:** Existing ADRs without YAML frontmatter will still be parsed via the fallback mechanism until progressively updated.