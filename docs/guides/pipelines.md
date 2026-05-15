# Pipelines

Cornerstone provides five core pipelines at L2. Each pipeline is a structured sequence
of agent skills that transforms a specific input into a specific output. Pipelines are
not isolated: the **Knowledge Bridge** carries artifacts from one pipeline into the
next, closing the loop from legacy discovery through verified specification to modern
implementation.

```
Legacy Source
     |
     v
[1] Archaeology    --> verified .feature files
     |                       |
     v                       v
[2] Docs           [5] TDD+BDD (consumes .feature files from Archaeology)
     |
     v
[3] Architecture   --> ADRs feed TDD+BDD and Re-implementation
     |
     v
[4] Re-implementation
```

---

## The Knowledge Bridge

The Knowledge Bridge is the cross-cutting mechanism that prevents agents from
duplicating work or losing discoveries between pipelines. Any agent, in any pipeline,
that encounters a reusable insight must route it through the `learning-protocol` skill.

**Outputs that cross pipeline boundaries:**

| Source | Artifact | Destination |
|---|---|---|
| Archaeology (Pipeline 1) | `output/bdd/features/*.feature` (verified) | TDD+BDD (Pipeline 5) |
| Docs (Pipeline 2) | `docs/adr/ADR-NNNN-*.md` | Architecture (Pipeline 3), TDD+BDD (Pipeline 5) |
| Architecture (Pipeline 3) | System boundary ADRs | Re-implementation (Pipeline 4), TDD+BDD (Pipeline 5) |
| Any pipeline | `docs/findings/FINDINGS.md` entries | Keystone KDB |
| Any pipeline | `docs/knowledge/learning_log.md` | All subsequent agent sessions |

The circuit breaker rule applies across all pipelines: if agents iterate more than
3 times between each other without converging, the protocol halts and requests a
human tie-breaker.

---

## Pipeline 1 — Archaeology

**Purpose:** Reverse-engineer a legacy system to produce verified BDD specifications
that serve as the behavioral ground truth for re-implementation.

**Skills involved:**

| Skill | Role |
|---|---|
| `problem-intake` | Generates the archaeology brief from a vague business question |
| `retro-engineer` | Fast structural scan, produces `retro-report.md` |
| `software-archeologist` | Deep analysis: call tree, module graph, binary decompilation |
| `bdd-writer` (archaeology mode) | Converts structural findings to Gherkin hypotheses |
| `characterization-tester` | Verifies hypotheses against the running legacy system |
| `learning-protocol` | Persists discoveries to `FINDINGS.md`, KDB |

**Inputs:**

- A business question ("What does the `CalcularImpuesto` stored procedure actually
  do?").
- A legacy codebase: GitHub URL or local directory path.
- (Optional) SQUIT MCP access for indexed SQL object search.

**Outputs:**

- `output/bdd/features/*.feature` with status annotations:
  `verified`, `conflict`, or `untestable`.
- `characterization_tests/REPORT.md`.
- `docs/findings/FINDINGS.md` entries.
- `context/run_context.md` with confirmed architectural facts.

**When to use:** Before any re-implementation effort. The archaeology pipeline answers
"what does it do?" — the TDD+BDD pipeline answers "how should the new system do it?"

### Step-by-step walkthrough

**Step 1 — Generate the archaeology brief**

```bash
# Inside an archaeology project
cornerstone --mode runtime flow feature start understand-impuesto-calc

# Invoke the problem-intake skill via your agent harness
# The skill queries SQUIT for entry-point candidates and returns a structured brief
```

The `problem-intake` skill performs 2-3 semantic queries against the SQUIT MCP server
to find entry points. It produces `context/archaeology-brief.md` with:
- Identified entry points and their object types.
- Scope boundaries (what is in scope / out of scope).
- A handoff prompt for the `software-archeologist` skill.

**Step 2 — Fast scan with retro-engineer**

```bash
# The retro-engineer skill wraps tools/retro/main.py
PYTHONPATH=. python3 tools/retro/main.py \
  --path .agents/_archaeology_source/ \
  --output docs/findings/retro-report.md
```

Expected output in `docs/findings/retro-report.md`:
- Module map with file counts and line counts per module.
- Dependency graph (what imports what).
- Technology detection (language versions, frameworks, ORMs).

**Step 3 — Deep analysis with software-archeologist**

The `software-archeologist` skill runs in 7 steps:

1. Tech Detection — language, runtime, framework versions.
2. Structure Map — module graph, layer boundaries.
3. Execution Graph — call tree from identified entry points.
4. External API Inventory — outbound HTTP, database calls, file I/O.
5. Backtrack Behaviors — what observable behaviors each code path produces.
6. Software Decision Log — hardcoded values, magic numbers, implicit rules.
7. BDD Feature Stubs — raw Gherkin from observed behaviors (passed to bdd-writer).

If the codebase contains compiled binaries, the skill detects and decompiles them:
- `.dll` / `.exe` → `ilspycmd` (C# / VB.NET)
- `.jar` / `.class` → CFR or Procyon (Java / Kotlin)
- `.pyc` → `decompyle3` (Python)

Decompiled sources land in `output/decompiled/` (read-only by convention).

**Step 4 — Write BDD hypotheses**

```bash
# bdd-writer in archaeology mode operates on the call tree and feature stubs
# from Step 3. It produces structured Gherkin.
```

Example output in `output/bdd/features/impuesto_calc.feature`:

```gherkin
# status: hypothesis
Feature: Tax calculation for domestic invoices

  Background:
    Given the legacy CalcularImpuesto stored procedure is the system under test

  Scenario: Standard VAT applied to domestic sale
    Given a domestic invoice with subtotal 1000.00 MXN
    And the customer is in tax regime "RESICO"
    When CalcularImpuesto is invoked
    Then the total tax amount is 160.00 MXN
    And the tax type code is "IVA-16"

  Scenario: Tax-exempt item excluded from calculation
    Given an invoice line item with exemption flag "EXENTO"
    When CalcularImpuesto is invoked
    Then that line item contributes 0.00 to the tax total
```

**Step 5 — Characterization testing**

The `characterization-tester` skill runs each hypothesis against the live legacy system
using a reversible transaction wrapper (BEGIN / ROLLBACK for SQL, TransactionScope for
.NET, JUnit rollback for JVM):

```bash
# Results update the .feature file status annotations
# After testing, grep for each status:
grep "# status:" output/bdd/features/*.feature
# output/bdd/features/impuesto_calc.feature:# status: verified
# output/bdd/features/rounding.feature:# status: conflict
# output/bdd/features/export.feature:# status: untestable
```

A `conflict` status means the hypothesis was wrong: the legacy system behaves
differently than the code analysis suggested. This is the most valuable finding —
it reveals hidden business rules that are not captured in the source code.

**Step 6 — Handoff**

Create a GitHub issue tagged `archaeology-handoff` with links to:
- `output/bdd/features/*.feature` (the verified specs).
- `characterization_tests/REPORT.md` (the evidence).
- `docs/findings/FINDINGS.md` (the discovery log).

The TDD+BDD pipeline (Pipeline 5) uses the verified `.feature` files as its starting
point, skipping the `bdd-writer` step.

---

## Pipeline 2 — Docs

**Purpose:** Formalize decisions and produce living documentation. This pipeline runs
continuously alongside all other pipelines — any architectural decision triggers it.

**Skills involved:**

| Skill | Role |
|---|---|
| `decision-logger` | Extracts the "why" from hardcoded values, magic numbers, implicit rules |
| `adr-writer` | Converts decisions into MADR-format ADRs |
| `technical-writer` | Produces MkDocs pages, runbooks, data model docs, glossaries |

**Inputs:**

- A decision that was made (in code, in a meeting, in a PR comment).
- Hardcoded values or implicit rules found during archaeology.
- A feature specification or design document.

**Outputs:**

- `docs/adr/ADR-NNNN-<slug>.md` — immutable decision records.
- `docs/` MkDocs pages.
- `docs/knowledge/glossary.md` entries.

**When to use:** Before any code change that encodes an architectural decision. Also
after archaeology when hardcoded business rules need documentation.

### Step-by-step walkthrough

**Step 1 — Log the decision**

```bash
# The decision-logger skill interviews you or reads a PR/issue and extracts:
# - The problem that needed solving
# - The options considered
# - The chosen option and its rationale
# - The consequences (positive and negative)
```

**Step 2 — Write the ADR**

```bash
cornerstone adr new "Use asyncpg instead of psycopg2 for database access"
# Creates: docs/adr/ADR-0091-use-asyncpg-instead-of-psycopg2-for-database-access.md
```

The `adr-writer` skill populates the MADR sections. Review and edit the file, then
commit to the `adrs` branch:

```bash
git checkout adrs
git add docs/adr/ADR-0091-use-asyncpg-instead-of-psycopg2-for-database-access.md
git commit -m "docs(adr): ADR-0091 use asyncpg for database access"
git push origin adrs
```

**Step 3 — Publish documentation**

```bash
# The technical-writer skill creates or updates MkDocs pages
# Validate the site builds without broken links:
.venv/bin/mkdocs build --strict
```

---

## Pipeline 3 — Architecture

**Purpose:** Design the target system structure before any implementation begins.
Produces ADRs and system boundary decisions that feed Pipelines 4 and 5.

**Skills involved:**

| Skill | Role |
|---|---|
| `architect` | ADR-first system design, hexagonal boundaries |
| `database-expert` | Schema design, migration strategy |
| `security-expert` | Threat modeling, STRIDE analysis, OWASP mapping |
| `gitops-expert` | CI/CD design, IaC, secrets management |
| `code-reviewer` | Final gate before the design is approved |

**Inputs:**

- Verified `.feature` files from Archaeology (what the system must do).
- ADRs from the Docs pipeline (constraints and previous decisions).
- Non-functional requirements (performance, compliance, availability).

**Outputs:**

- ADRs documenting each design decision.
- System boundary diagram (hexagonal layer map).
- Database schema (ERD or migration files).
- Threat model document.
- CI/CD pipeline specification.

**When to use:** At the start of any significant new feature or re-implementation effort,
after archaeology and before writing production code.

### Step-by-step walkthrough

**Step 1 — Architect defines boundaries**

The `architect` skill reads the verified `.feature` files and existing ADRs, then
produces a layer boundary document:

```
domain/          # Invoice, TaxRule, Customer entities — pure Python, no imports
ports/           # InvoiceRepository (ABC), TaxCalculator (ABC)
adapters/
  db/            # PostgreSQL implementation of InvoiceRepository
  http/          # FastAPI routes calling domain via ports
  mcp/           # MCP tools wrapping domain use cases
```

Any decision about which adapter to use, which database schema to adopt, or which
external service to integrate triggers the Docs pipeline to write an ADR.

**Step 2 — Specialist reviews**

The `database-expert`, `security-expert`, and `gitops-expert` skills run in parallel,
each reviewing the architect's design from their domain perspective:

- `database-expert`: validates schema normalization, index strategy, migration
  idempotency.
- `security-expert`: runs STRIDE threat modeling, maps findings to OWASP Top 10,
  identifies secrets management gaps.
- `gitops-expert`: validates the CI/CD pipeline design against ADR-0069 (pre-push
  test gate) and the SonarQube integration.

**Step 3 — Code-reviewer approves**

The `code-reviewer` skill performs a final gate on the design documents and ADRs
before the architecture is considered approved.

---

## Pipeline 4 — Re-implementation

**Purpose:** Modernize a legacy system into a Cornerstone-governed target using the
artifacts from Pipelines 1, 2, and 3 as the specification.

**Skills involved:**

| Skill | Role |
|---|---|
| `tool-writer` | Creates reusable migration scripts, parsers, data converters |
| `database-expert` | dbt models, Alembic migrations, idempotent loads |
| `distribution-expert` | PyPI packaging, Docker images, Helm charts |
| `telemetry` | Instruments the new code with `@skill_span` / `@tool_span` |
| `refactor-complexity` | Keeps cognitive complexity within gate thresholds |

**Inputs:**

- Verified `.feature` files (behavioral contracts from Pipeline 1).
- ADRs and system boundary map (from Pipelines 2 and 3).
- Legacy source code (read-only, in `.agents/_archaeology_source/`).

**Outputs:**

- Modern source code in the target framework (dbt, FastAPI, Kedro, etc.).
- Alembic migrations or dbt models.
- Docker image and Helm chart.
- Instrumented telemetry decorators on all skill invocations.

**When to use:** After Pipelines 1, 2, and 3 are complete and the behavioral contracts
are verified.

### Step-by-step walkthrough

**Step 1 — Build reusable tools**

```bash
# tool-writer creates scripts in tools/ for repetitive migration tasks
# Example: a SQL-to-dbt transpiler
tools/
  sql_to_dbt.py     # Reads legacy SQL, emits dbt model files
  etl_validator.py  # Validates row counts between source and target
```

**Step 2 — Implement database layer**

```bash
# database-expert creates Alembic migrations matching the target schema
alembic revision --autogenerate -m "add invoice table"
alembic upgrade head

# Or dbt models for analytics targets
dbt run --models invoice_facts
dbt test --models invoice_facts
```

**Step 3 — Instrument telemetry**

Every new skill invocation and tool call in the re-implementation must be instrumented.
See [`./governance-and-telemetry.md`](./governance-and-telemetry.md) for decorator
usage. Example:

```python
from .telemetry.decorators import skill_span

@skill_span("tax-calculator", ".agents/skills/domain/tax-calculator")
def calculate_tax(invoice: Invoice) -> TaxResult:
    ...
```

**Step 4 — Reduce complexity**

Before finalizing any module, the `refactor-complexity` skill reviews every function
with cognitive complexity above the gate threshold (11) and proposes targeted
refactors:

```bash
# Check current complexity
flake8 --max-cognitive-complexity=11 src/
# If failures, invoke refactor-complexity on the flagged functions
```

---

## Pipeline 5 — TDD+BDD

**Purpose:** Implement new features (greenfield or from re-implementation) with
verified behavioral specifications and test-driven development. This is the default
forward-development pipeline for all feature work.

**Skills involved:**

| Skill | Role |
|---|---|
| `tech-lead` | Mandatory intake gate: validates ACs and DoD |
| `bdd-writer` | Writes Gherkin scenarios (skipped if `.feature` files come from archaeology) |
| `tdd-developer` | Red → Green → Refactor cycle |
| `code-reviewer` | Gate before QA |
| `qa-validator` | Final gate: BDD coverage audit and exploratory testing |

**Inputs:**

- A GitHub issue or product requirement.
- (Optional) `.feature` files inherited from the Archaeology pipeline.
- ADRs describing the relevant architectural decisions.

**Outputs:**

- Passing test suite (unit + BDD).
- Coverage report meeting the project threshold.
- Merged feature branch.

**When to use:** For every new feature, bug fix, or behavioral change — regardless of
whether the codebase is greenfield or brownfield.

### Step-by-step walkthrough

#### Stage 1 — tech-lead intake gate (mandatory)

The `tech-lead` skill is the first agent that touches any story. It blocks work until
three conditions are satisfied:

**Condition 1 — Acceptance Criteria (AC)**

Every AC must be:
- Binary (testable as pass/fail, not "should be fast").
- Actor-centric (who performs the action?).
- Outcome-centric (what observable change results?).

Example of a bad AC:
```
The invoice export should be fast and reliable.
```

Example of a good AC:
```
AC-1: When a user with role "billing-admin" requests export of invoices in
      date range 2026-01-01 to 2026-01-31, the system produces a CSV file
      within 5 seconds containing exactly the invoices in that range.

AC-2: When the date range spans more than 90 days, the system returns HTTP
      400 with error code EXPORT_RANGE_TOO_LARGE.
```

**Condition 2 — Definition of Ready (DoR)**

The tech-lead checks:
- Does the story have at least one identified actor?
- Are edge cases documented (empty range, single-day range, leap year)?
- Are external dependencies identified (S3 bucket, email service)?
- Is there an ADR for any new architectural decision implied by the story?

**Condition 3 — Definition of Done (DoD)**

The DoD must be explicit before work starts:
- All ACs have a passing BDD scenario.
- Coverage did not drop below the project threshold.
- No new linting errors introduced.
- ADR written if the implementation encodes a structural decision.
- `qa-validator` approved.

If any condition fails, the tech-lead blocks work and asks the human to close the gap:

```
BLOCK: AC-2 is missing an outcome. What should the system return when the
       date range is empty (start == end with no invoices)?
```

Once all three conditions are satisfied, the tech-lead produces a task graph:

```
bdd-writer   → feature/add-invoice-export.feature
tdd-developer → RED: test_export_range_too_large_returns_400
tdd-developer → GREEN: implement range validation
tdd-developer → RED: test_export_csv_within_5_seconds
tdd-developer → GREEN: implement export endpoint
code-reviewer → review all changes
qa-validator  → audit BDD coverage and run exploratory tests
```

#### Stage 2 — bdd-writer Gherkin design

If no `.feature` file exists (greenfield or no archaeology), `bdd-writer` writes the
scenarios:

```gherkin
Feature: Invoice export to CSV

  Background:
    Given the user is authenticated with role "billing-admin"

  Scenario: Successful export within date range
    Given 15 invoices exist between 2026-01-01 and 2026-01-31
    When the user requests export for date range 2026-01-01 to 2026-01-31
    Then the response status is 200
    And the response body is a CSV file
    And the CSV contains exactly 15 rows

  Scenario: Date range exceeds 90 days
    When the user requests export for date range 2026-01-01 to 2026-05-01
    Then the response status is 400
    And the error code is "EXPORT_RANGE_TOO_LARGE"

  Scenario Outline: Edge cases
    When the user requests export for date range <start> to <end>
    Then the response status is <status>

    Examples:
      | start      | end        | status |
      | 2026-03-01 | 2026-03-01 | 200    |
      | 2026-03-01 | 2026-02-28 | 400    |
```

If `.feature` files come from the Archaeology pipeline (status: `verified`), skip this
step — do not rewrite verified specs.

The step definitions are stub files that fail immediately:

```python
# tests/step_defs/test_invoice_export.py
from pytest_bdd import scenario, given, when, then
from features.invoice_export import *

@scenario("../features/invoice_export.feature", "Successful export within date range")
def test_export_success():
    pass

@given("15 invoices exist between 2026-01-01 and 2026-01-31")
def invoices_exist(db_session):
    raise NotImplementedError  # RED by default
```

#### Stage 3 — tdd-developer Red → Green → Refactor

The `tdd-developer` skill enforces a strict cycle. One behavior at a time:

**RED — write a failing test**

```python
# tests/unit/test_export_range_validation.py
def test_export_range_exceeding_90_days_raises_error():
    from billing_service.domain.export import validate_export_range
    from billing_service.domain.errors import ExportRangeTooLargeError
    from datetime import date

    with pytest.raises(ExportRangeTooLargeError):
        validate_export_range(date(2026, 1, 1), date(2026, 5, 1))
```

Run and confirm failure:

```bash
pytest tests/unit/test_export_range_validation.py -x
# FAILED — ExportRangeTooLargeError not yet defined
```

**GREEN — minimum code to pass**

```python
# src/billing_service/domain/export.py
from datetime import date
from billing_service.domain.errors import ExportRangeTooLargeError

def validate_export_range(start: date, end: date) -> None:
    if (end - start).days > 90:
        raise ExportRangeTooLargeError(start, end)
```

Run and confirm pass:

```bash
pytest tests/unit/test_export_range_validation.py -x
# PASSED
```

The `tdd-developer` skill enforces:
- Do not write code that is not required to make the current failing test pass.
- Do not implement the next behavior until the current test is green.
- Do not add logging, error handling, or optimization in the GREEN step.

**REFACTOR — clean without changing behavior**

Once green, refactor the implementation for clarity and maintainability without
changing the observable behavior. Run tests after each change:

```bash
pytest tests/ -x --tb=short
```

Check cognitive complexity:

```bash
flake8 src/billing_service/domain/export.py --max-cognitive-complexity=11
# If any function exceeds 11: invoke refactor-complexity skill on that function
```

Repeat the RED → GREEN → REFACTOR cycle for each remaining AC until all step
definitions pass.

**Coverage check:**

```bash
pytest tests/ --cov=billing_service --cov-report=xml --cov-report=term-missing
# Ensure new code paths have 100% coverage
```

#### Stage 4 — code-reviewer gate

The `code-reviewer` skill checks the complete diff before any PR is opened:

| Check | What it inspects |
|---|---|
| Bug detection | Edge cases, race conditions, null/empty handling, off-by-one |
| Security | OWASP Top 10, input validation, injection, SSRF, secrets in code |
| ADR coverage | Any structural decision must have an ADR committed to the `adrs` branch |
| Hexagonal invariants | `domain/` must not import from `adapters/`; `ports/` must not import from `adapters/` |
| Cognitive complexity | No function may exceed the threshold (11 by default) |

If the reviewer requests changes, the `tdd-developer` addresses them in the TDD cycle
(new failing test for the edge case → GREEN → REFACTOR). The loop runs until the
reviewer approves.

#### Stage 5 — qa-validator final gate

The `qa-validator` is the last gate before a PR can be merged:

**BDD coverage audit:**

```bash
# Every AC in the tech-lead task graph must map to at least one .feature scenario
# The qa-validator performs this mapping explicitly:
AC-1 → Scenario: "Successful export within date range" → COVERED
AC-2 → Scenario: "Date range exceeds 90 days" → COVERED
AC-3 (edge cases) → Scenario Outline: "Edge cases" → COVERED
```

**Exploratory testing:**

The qa-validator runs exploratory charters — scenarios not captured in the Gherkin
spec — to find gaps:

```
Charter: Explore what happens when the database is unavailable during export.
Charter: Explore behavior when the user's session expires mid-export.
Charter: Explore CSV output encoding for invoices with special characters in names.
```

Any `HIGH` or `CRITICAL` finding from exploratory testing creates a new GitHub issue
and, if it represents a behavioral gap, sends the flow back to `bdd-writer` to add
a scenario.

**DoD verification:**

```bash
# qa-validator checks the explicit DoD defined in Stage 1:
pytest tests/ --cov=billing_service --cov-fail-under=95
# coverage.xml uploaded for SonarQube
```

Only when the qa-validator approves does the PR move to CI.

#### Stage 6 — CI and merge

```bash
# Open the PR
gh pr create \
  --title "feat(export): add invoice CSV export endpoint" \
  --body "Implements AC-1, AC-2, AC-3 from #issue-123. ADR-0092 on record."

# CI runs:
# policy-gates → public-safety → test (coverage xml) → roundtrip → SonarQube
# On push to main: SonarQube Quality Gate (blocks if fails)
```

After merge, trigger a release if appropriate:

```bash
cornerstone flow release start --bump minor
cornerstone flow release finish 1.5.0
```

---

## Cross-Pipeline Handoffs

### Archaeology to TDD+BDD

```bash
# After archaeology pipeline completes:
ls output/bdd/features/
# impuesto_calc.feature  (status: verified)
# rounding.feature       (status: conflict — resolve before porting)
# export.feature         (status: untestable)

# Copy verified features to the re-implementation project
cp output/bdd/features/impuesto_calc.feature \
   ../billing-service/tests/features/impuesto_calc.feature

# In the re-implementation project, the bdd-writer step is SKIPPED
# because the .feature file is already verified against the legacy system.
# The tdd-developer starts directly at the RED step using the verified scenarios.
```

### Docs to Architecture

```bash
# After the Docs pipeline writes ADRs, the Architecture pipeline reads them
# before the architect designs the target system:
cornerstone adr list
# ADR-0089: Use PostgreSQL as the primary store for invoices
# ADR-0090: Tax calculation must be stateless for horizontal scaling
# These constraints feed directly into the architect's boundary decisions.
```

### Architecture to Re-implementation

```bash
# The architecture pipeline produces system boundary documents
# Re-implementation reads docs/architecture/ to understand layer constraints
ls docs/architecture/
# system-boundaries.md
# database-schema.md
# threat-model.md
# cicd-specification.md
```
