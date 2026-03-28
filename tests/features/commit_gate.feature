Feature: Atomic Commit Gate
  As a developer enforcing the one-feature-per-commit policy (ADR-0014)
  I want the commit gate to block non-conforming commit messages
  So that history remains bisect-safe and reviewable

  Scenario: Valid conventional commit passes
    Given a commit message "feat(auth): add JWT refresh endpoint"
    When I run the commit gate
    Then the gate should pass
    And the output should contain "PASS"

  Scenario: Valid fix commit passes
    Given a commit message "fix: correct off-by-one error in pagination"
    When I run the commit gate
    Then the gate should pass

  Scenario: Commit without conventional format fails
    Given a commit message "Added new feature without format"
    When I run the commit gate
    Then the gate should fail
    And the output should contain "FAIL"

  Scenario: Unknown commit type fails
    Given a commit message "hack: bypass security check"
    When I run the commit gate
    Then the gate should fail

  Scenario: Bundled concerns in body fail
    Given a commit message "feat: add feature\n\nfix: also resolved bug\n"
    When I run the commit gate
    Then the gate should fail
    And the output should contain "FAIL"

  Scenario: Bypass via [skip-atomic] in subject
    Given a commit message "chore: multi-concern scaffold [skip-atomic]"
    When I run the commit gate
    Then the gate should pass
    And the output should contain "WARN"

  Scenario: Skill commit type is valid (ADR-0021)
    Given a commit message "skill(commit): add atomic commit skill"
    When I run the commit gate
    Then the gate should pass
