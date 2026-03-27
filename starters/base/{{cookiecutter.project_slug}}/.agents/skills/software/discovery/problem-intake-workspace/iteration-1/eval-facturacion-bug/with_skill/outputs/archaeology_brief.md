# Archaeology Brief: Incorrect Invoice Amounts in Order Billing Process

**Date:** 2026-03-19
**Intent:** bug
**Requested by:** "necesito entender cómo funciona el proceso de facturación de pedidos. los clientes se quejan de que a veces les llegan facturas con montos incorrectos pero no sabemos por qué."

---

## Business Question

Why do customers sometimes receive invoices with incorrect amounts in the order billing process, and which logic or data path is responsible for the discrepancy?

## Entry Points

| Object | Type | Schema | Relevance | Notes |
|--------|------|--------|-----------|-------|
| [TBD — requires manual investigation] | SP / View / Table | TBD | TBD | SQUIT MCP unavailable; entry points could not be discovered automatically. Likely candidates include stored procedures named around `factura`, `facturar`, `generar_factura`, `pedido`, `cobro`, `monto`, or `precio`. |

> Tip: Configure SQUIT MCP to enable automatic entry-point discovery from 5.7M indexed SQL objects.

## Known Context

- The billing process is tied to customer orders (pedidos).
- Customers have reported receiving invoices with incorrect monetary amounts.
- The issue is intermittent ("a veces") — not every invoice is wrong, which suggests a conditional path, rounding issue, or data-dependent logic.
- The root cause is currently unknown to the team.
- No specific stored procedures, tables, or report names were provided by the requester.

## Unknowns

- Which stored procedures or functions generate the invoice amounts?
- Is the issue in price calculation, tax calculation, discounts, currency conversion, or rounding?
- Is there conditional logic (e.g., by customer type, order type, date range, or promotion) that could produce different amounts in different cases?
- Are there multiple code paths that all produce invoices, and does the bug live in only one of them?
- Is the incorrect amount produced at invoice generation time, or is it the result of a later update/correction step that overwrites the original amount?
- Are there known edge cases (e.g., partial deliveries, returns, credit notes, multi-currency orders) that correlate with the incorrect amounts?
- What is the data lineage from the order total to the invoice total — does it pass through intermediate tables or temporary structures?

## Scope

- **Depth:** Standard — full logic of invoice generation + immediate dependencies (price sources, discount tables, tax rules, order aggregation)
- **In scope:** All stored procedures, views, and tables involved in generating invoice amounts from order data; any discount, tax, or pricing rules applied during invoicing
- **Out of scope:** Payment processing after invoice issuance; reporting or BI layers that only read finalized invoices; customer master data unrelated to pricing

## Expected Deliverables

- [x] FINDINGS.md entry at `output/findings/FINDINGS.md` — documenting the full billing flow and identifying where amounts can diverge
- [x] Root cause hypothesis — a specific code path, condition, or data dependency that explains the intermittent incorrect amounts
- [ ] BDD .feature files (optional — generate if the correct billing logic can be formally specified)
- [ ] ADR (not required unless a structural fix is proposed)
- [ ] Dependency/call graph — recommended if the call chain from order to invoice spans more than 3 levels

---

## Handoff Prompt for software-archeologist

> **Task:** Investigate and identify the root cause of intermittent incorrect invoice amounts in the order billing process.
>
> **Business Question:** Why do customers sometimes receive invoices with incorrect monetary amounts, and which logic or data path is responsible?
>
> **Intent:** `bug` — this is a production issue with customer impact. Prioritize root cause identification.
>
> **Entry Points:** SQUIT MCP was unavailable during intake; entry points must be located manually.
> Start your discovery by searching for stored procedures, functions, and views whose names contain keywords such as: `factura`, `facturar`, `generar_factura`, `pedido`, `cobro`, `monto`, `precio`, `importe`, `total`. Focus on objects in the billing or accounts-receivable schemas.
>
> **Known Context:**
> - The issue is intermittent — only some invoices are affected.
> - No specific SP names, table names, or report names are known at this time.
> - The team has no current hypothesis about the root cause.
>
> **Key Questions to Answer:**
> 1. What is the complete call chain from "order exists" to "invoice amount is persisted"?
> 2. Is there branching logic (by order type, customer type, date, promotions, partial delivery, returns) that could produce different calculation paths?
> 3. Where are prices, discounts, and taxes sourced? Are there any cases where stale or overridden values could be used?
> 4. Are there any rounding, currency conversion, or aggregation steps that could introduce errors under certain conditions?
> 5. Is there a correction or override mechanism that could silently replace the correct amount with an incorrect one?
>
> **Depth:** Standard — trace the full invoice amount calculation logic and its immediate data dependencies.
>
> **In scope:** All SPs, views, and tables in the invoice generation pipeline; discount, tax, and pricing rule tables; order aggregation logic.
>
> **Out of scope:** Payment processing after invoice issuance; BI/reporting layers; customer master data unrelated to pricing.
>
> **Expected Deliverables:**
> 1. A FINDINGS.md entry documenting the complete billing flow from order to invoice amount.
> 2. A root cause hypothesis identifying the specific condition, code path, or data dependency that causes the intermittent incorrect amounts.
> 3. (Optional) A dependency/call graph if the chain is deep (3+ levels).
> 4. (Optional) BDD .feature files if the correct billing behavior can be formally specified.
