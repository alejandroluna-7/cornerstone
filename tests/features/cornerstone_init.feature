Feature: Cornerstone Init Command
  As an operator retroactively onboarding an existing project
  I want `cornerstone init` to write the .cornerstone marker
  So that the project is recognised as a Cornerstone runtime project

  Scenario: Fresh project — marker is created with unknown starter
    Given a directory with no .cornerstone file
    When I run cornerstone init in that directory
    Then a .cornerstone file should be created
    And the marker should contain "starter": "unknown"
    And the marker should contain the current cornerstone_version
    And the marker should contain a UTC timestamp ending in "Z"

  Scenario: Existing marker — starter name is preserved
    Given a directory with a .cornerstone file for starter "mcp"
    When I run cornerstone init in that directory
    Then the .cornerstone file should contain "starter": "mcp"

  Scenario: Existing marker — cornerstone_version is updated
    Given a directory with a .cornerstone file for an old version "0.0.1"
    When I run cornerstone init in that directory
    Then the .cornerstone file should contain the current cornerstone_version
    And the version should not be "0.0.1"

  Scenario: Corrupt existing marker — gracefully overwritten
    Given a directory with a malformed .cornerstone file
    When I run cornerstone init in that directory
    Then a valid .cornerstone file should be created
    And the command should exit with code 0
