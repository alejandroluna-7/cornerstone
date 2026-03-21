-- ============================================================
-- Characterization Test: sp_generar_factura
-- Feature:   generar_factura_pedido.feature
-- Scenario:  Error cuando pedido no existe
-- Status:    hypothesis → pending_execution (SQUIT unavailable)
-- Generated: 2026-03-19
-- Database:  DEACERO_VENTAS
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
        @pedido_id  = 99999,
        @cliente_id = 'C001'

-- Capture ground truth — expect empty result set per hypothesis
SELECT * FROM @result

-- Also check if an error was logged (per hypothesis)
SELECT TOP 5 mensaje, fecha_error
FROM log_errores
WHERE sp_origen = 'sp_generar_factura'
ORDER BY fecha_error DESC

ROLLBACK

-- ============================================================
-- Expected output (from hypothesis):
--   Result set: empty (0 rows)
--   log_errores: 1 new entry with sp_origen = 'sp_generar_factura'
--
-- Note: log_errores write is reversible via ROLLBACK
-- ============================================================
