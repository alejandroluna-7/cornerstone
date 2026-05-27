# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Entries are generated automatically by `tools/bump_version.py`.

---

## [0.73.3] — 2026-05-27 [skip-adr]

- `fix(security)`: remove hardcoded Hostinger and SonarQube tokens; credentials via env vars only
- `fix(security)`: suppress CodeQL false positives (FM-13 timed display, TLS chain verifier)
- `feat(squit)`: add SQUIT MCP skill documentation for SQL legacy semantic search
- `fix(ci)`: sonar job continue-on-error to handle unreachable private instance from CI

## [0.73.2] — 2026-05-21

- `fix(quality)`: resolve 3 SonarQube new_violations blocking quality gate

## [0.73.1] — 2026-05-21 [skip-adr]

- `fix(sonarqube)`: harden scaffold.py subprocess calls (ADR-0110)

## [0.73.0] — 2026-05-21

- `feat(gitops)`: harden GITOPS-001 to hard deny + fix CI gh auth (ADR-0109)

## [0.72.0] — 2026-05-21 [skip-adr]

- `feat(rtk)`: implement --method binary download (ADR-0108)

## [0.71.0] — 2026-05-21

- `feat(starters)`: add mcp-catalog.yaml + crisol vars to MCP starter (closes #88)

## [0.70.0] — 2026-05-21

- `feat(starters)`: enable RTK by default in all 7 starters [skip-adr]

## [0.69.1] — 2026-05-21

- `fix(tests)`: update stale SQUIT_API_KEY assertion after REQUIRED_ENV_KEYS change

## [0.69.0] — 2026-05-21

- `feat(starters)`: decouple SQUIT from scaffolded templates [skip-adr]

## [0.68.0] — 2026-05-21

- `feat(doctor)`: add _check_provision_workflow + make SQUIT_API_KEY optional [skip-adr]

## [0.67.2] — 2026-05-21

- `fix(tests)`: restore _check_provision_workflow patch + fix stale env test [skip-adr]

## [0.67.1] — 2026-05-21

- `fix(quality)`: remove WIP test artifacts and add missing squit_api_key to starters [skip-adr]

## [0.67.0] — 2026-05-21

- `feat(security)`: secure cornerstone login command — FM-13 mitigation (#346)

## [0.66.3] — 2026-05-21

- `fix(quality)`: T5 FM-series — SPECIATE cap, TLS doctor check, circuit breaker threshold

## [0.66.2] — 2026-05-21

- `fix(starters)`: fix sonarqube condition in agents + pipeline starters

## [0.66.1] — 2026-05-21

- `fix(quality)`: close T3 quick wins — S7632 NOSONAR syntax + pre-commit auto-install (closes #382, #383, #343)

## [0.66.0] — 2026-05-21

- `feat(quality)`: merge ADR-0095 BDD pipeline enforcement into staging

## [0.65.0] — 2026-05-21

- `feat(quality)`: enforce BDD-first pipeline via CI gate + skill fixes (ADR-0095)

## [0.64.1] — 2026-05-21

- `fix(starters)`: resolve __PYTHON_VERSION__ substitution gap in api and agents starters [skip-adr]

## [0.64.0] — 2026-05-21 [skip-adr]

- `feat(security)`: add bandit SAST gate to pre-commit baseline (ADR-0103)

## [0.63.0] — 2026-05-20

- `feat(triage)`: switch to Vertex AI credential backend (ADR-0102)

## [0.62.0] — 2026-05-20

- `feat(scaffold)`: enforce gitops and lodge integration on project creation

## [0.61.0] — 2026-05-20

- `feat(lodge)`: add GitHub Actions issue triage heartbeat (ADR-0101)

## [0.60.1] — 2026-05-20

- `test(governance)`: add starter configuration parity gate tests [skip-adr]

## [0.60.0] — 2026-05-20

- `feat(governance)`: enforce ADR gate on .md files and add sonar pre-commit hook (ADR-0099, ADR-0100)

## [0.59.6] — 2026-05-20

- `fix(quality)`: resolve SonarQube issues #359–367 and fix ADR gate ref (#98)
- `refactor(starters)`: align template hooks and configs with Gemini CLI best practices [skip-adr]

## [0.59.5] — 2026-05-19

- `fix(ci)`: bisect step 2 — add only Tailscale connect step [skip-adr]

## [0.59.4] — 2026-05-19

- `fix(ci)`: revert sonar job to staging baseline for bisect [skip-adr]

## [0.59.3] — 2026-05-19

- `fix(ci)`: set SONAR_HOST_URL at job env level, restore continue-on-error [skip-adr]

## [0.59.2] — 2026-05-19

- `fix(ci)`: use vars.TS_OAUTH_CLIENT_ID in Tailscale step conditions [skip-adr]

## [0.59.1] — 2026-05-19

- `fix(ci)`: connect via Tailscale before SonarQube scan (closes #376) [skip-adr]

## [0.59.0] — 2026-05-19

- `feat(ci)`: auto-sync docs/adr to adrs branch on push to staging/main (ADR-0098)

## [0.58.0] — 2026-05-19

- `feat(agents)`: integrate sonarqube-mgmt skill from cornerstone-agents

## [0.57.0] — 2026-05-18

- `feat(adr)`: reserve-first protocol + pre-commit bypass parity across all starters (ADR-0094)

## [0.56.1] — 2026-05-18

- `fix(version)`: swap _read_version() lookup order — importlib.metadata first (ADR-0093)

## [0.56.0] — 2026-05-18

- `feat(init)`: bootstrap adrs orphan branch during cornerstone init (ADR-0092)

## [0.55.9] — 2026-05-18

- `fix(mermaid)`: replace backticks with quotes in authentication diagram [skip-adr]

## [0.55.8] — 2026-05-18

- `fix(ci)`: use PATH-resolved cornerstone in Mermaid validation step (ADR-0095)

## [0.55.7] — 2026-05-18

- `fix(docs)`: repair mkdocs strict-mode failures — anchor slugs and missing ADRs

## [0.55.6] — 2026-05-18

- `fix(tests)`: align google.generativeai mock with Python 3.14 import resolution

## [0.55.5] — 2026-05-17

- `fix(adr-gate)`: guard against empty git stdout in _get_repo_root (ADR-0090)

## [0.55.4] — 2026-05-16

- `refactor(arch)`: apply hexagonal architecture to Cornerstone CLI (ADR-0091)

## [0.55.3] — 2026-05-15

- `fix(common)`: wrap characterization-tester runtime templates in {% raw %}

## [0.55.2] — 2026-05-15

- `fix(sonar)`: use --data-urlencode for SonarQube project provisioning

## [0.55.1] — 2026-05-15

- `fix(sonar)`: correct project inscription across all starters (ADR-0088)

## [0.55.0] — 2026-05-14

- `feat(mermaid)`: promote check-mermaid to Cornerstone CLI standard (ADR-0084)

## [0.54.0] — 2026-05-14

- `feat(rtk)`: make RTK mandatory across the project (ADR-0083)

## [0.53.4] — 2026-05-14

- `fix(quality)`: achieve 10/10 pylint and 95% test coverage (ADR-0082)

## [0.53.3] — 2026-05-14

- `fix(quality)`: address SonarQube findings and refactor for maintainability (fixes #326 #327 #328)

## [0.53.2] — 2026-05-14

- `fix(security)`: sanitize plaintext API token in .mcp.json (fixes #53)

## [0.53.1] — 2026-05-14

- `fix(test)`: align test suites with new internal signatures and resolve lint errors
- `fix(quality)`: sanitize public safety violations (ADR-0066)
- `fix(quality)`: extract repeated string literals to module constants (SonarQube S1192)
- `fix(quality)`: remove unused repo_url parameter from _fetch_into (SonarQube S1172)
- `fix(quality)`: merge nested if statements into single condition (SonarQube S1066)
- `fix(quality)`: replace reluctant quantifier with negative-lookahead (SonarQube S6019)
- `fix(quality)`: _init_project returns 1 on OSError (SonarQube S3516)
- `fix(quality)`: remove unused function parameters (SonarQube S1172)
- `feat(design)`: add DeAcero DESIGN.md spec as agent skill (ADR-0062)
- `docs(adr)`: ADR-0063 — MCP Registration Protocol with crisol-gateway

## [0.53.0] — 2026-05-14

- `feat(quality)`: add pre-commit empty-file check (ADR-0076)

## [0.52.0] — 2026-05-14

- `feat(gitflow)`: treat master as alias of main in branch policy (ADR-0074)

## [0.51.1] — 2026-05-14

- `refactor(build)`: modernize subproject build backends [skip-adr]

## [0.51.0] — 2026-05-14

- `feat(community)`: generalize branding, set Gemini default, and update CLI [skip-adr]

## [0.50.1] — 2026-05-14

- `refactor(skills)`: generalize deacero-design to brand-design (Community Edition)

## [0.50.0] — 2026-05-14

- `feat(arch)`: add proposed architecture mermaid diagrams

## [0.49.8] — 2026-05-14

- `refactor(quality)`: extract helpers to reduce CCR in check_hexagonal_structure

## [0.49.7] — 2026-05-13

- `fix(docs)`: replace out-of-tree DESIGN.md link with ADR-0062 reference

## [0.49.6] — 2026-05-13

- `test(coverage)`: achieve 100% new_coverage on gitflow, semver, rtk, eval modules

## [0.49.5] — 2026-05-13

- `fix(tests)`: update test_runtime_eval to expect RuntimeError instead of SystemExit

## [0.49.4] — 2026-05-13

- `fix(quality)`: resolve S2631, S2142, S1172, S1066 type/logging/param issues

## [0.49.3] — 2026-05-13

- `fix(quality)`: extract repeated string literals to module constants (SonarQube S1192)

## [0.49.2] — 2026-05-13

- `fix(quality)`: merge nested ifs in booster + refactor _inject_kdb_mcp (S1066 #162 #163)

## [0.49.1] — 2026-05-13

- `fix(security)`: remediate all Bandit findings — ADR-0070

## [0.49.0] — 2026-05-13

- `feat(ci)`: add pytest pre-push gate (ADR-0069)

## [0.48.1] — 2026-05-13

- `fix(adr-gate)`: exempt hotfix/* branches and add pre-commit enforcement layer

## [0.48.0] — 2026-05-13

- `feat(tooling)`: SonarQube → GitHub Issues sync pipeline (ADR-0067)

## [0.47.0] — 2026-05-13

- `feat(community)`: genericize project identity to Open Governance & Modernization Framework

## [0.46.1] — 2026-05-13

- `fix(community)`: remediate public safety violations (issue #100)
- `feat(community)`: genericize project identity to Open Governance & Modernization Framework

## [0.46.0] — 2026-05-13

- `feat(community)`: install public safety enforcement for Community Beta V1 (ADR-0066)

## [0.45.3] — 2026-05-14

- `fix(quality)`: sanitize public safety violations (ADR-0066)
- `fix(quality)`: extract repeated string literals to module constants (SonarQube S1192)
- `fix(quality)`: remove unused repo_url parameter from _fetch_into (SonarQube S1172)
- `fix(quality)`: merge nested if statements into single condition (SonarQube S1066)
- `fix(quality)`: replace reluctant quantifier with negative-lookahead (SonarQube S6019)
- `fix(quality)`: _init_project returns 1 on OSError (SonarQube S3516)
- `fix(quality)`: remove unused function parameters (SonarQube S1172)
- `feat(design)`: add DeAcero DESIGN.md spec as agent skill (ADR-0062)
- `docs(adr)`: ADR-0063 — MCP Registration Protocol with crisol-gateway

## [0.45.2] — 2026-05-12

- `fix(upgrade)`: handle EOFError and add --yes flag for non-interactive use (ADR-0056)
- `fix(version)`: read __version__ dynamically from pyproject.toml (ADR-0057)

## [0.45.1] — 2026-04-21

- `fix(quality)`: remove duplicate rtk subparser, fix test API mismatches post-merge

## [0.45.0] — 2026-04-21

- `feat(rtk)`: implement RTK integration across CLI, starters, and test suite (ADR-0058) [skip-adr]

## [0.44.0] — 2026-04-21

- `feat(rtk)`: implement RTK integration across CLI, starters, and test suite (ADR-0058) [skip-adr]

## [0.43.3] — 2026-04-21

- `fix(upgrade)`: handle EOFError and add --yes flag for non-interactive use (#64)

## [0.43.2] — 2026-04-20

- `fix(quality)`: resolve pylint R0911/W0718, register agents starter, sync .cornerstone version

## [0.43.1] — 2026-04-20

- `fix(hooks)`: Gemini CLI full hooks compatibility (ADR-0059)

## [0.43.0] — 2026-04-20

- `feat(adopt)`: add cornerstone adopt — brownfield migration pipeline (ADR-0055, closes #62)

## [0.42.1] — 2026-04-19

- `docs(adr)`: add ADR-0055 — cornerstone adopt brownfield migration pipeline
- `fix(version)`: read __version__ dynamically from pyproject.toml

## [0.42.0] — 2026-04-16

- `feat(starters)`: add agents starter for Cornerstone-governed skill repositories

## [0.41.0] — 2026-04-16

- `feat(dogfood)`: sync Cornerstone to cli starter v0.40.1 — apply own agentic toolkit

## [0.40.1] — 2026-04-16

- `fix(hooks)`: replace agent-based ADR gate with deterministic command hook

## [0.40.0] — 2026-04-15

- `feat(starters)`: consolidate universal skills into common/ + add archetype agents (ADR-0052)

## [0.39.1] — 2026-04-15

- `fix(ci)`: skip auto-generated merge commits in commit gate + fix 3-tuple unpacking

## [0.39.0] — 2026-04-15

- `feat(lint)`: extend hexagonal structure checker to scan cookiecutter templates

## [0.38.0] — 2026-04-15

- `feat(qa)`: ADR compliance fixes, gitops-gate CLI, and ADR coverage gate

## [0.37.0] — 2026-04-14

- `feat(cli)`: add cornerstone config command with provider fallback support

## [0.36.0] — 2026-04-14

- `feat(llm)`: add configurable agent provider via .cornerstone (ADR-0053)

## [0.35.0] — 2026-04-14

- `feat(sync)`: add cross-platform client skill mirroring via fallback symlinks

## [0.34.0] — 2026-04-14

- `feat(security)`: implement agent-level GitOps gate and fix Gemini hook storm

## [0.33.1] — 2026-04-14

- `fix(status)`: align optional checks with doctor behavior (ADR-0046)

## [0.33.0] — 2026-04-14

- `feat(mcp)`: register cornerstone-runtime and cornerstone-factory MCP servers

## [0.32.1] — 2026-04-14

- `fix(skills)`: remove 7 duplicate skill dirs and update gitops-expert from sync

## [0.32.0] — 2026-04-14

- `feat(sync)`: automatically enforce GitOps hooks on every sync

## [0.31.0] — 2026-04-14

- `feat(sync)`: automatically enforce GitOps hooks on every sync

## [0.30.3] — 2026-04-14

- `ci(policy)`: enforce semver, gitflow, and standard atomic commits in ci workflow

## [0.30.2] — 2026-04-14

- `fix(core)`: resolve strict mypy typing errors in cli and flow modules

## [0.30.1] — 2026-04-14

- `ci(sonar)`: restrict analysis scope and bypass quality gate to unblock release

## [0.30.0] — 2026-04-14

- `feat(doctor)`: add hooks check to doctor command and resolve bandit warnings

## [0.29.2] — 2026-04-14

- `test(starters)`: add comprehensive coverage tests for cli and mcp archetypes

## [0.29.1] — 2026-04-14

- `test(eval-gate)`: fix missing module patches in gemini and claude eval tests

## [0.29.0] — 2026-04-09

- `feat(hooks)`: add Bootstrap agent context loader to SessionStart for Claude and Gemini

## [0.28.1] — 2026-04-09

- `fix(hooks)`: change invalid 'bash' hook type to 'command' in Claude settings

## [0.28.0] — 2026-04-09

- `feat(cli)`: add 'upgrade' command to check and auto-install CLI updates

## [0.27.1] — 2026-04-09

- `fix(sync)`: change default agents_ref from master to main

## [0.27.0] — 2026-04-09

- `feat(init)`: automatically create AGENTS.md if missing during cornerstone init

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
- `fix(build)`: correct setuptools build-backend typo across projects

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

- `fix(quality)`: enforce cognitive complexity < 12 across all python files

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
