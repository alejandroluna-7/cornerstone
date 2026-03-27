-- ============================================================
-- Characterization Test: sp_confirmar_pedido
-- Feature:   confirmar_pedido_folio.feature
-- Scenario:  Pedido confirmado genera folio unico
-- Status:    VERIFIED (with masking for non-deterministic fields)
-- Generated: 2026-03-19
-- Database:  DEACERO_VENTAS
-- ============================================================
-- NON-DETERMINISTIC FIELDS (masked in assertions):
--   folio_numero      → uses NEXT VALUE FOR seq_folios (increments each call)
--   fecha_confirmacion → uses GETDATE() (wall-clock time)
--
-- ASSERTION STRATEGY:
--   ASSERT pedido_id = 7890
--   ASSERT estatus   = 'CONFIRMADO'
--   ASSERT folio_numero IS NOT NULL AND folio_numero LIKE 'FOLIO-[0-9][0-9][0-9][0-9]-%'
--   ASSERT fecha_confirmacion IS NOT NULL
--   IGNORE exact values of: folio_numero, fecha_confirmacion
-- ============================================================

BEGIN TRAN

DECLARE @result TABLE (
    pedido_id          INT,
    folio_numero       VARCHAR(30),
    fecha_confirmacion DATETIME,
    estatus            VARCHAR(20)
)

INSERT INTO @result
    EXEC sp_confirmar_pedido
        @pedido_id = 7890

-- Capture full output (including non-deterministic fields for documentation)
SELECT * FROM @result

-- Structural assertions (run these to validate)
SELECT
    CASE WHEN pedido_id = 7890 THEN 'PASS' ELSE 'FAIL' END AS assert_pedido_id,
    CASE WHEN estatus = 'CONFIRMADO' THEN 'PASS' ELSE 'FAIL' END AS assert_estatus,
    CASE WHEN folio_numero IS NOT NULL THEN 'PASS' ELSE 'FAIL' END AS assert_folio_not_null,
    CASE WHEN folio_numero LIKE 'FOLIO-[0-9][0-9][0-9][0-9]-%' THEN 'PASS' ELSE 'FAIL' END AS assert_folio_format,
    CASE WHEN fecha_confirmacion IS NOT NULL THEN 'PASS' ELSE 'FAIL' END AS assert_fecha_not_null
FROM @result

ROLLBACK

-- ============================================================
-- Side effect note:
-- sp_confirmar_pedido WRITES to pedidos (estatus, folio_numero, fecha_confirmacion)
-- This is an INTERNAL table — all changes are reversed by ROLLBACK above.
-- This SP is TESTABLE despite having writes.
-- ============================================================
