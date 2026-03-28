# status: pending_execution
# pending_reason: SQUIT MCP unavailable — scripts generated, awaiting manual execution
# scripts_generated:
#   - characterization_tests/sp_generar_factura/sp_generar_factura_factura_exitosa_test.sql
#   - characterization_tests/sp_generar_factura/sp_generar_factura_pedido_no_existe_test.sql
# run_against: DEACERO_VENTAS
# inferred_from: sp_generar_factura source code analysis by software-archeologist
# sp: sp_generar_factura
# database: DEACERO_VENTAS
Feature: Generar factura de pedido
  As a billing system
  I want to generate an invoice for a sales order
  So that the client can be charged correctly

  # status: pending_execution
  Scenario: Factura generada exitosamente para pedido valido
    Given un pedido con id 10234 asignado al cliente C001
    And el pedido tiene 3 lineas de productos
    When se ejecuta sp_generar_factura con @pedido_id = 10234 y @cliente_id = 'C001'
    Then se retorna una fila con monto = 15420.50
    And el campo impuesto = 2467.28
    And el campo estatus_factura = 'GENERADA'

  # status: pending_execution
  Scenario: Error cuando pedido no existe
    Given un pedido_id que no existe en la base de datos
    When se ejecuta sp_generar_factura con @pedido_id = 99999 y @cliente_id = 'C001'
    Then el resultado es un conjunto vacio
    And se registra un mensaje de error en log_errores
