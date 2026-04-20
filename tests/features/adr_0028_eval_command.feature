# ADR: 0028
Feature: Cornerstone Eval Command
  As a developer validating swarm agents
  I want to run `cornerstone eval` against a legacy sandbox
  So that I can verify agents can correctly port and test a polyglot codebase

  Scenario: Dry-run mode prints swarm command without executing
    Given a legacy app sandbox exists at "tests/fixtures/legacy_app"
    When I run "cornerstone eval --dry-run"
    Then the exit code should be 0
    And the output should contain "Dry-run"
    And no swarm process should have been started

  Scenario: Eval command is registered in the CLI
    When I run "cornerstone --help"
    Then the output should contain "eval"

  Scenario: Model override is respected
    Given the .cornerstone file sets agent_provider to "gemini"
    When I run "cornerstone eval --dry-run --model gemini-2.0-flash"
    Then the output should contain "gemini-2.0-flash"
