Feature: ADR-First Gate
  As a developer or CI system enforcing the ADR-first mandate
  I want the ADR gate to block library changes that lack an accompanying ADR
  So that every architectural change is documented before it lands

  Scenario: No library files changed — gate is open
    Given no guarded files were changed
    When I run the ADR gate
    Then the gate should pass
    And the output should contain "No library source files were changed"

  Scenario: Library file changed with a new ADR — gate is open
    Given a guarded library file "services/auth/module.py" was changed
    And a new ADR "docs/adr/ADR-0042-new-decision.md" is included in the commit
    When I run the ADR gate
    Then the gate should pass
    And the output should contain "accompanied by a new ADR"

  Scenario: Library file changed without an ADR — gate is closed
    Given a guarded library file "services/auth/module.py" was changed
    And no new ADR file is included in the commit
    When I run the ADR gate
    Then the gate should fail
    And the output should contain "ADR-GATE FAILED"

  Scenario: Bypass via skip flag
    Given a guarded library file "services/auth/module.py" was changed
    And the --skip-adr flag is set
    When I run the ADR gate
    Then the gate should pass
    And the output should contain "WARN"

  Scenario: Bypass via [skip-adr] token in commit message
    Given a guarded library file "services/auth/module.py" was changed
    And the commit message contains "[skip-adr]"
    When I run the ADR gate
    Then the gate should pass
    And the output should contain "WARN"

  Scenario: Excluded tool files are not guarded
    Given only "tools/check_adr_gate.py" was changed
    And no new ADR file is included in the commit
    When I run the ADR gate
    Then the gate should pass

  Scenario: Path traversal sequences are rejected safely
    Given a changed file path contains ".." traversal sequences
    When I run the ADR gate
    Then the gate should pass
