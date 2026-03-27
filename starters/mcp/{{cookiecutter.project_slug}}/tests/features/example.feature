# status: pending_implementation
# generated_by: cornerstone-builder
# archetype: {{cookiecutter.archetype}}
# Replace this file with your verified .feature files from the characterization-tester.
# Or if this is a greenfield project, write features from the problem-intake brief.

Feature: Example tool
  As an agent using {{cookiecutter.project_name}}
  I want to call example_tool
  So that I can verify the MCP server is working

  Scenario: Basic call returns a result
    Given the MCP server is running
    When I call example_tool with input "hello"
    Then the result is not empty
