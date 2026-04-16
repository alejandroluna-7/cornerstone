# ADR: 0050
Feature: Policy Gate Parity Across Starter Templates
  As a platform engineer
  I want every starter's CI pipeline to enforce all four policy gates
  So that no project can bypass governance regardless of which starter was used

  Scenario: Base starter CI has all four gates
    Given the file "cornerstone/data/starters/base/{{cookiecutter.project_slug}}/.github/workflows/ci.yml"
    When I parse the CI jobs
    Then the jobs should include "adr-gate"
    And the jobs should include "gitflow-gate"
    And the jobs should include "semver-gate"
    And the jobs should include "commit-gate"

  Scenario: Pipeline starter CI has all four gates
    Given the file "cornerstone/data/starters/pipeline/{{cookiecutter.project_slug}}/.github/workflows/ci.yml"
    When I parse the CI jobs
    Then the jobs should include "adr-gate"
    And the jobs should include "gitflow-gate"
    And the jobs should include "semver-gate"
    And the jobs should include "commit-gate"

  Scenario: Archaeology starter CI has at minimum the adr-gate
    Given the file "cornerstone/data/starters/archaeology/{{cookiecutter.project_slug}}/.github/workflows/ci.yml"
    When I parse the CI jobs
    Then the jobs should include "adr-gate"
