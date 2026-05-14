# ADR-0080 — Community V1 Beta Merges

## Status
Accepted

## Date
2026-05-14

## Context
Merging pending pull requests into the `feature/community-v1-beta` branch to consolidate the Community Edition rollout.
PRs included:
- #322: hotfix(quality)
- #99: fix(ci) - SonarQube quality gate enforcement
- #97: feat(graph-service) - query_graph and build fixes

## Decision
Consolidate all pending features and fixes into the community-v1-beta branch.
Sanitize internal DeAcero information (SQUIT endpoints, IP addresses) in synced skills to comply with Community Edition standards.

## Consequences
- Unified branch for Community Edition rollout.
- Resolved ADR numbering conflicts.
- Sanitized skills safe for public release.
