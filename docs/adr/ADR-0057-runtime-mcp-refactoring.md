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

## Proposed Architecture

We will abandon the monolithic `mcp.py` file in favor of a well-structured package that enforces security (Path Jailing) and separates responsibilities.

```mermaid
graph TD
    subgraph Cornerstone_Runtime ["cornerstone/runtime/"]
        CLI["cli.py (Entrypoint · Dual Mode)"]
        CTX["context.py (find_project_root)"]
        
        subgraph MCP_Server ["mcp.py (FastMCP · 13 Tools)"]
            
            subgraph Tools_Knowledge ["Knowledge Domain"]
                TK1["get_project_context · get_conventions"]
                TK2["list_adrs · get_adr · search_adrs"]
            end
            
            subgraph Tools_Agents ["Agent Domain"]
                TA1["list_skills · get_skill"]
                TA2["list_subagents · list_tools"]
            end
            
            subgraph Tools_Workspace ["Workspace Domain"]
                TW1["agent_booster"]
                TW2["store_memory · retrieve_memory"]
            end
            
            subgraph Internal_Helpers ["Internal Helpers (inline)"]
                PARSE["_parse_adr_meta · _extract_adr_fields"]
                JAIL["Path validation (resolve + startswith)"]
            end
        end
        
        subgraph Sync_Engine ["Sync on Startup"]
            Sync["sync.py (_sync_on_startup · synchronous)"]
        end
        
        subgraph Support_Modules ["Support Modules"]
            BOOST["booster.py (ruff/black transforms)"]
            MEM["memory.py (.cornerstone/memory.json)"]
        end
        
        subgraph Telemetry ["Telemetry"]
            EMIT["emit.py (HTTP fire-and-forget · threading)"]
        end
    end

    %% Wiring
    CLI --> CTX
    CTX --> MCP_Server
    MCP_Server -.->|"_sync_on_startup()"| Sync
    TK1 --> CTX
    TK2 --> PARSE
    TK2 --> JAIL
    TW1 --> BOOST
    TW1 --> JAIL
    TW2 --> MEM
    CLI -->|"emit-event"| EMIT

```

## Explicit Data Flows

The new flow resolves the three main bottlenecks: startup blocking, parsing fragility, and static intelligence.

### A. Zero-Latency Startup Sequence
1. **MCP Client:** The agent invokes `cornerstone --mode runtime mcp`.
2. **Initialization (`mcp_server/__init__.py`):** Instantiates FastMCP and delegates synchronization to an asynchronous background thread (`threading.Thread`).
3. **Immediate Response:** The MCP server starts in milliseconds, immediately accepting connections from the LLM using the local cache in `.agents/skills/`.
4. **Background Sync:** The sync thread executes `git ls-remote`. If changes exist, it updates the files via sparse-checkout and silently logs the event without interrupting the agent's STDIO stream.

### B. Robust Parsing Flow (Frontmatter)
When the agent calls `search_adrs()` or `list_skills()`:
1. The MCP reads the requested Markdown files.
2. It delegates extraction to `frontmatter_parser.py`.
3. The parser identifies the `---` YAML block and safely loads the metadata.
4. **Fallback:** If no YAML is found (e.g., for legacy ADRs), it gracefully degrades to the legacy Regex parser.
5. It returns reliable, structured metadata to the agent.

### C. Data-Driven Agent Routing
When the agent calls `list_skills()` to determine task delegation:
1. The MCP scans `.agents/skills/`.
2. For each discovered skill (e.g., `bdd-writer`), the MCP queries the local observability database (`.cornerstone_memory.db`).
3. It retrieves the historical CI pass rate (`ci.run passed=True` vs `False`) for events where `skill.invoked == 'bdd-writer'`.
4. It computes an empirical `routing_score` and delivers it to the agent, enabling mathematical, trust-based delegation.

## Consequences

- **Pros:** Zero-latency agent startup, robust metadata extraction resistant to formatting drift, safer file access, and data-driven agentic routing.
- **Cons:** Slight increase in codebase complexity (multi-threading for sync, frontmatter parsing dependencies).
- **Migration:** Existing ADRs without YAML frontmatter will still be parsed via the fallback mechanism until progressively updated.
