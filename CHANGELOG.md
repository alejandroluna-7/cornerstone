# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Entries are generated automatically by `tools/bump_version.py`.

---

## [0.26.11] — 2026-05-13

- `fix(quality)`: extract repeated string literals to module constants (SonarQube S1192)

## [0.26.10] — 2026-05-13

- `fix(quality)`: remove unused repo_url parameter from _fetch_into (SonarQube S1172)

## [0.26.9] — 2026-05-13

- `fix(quality)`: merge nested if statements into single condition (SonarQube S1066)

## [0.26.8] — 2026-05-13

- `fix(quality)`: replace reluctant quantifier with negative-lookahead (SonarQube S6019)

## [0.26.7] — 2026-05-13

- `fix(quality)`: _init_project returns 1 on OSError (SonarQube S3516)

## [0.26.6] — 2026-05-13

- `fix(quality)`: remove unused function parameters (SonarQube S1172)

<<<<<<< Updated upstream
=======
## [0.26.5] — 2026-04-03

- `test(coverage)`: raise test coverage from 73% to 97% across cornerstone modules

## [0.26.4] — 2026-04-01

- `fix(lint)`: zero flake8/pylint errors — E203 excluded, templates excluded, W0621 fixed

## [0.26.3] — 2026-04-01

- `test(runtime)`: achieve 100% coverage on mcp.py, booster.py, memory.py

## [0.26.2] — 2026-04-01

- `fix(quality)`: fix sonarqube gate failures — security hotspot, type error, coverage

## [0.26.1] — 2026-04-01

- `fix(ci)`: fix sonarqube build workflow — generate reports before scan

## [0.26.0] — 2026-04-01

- `feat(swarm)`: integrate ruflo-inspired agentic infrastructure and swarm protocols

## [0.25.0] — 2026-03-30

- `feat(gitops)`: centralize starters and implement Git Flow CLI

## [0.24.0] — 2026-03-30

- `feat(scaffold)`: enforce entrypoint and adapter isolation in generated cli and mcp projects

>>>>>>> Stashed changes
## [0.23.1] — 2026-03-29

- `fix(quality)`: address sonarqube/pylint findings and improve test coverage

## [0.23.0] — 2026-03-29

- `feat`: enhance doctor, add update command, and refactor-complexity skill

## [0.22.0] — 2026-03-29

- `feat`: implement cornerstone doctor and update commands (ADR-0033)

## [0.21.2] — 2026-03-29

- `fix`: reduce security noise and improve coverage configuration

## [0.21.1] — 2026-03-29

- `fix(ci)`: enable coverage reporting and fix artifact flow for SonarQube

## [0.21.0] — 2026-03-29

- `feat`: deep mkdocs integration and ignore site artifacts

## [0.20.0] — 2026-03-29

- `feat`: implement ADR management workflow tool (fix imports and format)

## [0.19.0] — 2026-03-29

- `feat(agents)`: implement eval-gated sync (ADR-0030)

## [0.18.6] — 2026-03-29

- `refactor`: move sync logic to cli to satisfy architectural constraints

## [0.18.5] — 2026-03-29

- `fix`: update starter post-gen hooks and ci workflows

## [0.18.4] — 2026-03-28

- `fix`: update starter dependencies and cleanup package data

## [0.18.3] — 2026-03-28

- `fix(ci)`: correct indentation and paths in CI workflow

## [0.18.2] — 2026-03-28

- `refactor`: absorb legacy CI tools into native CLI (Phase 5)

## [0.18.1] — 2026-03-28

- `refactor`: absorb legacy CI tools into native CLI (Phase 5)

## [0.18.0] — 2026-03-28

- `feat`: add dual-mode cli starter per ADR-0025

## [0.17.0] — 2026-03-28

- `feat`: implement ADR-0029 composable capability taxonomy

## [0.16.1] — 2026-03-28

- `test(agents)`: unit + BDD tests for eval gate (ADR-0030 §2)

## [0.16.0] — 2026-03-28

- `feat(agents)`: eval-gated sync — ADR-0030 §2 accept/reject/speciate gate

## [0.15.0] — 2026-03-28

- `feat(agents)`: ADR-0030 agentic skill evolution — soul.md, speciation model, cornerstone new agent

## [0.14.0] — 2026-03-28

- `feat(sync)`: wire cornerstone sync with session-start auto-sync and cache-check fast path

## [0.13.1] — 2026-03-28

- `fix(cli)`: make new/starters work from any directory + add --starter/--name/--output-dir flags

## [0.13.0] — 2026-03-28

- `feat(starters)`: add mandatory quality gate — all starters must ship passing BDD + unit tests

## [0.12.0] — 2026-03-28

- `feat(starters)`: add BDD test infrastructure to mcp and api starters

## [0.11.1] — 2026-03-27

- `test(bdd)`: add Gherkin feature files and step definitions for Phase 5 modules

## [0.11.0] — 2026-03-27

- `feat(phase-5)`: absorb tools/ into cornerstone/runtime/ — complete ADR-0026 Phase 5

## [0.10.1] — 2026-03-27

- `test(coverage)`: complete test coverage for runtime MCP, factory, and CLI

## [0.10.0] — 2026-03-27

- `feat(phase-3-4-5-6)`: Runtime MCP, Factory MCP, CLI routing, deprecations, import isolation

## [0.9.0] — 2026-03-27

- `feat(phase-2)`: package restructure — cornerstone/ skeleton + starters moved to package data

## [0.8.3] — 2026-03-27

- `test(phase-1)`: roundtrip generation tests for all three starters (ADR-0026 §12.1)

## [0.8.2] — 2026-03-27

- `fix(phase-0)`: pre-migration defect remediation before CLI restructure

## [0.8.1] — 2026-03-27

- `fix(starters)`: align .mcp.json with ADR-0026 Runtime MCP contract

## [0.8.0] — 2026-03-27

- `feat(starters)`: Kedro-style starters system with base, mcp, and api archetypes (ADR-0024)

## [0.7.0] — 2026-03-27

- `feat(starters)`: Kedro-style starters system — `cornerstone new --starter` CLI with base, mcp, api archetypes (ADR-0024)

## [0.6.0] — 2026-03-27

- `feat(architecture)`: formalize services/ as archetype reference implementations (ADR-0023)

## [0.5.0] — 2026-03-27

- `feat(architecture)`: extract observability service to standalone repo (ADR-0023)

## [0.4.7] — 2026-03-27

- `fix(ci)`: scan all PR commits for [skip-adr] token, not just HEAD

## [0.4.6] — 2026-03-27

- `fix(ci)`: use git log for commit message in ADR gate, install service packages

## [0.4.5] — 2026-03-27

- `fix(quality)`: eliminate all remaining pylint/flake8 findings — 10.00/10 score

## [0.4.4] — 2026-03-27

- `fix(security)`: suppress bandit false positives and add nosec annotations (#27-#31)

## [0.4.3] — 2026-03-27

- `fix(lint)`: enforce cognitive complexity < 12 across all python files

## [0.4.2] — 2026-03-27

- `fix(quality)`: suppress W0611 unused-import in alembic env.py (S23 follow-up)

## [0.4.1] — 2026-03-27

- `fix(docs)`: fix Mermaid diagram rendering and lint issues

## [0.4.0] — 2026-03-27

- `feat(ci)`: add cognitive complexity gate via pre-commit and SonarQube (ADR-0022)

## [0.3.0] — 2026-03-27

- `feat(agents)`: gate skill files under ADR mandate and add skill commit type

## [0.2.0] — 2026-03-27

- `feat(versioning)`: add agentic semantic versioning via commit-msg hook
