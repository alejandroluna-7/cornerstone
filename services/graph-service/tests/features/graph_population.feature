# status: verified
# adapter: mcp-only
# verified_at: 2026-03-20
# @adapter:mcp @layer:population

Feature: Graph store population
  As a DeAcero infrastructure engineer
  I want to build and persist dependency graphs from SQL Server source files
  So that all agents can query them without running graph_builder locally on every project

  Scenario: Build graph for a database for the first time
    # @tool: build_graph
    # @params: db_name:str, source_path:str
    Given SQL source files exist at a valid source path for database "FACTURACION"
    When I call build_graph for "FACTURACION" with that source path
    Then the graph is persisted to the store under "FACTURACION"
    And the result contains status "built"
    And the result contains a node_count greater than 0

  Scenario: Rebuild an existing graph after source changes
    # @tool: rebuild_graph
    # @params: db_name:str, source_path:str
    Given a graph already exists for "FACTURACION"
    When I call rebuild_graph for "FACTURACION" with a new source path
    Then the previous graph is replaced
    And the result contains status "rebuilt"

  Scenario: Get build status for a ready database
    # @tool: get_build_status
    # @params: db_name:str
    Given a graph was previously built for "FACTURACION"
    When I call get_build_status for "FACTURACION"
    Then the result contains status "ready"
    And the result contains a built_at timestamp
    And the result contains a node_count

  Scenario: Get build status for a database that has never been built
    # @tool: get_build_status
    # @params: db_name:str
    When I call get_build_status for "UNBUILT_DB"
    Then the result contains status "not_built"
    And the result does not contain a built_at timestamp
