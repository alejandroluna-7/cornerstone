# status: accepted
# adr: ADR-0001
# Tests USAGE (given catalog inputs → expected outputs), not implementation.

Feature: Example pipeline transforms raw data correctly
  As a data engineer using {{cookiecutter.project_name}}
  I want the example pipeline to filter and enrich raw data
  So that downstream consumers receive clean, identified records

  Background:
    Given a raw dataset with columns "name", "active", "value"
    And the parameters active_column is "active" and id_prefix is "rec"

  Scenario: Active rows are kept and inactive rows are removed
    Given the raw dataset contains 3 active rows and 2 inactive rows
    When the example pipeline runs
    Then processed_data contains exactly 3 rows
    And no row in processed_data has active equal to false

  Scenario: Every output row has a stable row_id
    Given the raw dataset contains 3 active rows and 2 inactive rows
    When the example pipeline runs
    Then every row in processed_data has a row_id column
    And row_ids are "rec_0", "rec_1", "rec_2"

  Scenario: Empty input produces empty output without error
    Given the raw dataset contains 0 rows
    When the example pipeline runs
    Then processed_data contains exactly 0 rows
    And the pipeline run status is "ok"

  Scenario: Pipeline DAG has the correct nodes
    When I inspect the example pipeline structure
    Then it contains nodes "filter_active_node" and "add_row_id_node"
    And "filter_active_node" produces "filtered_data"
    And "add_row_id_node" consumes "filtered_data"

Feature: MCP server exposes pipeline operations
  As an AI agent using {{cookiecutter.project_name}}
  I want to call MCP tools to introspect and run pipelines
  So that I can orchestrate data transformations without knowing Kedro internals

  Scenario: list_pipelines returns all registered pipelines
    Given the MCP server is running
    When an agent calls list_pipelines
    Then the result contains "example" and "__default__"
    And each entry has a "node_count" field

  Scenario: describe_pipeline returns correct structure for example pipeline
    Given the MCP server is running
    When an agent calls describe_pipeline with name "example"
    Then the result contains "nodes", "inputs", "outputs"
    And "nodes" includes "filter_active_node"
    And "inputs" includes "raw_data"
    And "outputs" includes "processed_data"

  Scenario: describe_pipeline returns error for unknown pipeline
    Given the MCP server is running
    When an agent calls describe_pipeline with name "nonexistent"
    Then the result contains "error"
    And the result contains "available"

  Scenario: visualize_dag returns a Mermaid diagram
    Given the MCP server is running
    When an agent calls visualize_dag with name "example"
    Then the result contains "mermaid"
    And the mermaid value starts with "graph LR"
    And the mermaid value contains "filter_active_node"
