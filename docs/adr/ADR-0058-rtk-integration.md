# ADR-0058: Integrate RTK (Rust Token Killer) into Cornerstone

**Status:** Proposed
**Deciders:** Juan Jose Alban Ortiz
**Date:** 2026-04-19
**Tracks:** https://github.com/deagentic/cornerstone/issues/68

## Context and Problem Statement

Token usage is a major cost and latency driver in agentic workflows. Standard CLI tool outputs (like `ls`, `git status`, `pytest`, etc.) are often verbose and contain noise that doesn't help the agent but consumes context.

[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk) is a high-performance CLI proxy that reduces LLM token consumption by 60-90% by filtering and compressing command outputs.

How should we integrate RTK into the Cornerstone framework and its starters?

## Decision Drivers

- Reduce token costs for agents using Cornerstone-generated projects.
- Improve agent speed by reducing the amount of context to process.
- Ensure the integration is transparent and easy to manage.

## Proposed Decision

1.  **Framework Integration**:
    - Add `cornerstone rtk` command to manage RTK installation and initialization (`rtk init -g`).
    - Update `cornerstone doctor` to check if RTK is installed and active.
    - Add RTK status to `cornerstone status`.

2.  **Starter Integration**:
    - Add `rtk` as a recommended dependency in `pyproject.toml` for all starters.
    - Update `AGENTS.md` in starters to recommend using `rtk` commands.
    - Pre-initialize RTK in the `post_gen_hook.py` of cookiecutters if the environment allows.

3.  **New Starter**:
    - Create an `rtk` starter for building custom RTK filters and integrations.

## Rationale

- RTK provides significant token savings with minimal overhead (<10ms).
- It supports a wide range of commands used by our agents (git, pytest, ruff, etc.).
- Transparent auto-rewrite via `rtk init -g` means existing agent skills don't need modification.

## Consequences

- **Positive**: 60-90% token reduction on common dev commands.
- **Positive**: Better agent performance due to smaller context.
- **Negative**: Adds a binary dependency (Rust-based `rtk`) that needs to be installed.
