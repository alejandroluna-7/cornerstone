# status: verified
# adapter: mcp-only
# verified_at: 2026-03-20
# evidence: designed from ADR-0010 tool contracts

Feature: Graph dependency queries
  As an agent performing legacy SQL Server archaeology
  I want to query the pre-computed dependency graph
  So that I can understand call chains and side effects without running graph_builder locally

  Background:
    Given the graph store contains database "FACTURACION"

  Scenario: Get callers of a stored procedure
    When I call get_callers for "sp_generar_factura" in "FACTURACION"
    Then the result contains a list of caller SP names
    And the result includes a count

  Scenario: Get entry points for a database
    When I call get_entry_points for "FACTURACION"
    Then the result contains SPs with no callers
    And each entry point has no incoming CALLS edge

  Scenario: Classify SP side effects as TESTABLE
    Given "sp_calcular_impuesto" only writes to internal tables
    When I call get_side_effects for "sp_calcular_impuesto" in "FACTURACION"
    Then the classification is "TESTABLE"
    And the recommendation mentions "BEGIN TRAN"

  Scenario: Classify SP side effects as UNTESTABLE
    Given "sp_enviar_notificacion" writes to "email_queue"
    When I call get_side_effects for "sp_enviar_notificacion" in "FACTURACION"
    Then the classification is "UNTESTABLE"
    And the external_writes list includes "email_queue"

  Scenario: List available databases
    When I call list_databases with no filter
    Then the result includes "FACTURACION"
    And the result includes the store path

  Scenario: Missing database returns clear error
    When I call get_callers for "sp_any" in "NONEXISTENT_DB"
    Then a FileNotFoundError is raised
    And the error message mentions "graph_builder"
