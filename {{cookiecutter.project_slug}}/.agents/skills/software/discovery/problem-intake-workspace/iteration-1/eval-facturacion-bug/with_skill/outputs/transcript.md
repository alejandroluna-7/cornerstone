# Reasoning Transcript — Problem Intake: Facturación Bug

**Skill:** problem-intake
**Date:** 2026-03-19
**Task:** Transform a vague billing bug report into a structured Archaeology Brief.

---

## Step 1: Parse the Business Question

**Input:** "necesito entender cómo funciona el proceso de facturación de pedidos. los clientes se quejan de que a veces les llegan facturas con montos incorrectos pero no sabemos por qué."

**Extraction:**

- **Domain:** Billing / Accounts Receivable. The phrase "facturación de pedidos" (order invoicing) clearly identifies this as the billing domain, specifically the flow from customer orders to issued invoices.
- **Intent:** `bug`. Two signals converge: (a) "montos incorrectos" = incorrect amounts = wrong result; (b) "no sabemos por qué" = unknown root cause. This maps cleanly to the `bug` intent type, not `discovery` (there's no "explain how it works" as a primary goal — that's instrumental to finding the bug).
- **Known objects:** None. The user provided no SP names, table names, or report identifiers.
- **Known context:** The issue is intermittent ("a veces" = sometimes). This is a key clue — it rules out a systematic miscalculation affecting all invoices and points toward conditional logic, edge cases, or data-dependent paths.
- **Urgency:** Moderate-to-high. Customer-facing complaints about billing are business-critical.

---

## Step 2: SQUIT Discovery

**Status:** SQUIT MCP is NOT available (as stated in the task instructions).

**Degradation path applied:**
- Entry points marked as `[TBD — requires manual investigation]`.
- Tip added to the brief recommending SQUIT MCP configuration.
- Suggested keyword list derived from domain knowledge: `factura`, `facturar`, `generar_factura`, `pedido`, `cobro`, `monto`, `precio`, `importe`, `total` — these are the most common Spanish-language SQL object naming patterns for billing-related objects in Latin American ERP systems.

---

## Step 3: Confirm and Clarify

**Interactive clarification was not possible** (automated execution). Defaults were inferred from context:

- **Depth → Standard.** Rationale: A `bug` intent requires understanding the full calculation logic, not just a surface-level scan. "Full lineage" would be excessive without knowing if the chain is deep; "quick scan" would likely miss the root cause. Standard is the safe default.
- **Deliverables → FINDINGS.md + root cause hypothesis.** This is the canonical output for a `bug` intent per the skill's intent table. BDD features and ADR were marked optional (BDD could be useful to specify correct behavior; ADR only needed if a structural fix is proposed).
- **Scope boundary → order-to-invoice pipeline, excluding post-issuance payment processing and BI layers.** This is a natural boundary that keeps the investigation focused on where the amount is calculated and persisted.

**Key insight applied to the brief:** The intermittent nature of the bug ("a veces") was elevated to a primary investigative signal. It was used to:
1. Generate targeted unknowns (conditional logic, edge cases, partial deliveries, returns).
2. Frame the handoff prompt's key questions around conditions and branching paths.

---

## Step 4: Generate the Archaeology Brief

The brief was structured following the skill's output format exactly:

1. **Title and metadata** — concise, reflects both the domain (order billing) and the nature of the task (incorrect amounts = bug).
2. **Business Question** — rewritten as one precise, non-technical sentence suitable for a stakeholder audience.
3. **Entry Points** — marked TBD with SQUIT degradation note; keyword suggestions provided to help the archeologist start manually.
4. **Known Context** — preserved the intermittency signal as a first-class fact, not just background noise.
5. **Unknowns** — enumerated the most likely root cause candidates based on domain knowledge of billing systems: pricing sources, discount logic, tax rules, rounding, currency, partial delivery edge cases, correction/override mechanisms.
6. **Scope** — bounded to avoid unbounded analysis (excluded payment processing, BI reporting, unrelated customer master data).
7. **Handoff Prompt** — written in imperative form, self-contained, includes all context the archeologist needs to start without clarification. Explicitly instructs on how to begin discovery without SQUIT (keyword-based manual search).

---

## Quality Checks Applied

- Brief is actionable even without SQUIT (degradation handled gracefully).
- Business question is readable by non-technical stakeholders.
- Handoff prompt is copy-paste ready and self-contained.
- Intermittency signal is explicitly surfaced as a primary investigative clue throughout.
- Scope is bounded to prevent analysis paralysis.
