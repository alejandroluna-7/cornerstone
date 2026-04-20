# ADR: 0048
Feature: Gemini Hook Storm Prevention
  As a repository maintainer
  I want Gemini's BeforeTool[*] bootstrap hook removed from all starter templates
  So that venv setup does not fire on every single tool call

  Scenario: Base starter Gemini settings has no BeforeTool wildcard hook
    Given the file "cornerstone/data/starters/base/{{cookiecutter.project_slug}}/.gemini/settings.json"
    When I parse the hooks section
    Then the "BeforeTool" key should not contain a hook with matcher "*"
    And the SessionStart hook should contain the venv bootstrap command

  Scenario: All starter Gemini settings files comply
    Given the starters "base", "api", "cli", "mcp", "pipeline", "archaeology"
    When I check each starter's .gemini/settings.json
    Then none should have a BeforeTool hook with matcher "*"
