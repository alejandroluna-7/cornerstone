# ADR-0028: Cornerstone Evaluator Integration

- **Status:** Accepted
- **Date:** 2026-03-26
- **Deciders:** DeAcero Agentic Team
- **Supersedes:** ADR-0019 (execution engine location clause only)

## Context
The Swarm E2E evaluator (`tools/run_swarm_eval.py`) originally functioned as a detached standalone script. While effective, this fragmentation broke developer workflow normalization. The project already leverages `tools/cornerstone.py` (`cornerstone status`, `cornerstone report`) as the centralized CLI interface for all observability and administrative functions.

## Decision
We will subsume testing into the core CLI by exposing it as `cornerstone eval`.
1. `tools/run_swarm_eval.py` will transition from a standalone procedural script into an importable library module, exposing `run_evaluation(legacy_app_path, dry_run, model)`.
2. `tools/cornerstone.py` will act as the frontend argument parser, mapping `eval` inputs to the newly extracted Swarm evaluator engine.

## Consequences
### Positive
- Centralizes all operational commands into the primary CLI executable, establishing a stronger single source of truth.
- Standardizes helper flags horizontally across all functions.
- Decreases cognitive distance for developers attempting to benchmark the AI Swarm.

### Negative
- Mild bloat of the core `cornerstone.py` router logic, though this is managed by separating the business logic into distinct files.
