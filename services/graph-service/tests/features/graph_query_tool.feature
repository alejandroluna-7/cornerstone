# status: verified
# adapter: mcp-only
# verified_at: 2026-05-13
# @adapter:mcp @layer:query @adr:ADR-0003

Feature: Ad-hoc SQL queries over the dependency graph
  As an agent performing legacy SQL Server archaeology
  I want to run arbitrary SQL queries over the pre-computed dependency graph
  So that I can explore relationships not covered by the specific query tools

  Background:
    # @params: db_name:str="FACTURACION"
    Given the graph store contains a built graph for "FACTURACION"

  Scenario: Query all nodes in the graph
    # @tool: query_graph
    # @params: db_name:str, sql:str
    When I run query_graph on "FACTURACION" with sql "SELECT id FROM nodes"
    Then the query result contains a rows list
    And the query result contains a row_count field

  Scenario: Query edges filtered by type
    # @tool: query_graph
    # @params: db_name:str, sql:str
    When I run query_graph on "FACTURACION" with sql "SELECT from_node, to_node FROM edges WHERE type = 'CALLS'"
    Then the query result contains a rows list
    And the query result contains a row_count field

  Scenario: Aggregate query returns grouped results
    # @tool: query_graph
    # @params: db_name:str, sql:str
    When I run query_graph on "FACTURACION" with sql "SELECT type, COUNT(*) as cnt FROM edges GROUP BY type ORDER BY cnt DESC"
    Then the query result contains a rows list
    And the query result contains a row_count field

  Scenario: Non-SELECT query is rejected
    # @tool: query_graph
    # @params: db_name:str, sql:str
    When I run query_graph on "FACTURACION" with sql "DELETE FROM nodes"
    Then a ValueError is raised for the query

  Scenario: Query against missing database raises a clear error
    # @tool: query_graph
    # @params: db_name:str, sql:str
    When I run query_graph on "NONEXISTENT_DB" with sql "SELECT id FROM nodes"
    Then a FileNotFoundError is raised
