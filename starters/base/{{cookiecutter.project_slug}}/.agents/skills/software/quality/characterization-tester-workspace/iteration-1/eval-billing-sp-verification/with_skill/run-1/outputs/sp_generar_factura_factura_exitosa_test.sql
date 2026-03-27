-- ============================================================
-- Characterization Test: sp_generar_factura
-- Feature:   generar_factura_pedido.feature
-- Scenario:  Factura generada exitosamente para pedido valido
-- Status:    hypothesis → pending_execution (SQUIT unavailable)
-- Generated: 2026-03-19
-- Database:  DEACERO_VENTAS
-- ============================================================
-- INSTRUCTIONS:
--   1. Run this script against DEACERO_VENTAS in a read-only session
--      (the ROLLBACK at the end prevents any permanent changes)
--   2. Copy the SELECT output and paste it back to the characterization agent
--   3. The agent will compare it against the hypothesis and classify the result
-- ============================================================

BEGIN TRAN

DECLARE @result TABLE (
    pedido_id       INT,
    monto           DECIMAL(18,2),
    impuesto        DECIMAL(18,2),
    estatus_factura VARCHAR(20)
)

INSERT INTO @result
    EXEC sp_generar_factura
        @pedido_id  = 10234,
        @cliente_id = 'C001'

-- Capture ground truth — copy this output for hypothesis comparison
SELECT * FROM @result

ROLLBACK

-- ============================================================
-- Expected output (from hypothesis):
--   monto           = 15420.50
--   impuesto        = 2467.28
--   estatus_factura = 'GENERADA'
--
-- Non-deterministic fields to MASK: (none identified)
-- ============================================================
