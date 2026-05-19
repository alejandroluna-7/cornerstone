# ADR-0097: sonarqube-mgmt Skill Integration into cornerstone-agents

**Status:** Accepted
**Deciders:** DeAcero Platform Team
**Date:** 2026-05-19

---

## Context and Problem Statement

Cornerstone already ships `sonar_sync.py` and `sonar_to_github_issues.py` as
automation tools, and multiple ADRs (0075, 0078, 0081, 0082, 0088) document
SonarQube governance decisions. However, agents working in this repository had
no dedicated skill for interactively reviewing, triaging, and fixing SonarQube
issues. When asked to address code quality or security findings, an agent had to
reconstruct the SonarQube API workflow from scratch on every session.

---

## Decision

Add a `sonarqube-mgmt` skill to `cornerstone-agents` at
`common/software/quality/sonarqube-mgmt/`. The skill ships three components:

- `SKILL.md` — workflows for searching, reviewing, and fixing SonarQube issues
- `references/fix_patterns.md` — curated fix recipes for the most common finding
  types in this codebase
- `scripts/sonarqube_client.py` — thin CLI wrapper over the SonarQube Web API

Because this skill is universally relevant to any project that integrates
SonarQube (not domain-specific), it is placed under `common/software/quality/`
per the three-layer taxonomy defined in ADR-0029.

The skill is registered in the Common Skills table in `AGENTS.md` and deployed
to `.agents/skills/software/quality/sonarqube-mgmt/` so it is available in
every session without an explicit `cornerstone sync`.

---

## Consequences

- Agents can now address SonarQube findings in a single session without
  rediscovering the API or fix patterns.
- `sonarqube-mgmt` must be kept in sync with `sonar_sync.py` and
  `sonar_to_github_issues.py` if API credentials or the host URL change.
- The skill's default `SONAR_HOST` (`https://snr.kronosb.com`) and
  `SONAR_TOKEN` rely on environment variables; no credentials are embedded in
  the skill files.
