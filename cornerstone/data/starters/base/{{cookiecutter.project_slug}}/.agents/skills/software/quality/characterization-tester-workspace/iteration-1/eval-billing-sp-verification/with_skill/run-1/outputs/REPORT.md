# Characterization Test Report
Generated: 2026-03-19
Database: DEACERO_VENTAS
SP: sp_generar_factura

## Summary

| Status | Count |
|---|---|
| VERIFIED | 0 |
| CONFLICT | 0 |
| UNTESTABLE | 0 |
| PENDING_EXECUTION | 2 |

## Pending Execution (SQUIT Unavailable)

SQUIT MCP was not available. 2 characterization scripts have been generated.

**To complete verification, run these scripts against `DEACERO_VENTAS` and paste the SELECT output back:**

1. `sp_generar_factura_factura_exitosa_test.sql` — tests happy path (pedido_id=10234, cliente_id='C001')
2. `sp_generar_factura_pedido_no_existe_test.sql` — tests not-found case (pedido_id=99999)

Both scripts use `BEGIN TRAN ... ROLLBACK` — safe to run against production.

## Triage Notes

- `sp_generar_factura` READS: pedidos, pedido_lineas — deterministic, no external dependencies
- WRITES: none (read-only SP) — no side effect risk
- Both scenarios are testable once execution output is available
- No non-deterministic fields identified
