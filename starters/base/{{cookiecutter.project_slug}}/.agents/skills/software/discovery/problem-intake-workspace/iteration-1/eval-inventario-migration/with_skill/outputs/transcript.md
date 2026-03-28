# Reasoning Transcript — Problem Intake: Inventario Migration

**Date:** 2026-03-19
**Skill:** problem-intake
**Task input:** "quiero documentar el proceso de generación de reportes de inventario para migrarlo a dbt. tenemos varios stored procedures que calculan el stock disponible y las mermas pero no sé cuáles son los principales."

---

## Step 1: Parse the Business Question

Parsed the user's request along the five intake dimensions:

- **Domain:** Inventory / Warehouse management. Key Spanish terms: `inventario`, `stock disponible`, `mermas`.
- **Intent:** `migration`. The user says "migrarlo a dbt" explicitly. Secondary intent is `documentation` ("quiero documentar"), which is a natural prerequisite for migration. Classified as `migration` because the ultimate goal drives the deliverable shape.
- **Known objects:** None by name. The user knows SPs exist that calculate "stock disponible" and "mermas" but cannot name them.
- **Known context:** (a) Multiple SPs are involved. (b) Two distinct calculation concerns exist: stock disponible and mermas. (c) User is uncertain which SPs are the primary entry points vs. peripheral ones.
- **Urgency:** Exploratory. No mention of a production incident or deadline. Migration planning phase.

---

## Step 2: SQUIT Discovery

SQUIT MCP was explicitly marked as NOT available for this session.

Applied the degradation path from the skill:
- Marked all entry points as `[TBD — requires manual investigation]`.
- Added the SQUIT tip to the brief.
- Prepared guidance in the Handoff Prompt for the software-archeologist to locate entry points manually using naming convention searches and SQL Agent Job inspection.

Had SQUIT been available, the planned queries would have been:
1. `"calculo stock disponible almacen"` — semantic search for the available stock calculation
2. `"mermas inventario perdidas"` — semantic search for shrinkage/loss computation
3. `"reporte inventario generacion"` — semantic search for the report generation orchestrator

---

## Step 3: Confirm and Clarify

Assessed what the user already provided vs. what is ambiguous:

| Question | Status | Reasoning |
|---|---|---|
| Are these the right entry points? | N/A — TBD | No entry points discovered; SQUIT unavailable |
| What depth is needed? | Inferred: Standard | Migration requires full logic + immediate dependencies to replicate in dbt; "full lineage" would be excessive for a first pass |
| What is the expected deliverable? | Clear from context | "documentar ... para migrarlo a dbt" → FINDINGS.md + dependency graph + ADR. BDD features optional. |

No clarifying questions were necessary because the user's intent, domain, and deliverable were unambiguous. The only gap is entry-point names, which requires SQUIT or manual investigation by the archeologist.

Decision: Proceed directly to Step 4 without user confirmation loop, per the skill guideline ("Skip questions where the answer is already clear from context").

---

## Step 4: Generate the Archaeology Brief

Produced the full Archaeology Brief with:
- Business question rephrased as a single precise, actionable sentence.
- Four placeholder entry points typed by category (stock SP, mermas SP, orchestrator, source tables).
- Known context capturing the two calculation domains and the dbt migration target.
- Seven unknowns covering: SP identity, separation of concerns, orchestration pattern, source tables, procedural constructs, output schema, and scheduling.
- Scope: Standard depth; in/out of scope boundaries drawn tightly around the inventory domain.
- Deliverables: FINDINGS.md, dependency graph, ADR (required); BDD features (optional).
- Handoff Prompt: Self-contained, imperative, includes manual entry-point discovery strategy, per-SP documentation checklist, and migration-specific flags (cursors, temp tables, monolith split recommendation).

---

## Key Decisions Made During Intake

1. **Depth = Standard (not Full Lineage).** For a first-pass migration, full lineage would generate excessive noise. Standard depth (SP + immediate dependencies) gives enough to write dbt models. Full lineage can be requested in a follow-up session once primary models are drafted.

2. **ADR included as a required deliverable.** The migration from SP-based procedural logic to dbt declarative models is an architectural decision — it warrants an ADR per the project's ADR-First Mandate.

3. **BDD features marked optional.** The user's request was documentation-focused. BDD is appropriate if the inventory rules are complex enough to need acceptance tests, but that determination should be made by the archeologist after seeing the SP logic.

4. **Entry points left as TBD with manual discovery guidance.** Rather than leaving the archeologist with an empty brief, the Handoff Prompt includes concrete search strategies (name patterns, source table patterns, SQL Agent Jobs) so they can start immediately despite the SQUIT gap.
