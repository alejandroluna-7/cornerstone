# Archaeology Brief: Inventory Report Generation — Migration to dbt

**Date:** 2026-03-19
**Intent:** migration
**Requested by:** "quiero documentar el proceso de generación de reportes de inventario para migrarlo a dbt. tenemos varios stored procedures que calculan el stock disponible y las mermas pero no sé cuáles son los principales."

---

## Business Question

Which stored procedures are the primary entry points for the inventory report generation process — specifically those calculating available stock (stock disponible) and shrinkage/losses (mermas) — and what is the full logic and data lineage that must be replicated in dbt?

## Entry Points

| Object | Type | Schema | Relevance | Notes |
|--------|------|--------|-----------|-------|
| [TBD — requires manual investigation] | SP | unknown | High | Main SP calculating stock disponible |
| [TBD — requires manual investigation] | SP | unknown | High | Main SP calculating mermas |
| [TBD — requires manual investigation] | SP | unknown | Medium | Inventory report generation orchestrator (may call the above) |
| [TBD — requires manual investigation] | View/Table | unknown | Medium | Source tables feeding stock and merma calculations |

> Note: SQUIT MCP was not available during this intake session. Entry points could not be discovered automatically. Manual investigation required — see Handoff Prompt below for suggested search strategies.
>
> Tip: Configure SQUIT MCP to enable automatic entry-point discovery from 5.7M indexed SQL objects.

## Known Context

- There are multiple stored procedures involved in the inventory reporting process.
- At least two distinct calculation concerns exist: **stock disponible** (available stock) and **mermas** (shrinkage / inventory losses).
- The user does not yet know which SPs are the primary entry points vs. secondary/utility procedures.
- The target platform for migration is **dbt** (data build tool), implying the output must be expressible as SQL SELECT transformations organized as dbt models.
- The goal is both documentation and migration — understanding the logic deeply enough to replicate it faithfully.

## Unknowns

- Which specific stored procedures are the canonical entry points for this process.
- Whether stock disponible and mermas are calculated in separate SPs or in a single combined procedure.
- Whether there is an orchestrating SP that calls sub-procedures, or if each report is triggered independently.
- What source tables (raw inventory movements, warehouse tables, product master data) feed the calculations.
- Whether the SPs contain business rules that are not expressible as pure SQL (e.g., cursors, procedural logic, temp tables with complex intermediate state).
- What the expected output schema/columns of the inventory reports are.
- Whether there are known data quality issues or edge cases that current SPs handle with workarounds.
- Execution frequency and any scheduling context (batch? real-time? triggered by another process?).

## Scope

- **Depth:** Standard — full logic of the primary entry-point SPs + their immediate dependencies (called SPs, referenced views, source tables). Stop before descending into generic utility SPs unrelated to inventory.
- **In scope:** All SPs, views, and tables directly involved in calculating stock disponible and mermas for inventory reports.
- **Out of scope:** Downstream report rendering (SSRS, Excel exports, BI tools); authentication and access control logic; SPs in other business domains (billing, HR, logistics) unless they are direct dependencies.

## Expected Deliverables

- [x] FINDINGS.md entry at `docs/findings/FINDINGS.md` — documenting the discovered process, entry points, and data lineage
- [x] Dependency/call graph — visual map of SP → SP → Table relationships for the inventory report process
- [x] ADR — documenting the architectural decisions made when mapping the SP logic to dbt models (e.g., how to handle temp tables, cursors, incremental logic)
- [ ] BDD .feature files — optional; create only if business rules are complex enough to warrant acceptance tests for the dbt models

---

## Handoff Prompt for software-archeologist

> **Task:** Reverse-engineer and fully document the inventory report generation process in the legacy SQL Server codebase, with the goal of replicating it in dbt.
>
> **Business Question:** Which stored procedures generate the inventory reports for stock disponible and mermas, and what is the complete data lineage (source tables → transformations → output) that must be faithfully replicated in dbt?
>
> **Entry Points (TBD — must be discovered first):**
> SQUIT MCP was unavailable at intake time. Begin by locating the entry-point SPs using the following strategies:
> 1. Search for SPs with names or comments referencing: `inventario`, `stock`, `merma`, `reporte_inventario`, `disponible`, `calculo_stock`, `mermas_almacen` (or similar Spanish-language inventory terms).
> 2. Search for SPs that write to or SELECT from tables whose names suggest inventory snapshots or movement logs (e.g., `INVENTARIO`, `MOVIMIENTOS_ALMACEN`, `MERMAS`, `STOCK_DISPONIBLE`).
> 3. If a reporting scheduler or job table exists (e.g., `SQL Agent Jobs`), scan for jobs that invoke inventory-related SPs — these are likely the true top-level entry points.
> 4. Once candidate SPs are identified, prioritize those that: (a) produce a final result set or write to a report table, and (b) contain aggregation logic (SUM, GROUP BY) over inventory movement columns.
>
> **Scope:**
> - Depth: Standard — full logic of each entry-point SP + all directly called SPs and referenced views/tables (2–3 levels deep).
> - In scope: All objects (SPs, views, tables, functions) in the inventory / warehouse domain.
> - Out of scope: Report rendering layer, authentication, and unrelated business domains.
>
> **What to document for each entry-point SP:**
> 1. Purpose (one sentence)
> 2. Input parameters and their meaning
> 3. Source tables read, with join keys
> 4. Core business logic (filters, aggregations, calculations) — especially how "stock disponible" and "merma" are computed
> 5. Temp tables or CTEs used for intermediate state
> 6. Output: result set columns or target table written
> 7. Any procedural patterns (cursors, loops, conditional branches) that will need special handling in dbt
>
> **Expected Deliverables:**
> 1. A FINDINGS.md entry documenting all discovered entry points, their logic, and their data lineage.
> 2. A dependency/call graph (Mermaid or ASCII) showing: SP → SP → Table relationships for the full inventory report process.
> 3. An ADR capturing the migration strategy: how each SP construct maps to a dbt model type (staging, intermediate, mart), and how to handle any procedural constructs that don't have a direct SQL equivalent.
>
> **Notes for the archeologist:**
> - Preserve business language throughout your findings — the output must be readable by a logistics analyst, not just a developer.
> - Flag any SP that uses cursors, WHILE loops, or complex temp-table chains — these will require special attention in the dbt migration and may need to be redesigned rather than directly translated.
> - If you discover that stock disponible and mermas are calculated in a single monolithic SP, recommend splitting them into separate dbt models in the ADR.
