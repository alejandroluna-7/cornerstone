# ADR: 0047
Feature: Agent GitOps Gate
  As a repository guardian
  I want all agent Bash tool calls to be intercepted by the GitOps gate
  So that forbidden git operations are blocked or warned before execution

  Scenario: Direct push to protected branch is blocked
    Given a Bash command "git push origin main"
    When the GitOps gate evaluates the command
    Then the result should be "deny" with a GITOPS-001 block reason
    And the event should be logged to .gitops-gate.log

  Scenario: Safe git status passes without warning
    Given a Bash command "git status"
    When the GitOps gate evaluates the command
    Then the result should be "allow" with no warning

  Scenario: Bypass token suppresses warning but still logs
    Given a Bash command "git push origin main [skip-gitops]"
    When the GitOps gate evaluates the command
    Then the result should be "allow" with no warning
    And a BYPASS event should be logged to .gitops-gate.log

  Scenario: cornerstone gitops-gate is a registered CLI command
    When I run "cornerstone --help"
    Then the output should contain "gitops-gate"

  Scenario: Raw git merge is warned
    Given a Bash command "git merge feature/foo"
    When the GitOps gate evaluates the command
    Then the result should be "allow" with a GITOPS-002 warning
