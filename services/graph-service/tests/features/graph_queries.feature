# status: verified
# adapter: mcp-only
# verified_at: 2026-03-20
# @adapter:mcp @layer:query

Feature: Graph dependency queries
  As an agent performing legacy SQL Server archaeology
  I want to query the pre-computed dependency graph
  So that I understand call chains and side effects without running graph_builder locally

  Background:
    # @params: db_name:str="FACTURACION"
    Given the graph store contains a built graph for "FACTURACION"

  Scenario: Get callers of a stored procedure
    # @tool: get_callers
    # @params: db_name:str, sp_name:str
    When I call get_callers for sp "sp_generar_factura" in "FACTURACION"
    Then the result contains a callers list
    And the result contains a count field

  Scenario: Get callees of a stored procedure
    # @tool: get_callees
    # @params: db_name:str, sp_name:str
    When I call get_callees for sp "sp_generar_factura" in "FACTURACION"
    Then the result contains a callees list
    And the result contains a count field

  Scenario: Get tables read by a stored procedure
    # @tool: get_reads
    # @params: db_name:str, sp_name:str
    When I call get_reads for sp "sp_generar_factura" in "FACTURACION"
    Then the result contains a reads list
    And each entry has a table field

  Scenario: Get tables written by a stored procedure
    # @tool: get_writes
    # @params: db_name:str, sp_name:str
    When I call get_writes for sp "sp_generar_factura" in "FACTURACION"
    Then the result contains a writes list
    And each entry has table and operation fields

  Scenario: Classify side effects as TESTABLE for a safe SP
    # @tool: get_side_effects
    # @params: db_name:str, sp_name:str
    Given "sp_calcular_impuesto" only writes to internal tables in "FACTURACION"
    When I call get_side_effects for sp "sp_calcular_impuesto" in "FACTURACION"
    Then the classification is "TESTABLE"
    And the recommendation mentions "BEGIN TRAN"

  Scenario: Classify side effects as UNTESTABLE for an SP with external writes
    # @tool: get_side_effects
    # @params: db_name:str, sp_name:str
    Given "sp_enviar_notificacion" writes to "email_queue" in "FACTURACION"
    When I call get_side_effects for sp "sp_enviar_notificacion" in "FACTURACION"
    Then the classification is "UNTESTABLE"
    And the external_writes list includes "email_queue"

  Scenario: Get entry points for a database
    # @tool: get_entry_points
    # @params: db_name:str
    When I call get_entry_points for "FACTURACION"
    Then the result contains an entry_points list
    And none of the entry points appear as a callee in the graph

  Scenario: Get linked server references
    # @tool: get_cross_server_refs
    # @params: db_name:str, sp_name:str
    When I call get_cross_server_refs for sp "sp_generar_factura" in "FACTURACION"
    Then the result contains a cross_server_refs list
    And the result contains a count field

  Scenario: List all available databases
    # @tool: list_databases
    # @params: query:str=""
    When I call list_databases with no filter
    Then the result contains a databases list
    And "FACTURACION" is in the databases list

  Scenario: Query for non-existent database raises a clear error
    # @tool: get_callers
    # @params: db_name:str, sp_name:str
    When I call get_callers for sp "sp_any" in "NONEXISTENT_DB"
    Then a FileNotFoundError is raised
    And the error message mentions "graph_builder"
