Feature: Cornerstone Status CLI Command
  As an operator or agent maintaining the Cornerstone infrastructure
  I want to run `cornerstone status`
  So that I can quickly verify the health of the observability service, github auth, sync cache, and environment variables.

  Scenario: All dependencies and services are healthy
    Given a valid `.env` file with telemetry and API keys configured
    And an active authenticated sessions in the `gh` CLI
    And the observability service at `$AGENTIC_TELEMETRY_URL` returns 200 OK
    And the `.agents/.last_sync` file is up to date
    When I run `cornerstone status`
    Then the exit code should be 0
    And the output should contain "✓ Observability Service"
    And the output should contain "✓ GitHub Auth"
    And the output should contain "✓ Agent Skills Sync"

  Scenario: Observability service is unreachable
    Given the observability service at `$AGENTIC_TELEMETRY_URL` is unreachable or returns 500
    When I run `cornerstone status`
    Then the exit code should be 1
    And the output should contain "✗ Observability Service"

  Scenario: JSON output for CI environments
    Given all checks are passing
    When I run `cornerstone status --json`
    Then the exit code should be 0
    And the output should be valid JSON containing a "status": "healthy" field

  Scenario: Agent skills sync cache is stale
    Given the `.agents/.last_sync` file is older than 24 hours
    When I run `cornerstone status`
    Then the exit code should be 1
    And the output should contain "✗ Agent Skills Sync"

  Scenario: Required environment variable is missing from .env
    Given the `.env` file is missing the `AGENTIC_TELEMETRY_URL` variable
    When I run `cornerstone status`
    Then the exit code should be 1
    And the output should contain "✗ Environment"
