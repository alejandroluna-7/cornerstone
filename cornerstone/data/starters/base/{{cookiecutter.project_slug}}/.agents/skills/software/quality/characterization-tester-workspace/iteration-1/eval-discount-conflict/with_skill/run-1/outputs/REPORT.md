# Characterization Test Report
Generated: 2026-03-19
Database: DEACERO_VENTAS
SP: sp_aplicar_descuento

## Summary

| Status | Count |
|---|---|
| VERIFIED | 0 |
| CONFLICT | 1 |
| UNTESTABLE | 0 |
| PENDING_EXECUTION | 0 |

## Conflicts (Action Required)

### CONFLICT: sp_aplicar_descuento — Scenario: Descuento VIP aplicado correctamente

| Field | Hypothesis | Reality | Delta |
|---|---|---|---|
| descuento | 1500.00 | 1200.00 | -300.00 |
| monto_final | 8500.00 | 8800.00 | +300.00 |
| tipo_descuento | VIP_15PCT | VIP_12PCT | rate 15% → 12% |

**Root cause**: The software-archeologist inferred a 15% VIP discount, but the actual `categorias_cliente` table has `porcentaje_descuento = 0.12` for client C001. The SP is purely data-driven — the discount rate is not hardcoded in the procedure.

**Business impact**: Critical. The cornerstone-builder must not hardcode any discount rate. The port must preserve the `categorias_cliente` lookup, and characterization tests must be re-run with production data for each client category to capture the real rate matrix.

**Recommendation**:
1. Query `SELECT cliente_id, porcentaje_descuento FROM categorias_cliente` to document all actual discount rates
2. Update the feature file to reflect the real 12% rate for C001
3. Add scenario variants for each distinct discount category found

## Action Required Before Porting

- [ ] Run `SELECT * FROM categorias_cliente ORDER BY porcentaje_descuento DESC` to document all discount tiers
- [ ] Update `cornerstone-builder` spec to use data-driven discount rates (not hardcoded 15%)
- [ ] Notify business analyst: the hypothesis documentation was incorrect — real VIP rate for C001 is 12%, not 15%
