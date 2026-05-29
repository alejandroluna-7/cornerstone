Feature: Lodge Register Command
  As a developer managing a Cornerstone project
  I want `cornerstone register` to register my project in Lodge
  So that it appears in the platform ecosystem dashboard

  Scenario: Successful registration — new project
    Given a Cornerstone project at a temp directory with starter "api"
    And a Lodge server is configured with a valid token
    And the project directory is named "my-service"
    When I run cornerstone register
    Then the command should exit with code 0
    And the output should contain "Registered: my-service"

  Scenario: Already registered — idempotent re-run
    Given a Cornerstone project at a temp directory with starter "api"
    And a Lodge server is configured with a valid token
    And the project directory is named "my-service"
    And the Lodge server returns 200 for already-registered projects
    When I run cornerstone register
    Then the command should exit with code 0
    And the output should contain "Already registered: my-service"

  Scenario: Not authenticated — no credentials file
    Given a Cornerstone project at a temp directory with starter "api"
    And no Lodge credentials are saved
    When I run cornerstone register
    Then the command should exit with code 1
    And the output should contain "cornerstone login"

  Scenario: Lodge server error
    Given a Cornerstone project at a temp directory with starter "api"
    And a Lodge server is configured with a valid token
    And the project directory is named "my-service"
    And the Lodge server returns 422 for the registration request
    When I run cornerstone register
    Then the command should exit with code 1
    And the output should contain "422"

  Scenario: Explicit slug override
    Given a Cornerstone project at a temp directory with starter "mcp"
    And a Lodge server is configured with a valid token
    And the project directory is named "my-service"
    When I run cornerstone register with slug "custom-slug"
    Then the command should exit with code 0
    And the payload slug should be "custom-slug"

  Scenario: Explicit github_repo override
    Given a Cornerstone project at a temp directory with starter "api"
    And a Lodge server is configured with a valid token
    And the project directory is named "my-service"
    When I run cornerstone register with github_repo "org/override-repo"
    Then the command should exit with code 0
    And the payload github_repo should be "org/override-repo"
