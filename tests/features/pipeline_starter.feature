# status: accepted
# adr: ADR-0040
# generated_by: cookiecutter-creator skill (ADR-0041)

Feature: Pipeline starter generates a valid Kedro + MCP project
  As a developer starting a data pipeline project at DeAcero
  I want `cornerstone new --starter pipeline` to scaffold a complete project
  So that I have Kedro, MCP, ADR-first, BDD-first, and observability from day one

  Background:
    Given the cornerstone CLI is installed
    And the pipeline starter exists in starters.yml

  # ── Structure ──────────────────────────────────────────────────────────────

  Scenario: Generated project has the mandatory CORNERSTONE files
    When I run "cornerstone new --starter pipeline" with default options
    Then the output directory contains "AGENTS.md"
    And the output directory contains "CLAUDE.md"
    And the output directory contains ".cornerstone"
    And the output directory contains "pyproject.toml"
    And the output directory contains ".pre-commit-config.yaml"
    And the output directory contains "sonar-project.properties"
    And the output directory contains ".github/workflows/ci.yml"

  Scenario: Generated project has the Kedro directory structure
    When I run "cornerstone new --starter pipeline" with default options
    Then the output directory contains "conf/base/catalog.yml"
    And the output directory contains "conf/base/parameters.yml"
    And the output directory contains "conf/base/logging.yml"
    And the output directory contains "src/<package_name>/pipeline_registry.py"
    And the output directory contains "src/<package_name>/nodes/__init__.py"
    And the output directory contains "src/<package_name>/pipelines/__init__.py"

  Scenario: Generated project has the MCP adapter layer
    When I run "cornerstone new --starter pipeline" with default options
    Then the output directory contains "src/<package_name>/adapters/inbound/mcp.py"
    And the output directory contains "src/<package_name>/adapters/outbound/runner.py"
    And the output directory contains "src/<package_name>/adapters/outbound/catalog.py"
    And the output directory contains "src/<package_name>/ports/interfaces.py"
    And the output directory contains "src/<package_name>/server.py"

  Scenario: Generated project has BDD test infrastructure
    When I run "cornerstone new --starter pipeline" with default options
    Then the output directory contains "tests/features/example_pipeline.feature"
    And the output directory contains "tests/step_defs/test_example_pipeline.py"
    And the output directory contains "tests/unit/__init__.py"
    And the output directory contains "tests/integration/__init__.py"

  Scenario: Generated project has the TDD+BDD quality skills
    When I run "cornerstone new --starter pipeline" with default options
    Then the output directory contains ".agents/skills/software/quality/tech-lead/SKILL.md"
    And the output directory contains ".agents/skills/software/quality/bdd-writer/SKILL.md"
    And the output directory contains ".agents/skills/software/quality/tdd-developer/SKILL.md"
    And the output directory contains ".agents/skills/software/quality/code-reviewer/SKILL.md"
    And the output directory contains ".agents/skills/software/quality/qa-validator/SKILL.md"

  # ── Correctness ────────────────────────────────────────────────────────────

  Scenario: Generated project installs without errors
    When I run "cornerstone new --starter pipeline" with default options
    And I run "pip install -e '.[dev]'" in the output directory
    Then the install exits with code 0

  Scenario: Generated project passes ruff linting
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    And I run "ruff check src/" in the output directory
    Then ruff exits with code 0

  Scenario: Generated project passes import-linter contracts
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    And I run "lint-imports" in the output directory
    Then lint-imports exits with code 0
    And the output contains "All contracts are kept"

  Scenario: Generated project has no circular node imports
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    Then "src/<package_name>/nodes" does not import from "src/<package_name>/adapters"
    And "src/<package_name>/pipelines" does not import from "src/<package_name>/adapters"

  Scenario: Generated project runs its example BDD tests
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    And I run "pytest tests/ -v" in the output directory
    Then pytest exits with code 0
    And the output contains "passed"

  # ── MCP behavior ───────────────────────────────────────────────────────────

  Scenario: MCP server starts and responds to list_pipelines
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    And I start the MCP server
    When an agent calls "list_pipelines"
    Then the result contains "example" pipeline
    And the result is a valid JSON object

  Scenario: MCP server exposes describe_pipeline for the example pipeline
    When I run "cornerstone new --starter pipeline" with default options
    And I install the project
    And I start the MCP server
    When an agent calls "describe_pipeline" with name "example"
    Then the result contains "nodes"
    And the result contains "inputs"
    And the result contains "outputs"

  # ── ADR + quality gates ────────────────────────────────────────────────────

  Scenario: Generated project ships with ADR-0001 documenting the architecture choice
    When I run "cornerstone new --starter pipeline" with default options
    Then "docs/adr/ADR-0001-pipeline-architecture.md" exists
    And "docs/adr/index.md" contains "ADR-0001"

  Scenario: ADR gate blocks pipeline changes without an ADR
    When I run "cornerstone new --starter pipeline" with default options
    And I modify a file in "src/<package_name>/pipelines/"
    And no new ADR file is in the commit
    When I run the ADR gate
    Then the gate should fail
    And the output contains "ADR-GATE FAILED"

  Scenario: Starter registers correctly in starters.yml
    Given the pipeline starter exists in starters.yml
    When I run "cornerstone new --no-input --starter pipeline"
    Then no error is raised
    And the output contains the project slug directory
