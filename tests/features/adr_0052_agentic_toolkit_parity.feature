# ADR: 0052
Feature: Agentic Toolkit Parity Across All Starter Templates
  As a platform engineer
  I want every generated project to ship with the complete agentic toolkit
  So that AI agents can operate consistently regardless of which starter was chosen

  Scenario: Base starter ships complete toolkit
    Given the starter "base"
    When the project is scaffolded
    Then the project should contain ".claude/settings.json"
    And the project should contain ".gemini/settings.json"
    And the project should contain "AGENTS.md"
    And the project should contain ".swarm/LEDGER.md"
    And the project should contain ".swarm/claude.inbox"
    And the project should contain ".swarm/gemini.inbox"
    And the project should contain ".swarm/notify.sh"
    And the project should contain "sonar-project.properties"

  Scenario: Archaeology starter ships complete toolkit
    Given the starter "archaeology"
    When the project is scaffolded
    Then the project should contain ".claude/settings.json"
    And the project should contain ".gemini/settings.json"
    And the project should contain "AGENTS.md"
    And the project should contain ".swarm/LEDGER.md"
    And the project should contain "sonar-project.properties"
