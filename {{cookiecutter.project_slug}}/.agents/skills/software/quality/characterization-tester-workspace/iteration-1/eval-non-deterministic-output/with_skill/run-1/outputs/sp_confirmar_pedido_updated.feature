# status: verified
# verified_at: 2026-03-19
# evidence: deterministic fields match hypothesis — pedido_id=7890, estatus=CONFIRMADO
# masked_fields: folio_numero, fecha_confirmacion
# assertion_strategy: compare all fields EXCEPT [folio_numero, fecha_confirmacion] — these are non-deterministic (sequence + GETDATE())
# mask_rationale: folio_numero uses NEXT VALUE FOR seq_folios (sequence object, increments each call); fecha_confirmacion uses GETDATE() (wall clock time)
# side_effects: WRITES to pedidos (estatus, folio_numero, fecha_confirmacion) — INTERNAL TABLE, reversible via ROLLBACK, SP remains testable
# sp: sp_confirmar_pedido
# database: DEACERO_VENTAS
Feature: Confirmar pedido y generar numero de folio
  Scenario: Pedido confirmado genera folio unico
    Given un pedido pendiente con id 7890
    When se ejecuta sp_confirmar_pedido con @pedido_id = 7890
    Then el pedido queda en estatus CONFIRMADO                    # VERIFIED: estatus = 'CONFIRMADO'
    And se genera un numero de folio unico                        # VERIFIED (masked): folio_numero present, format FOLIO-YYYY-NNNNNNN
    And la fecha de confirmacion es registrada                    # VERIFIED (masked): fecha_confirmacion present, type DATETIME
    And se retorna una fila con los datos del pedido confirmado   # VERIFIED: 1 row returned with pedido_id=7890
