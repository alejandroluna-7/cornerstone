# Characterization Test Report
Generated: 2026-03-19
Database: DEACERO_VENTAS
SP: sp_confirmar_pedido

## Summary

| Status | Count |
|---|---|
| VERIFIED | 1 |
| CONFLICT | 0 |
| UNTESTABLE | 0 |
| PENDING_EXECUTION | 0 |

## Verified Behaviors (Safe to Port)

### VERIFIED: sp_confirmar_pedido — Scenario: Pedido confirmado genera folio unico

Deterministic fields confirmed:
- `pedido_id = 7890` — matches
- `estatus = 'CONFIRMADO'` — matches

Non-deterministic fields masked (present but not asserted on exact value):
- `folio_numero` — format FOLIO-YYYY-NNNNNNN confirmed, exact value masked (uses sequence)
- `fecha_confirmacion` — not null confirmed, exact timestamp masked (uses GETDATE())

**Side effect analysis**: SP writes to `pedidos` table. This is an internal table with no external dependencies. All changes are covered by `BEGIN TRAN ... ROLLBACK`. SP is safely testable.

## Notes for cornerstone-builder

- Port must preserve the sequence `seq_folios` or equivalent (auto-increment folio generation)
- Port must record `fecha_confirmacion = NOW()` equivalent
- The deterministic assertion set (pedido_id, estatus) is sufficient for regression testing
- The folio format `FOLIO-YYYY-NNNNNNN` should be validated structurally, not by exact value
