# Governance and Telemetry

This guide covers the L4 layer of Cornerstone: quality gates, the ADR-first branch
workflow, GitOps branch strategy, SonarQube integration, telemetry instrumentation, and
the observability dashboard.

---

## Quality Gates Overview

Cornerstone enforces quality through a layered gate system. Gates run at three distinct
points in time, each with a different scope and severity.

| Layer | When | What fails it | Who is blocked |
|---|---|---|---|
| Pre-commit | `git commit` | ruff, format, complexity, hexagonal, public-safety, ADR gate | Committer (local) |
| Pre-push | `git push` | pytest full suite | Pusher (local) |
| CI on PR | PR opened / push to `staging` or `main` | policy-gates, public-safety, test, roundtrip, SonarQube | PR (remote) |
| CI on push to `main` | Merge to `main` | SonarQube Quality Gate | Production merge |

---

## Pre-commit Hooks

Pre-commit hooks run on every `git commit` via `.pre-commit-config.yaml`. They catch
issues before they enter the repository history.

### What runs on every commit

| Hook | Tool | What it checks |
|---|---|---|
| `ruff` | ruff | PEP 8 compliance, import order, unused imports. Auto-fixes where possible. |
| `ruff-format` | ruff | Code formatting (Black-compatible). Auto-fixes. |
| `trailing-whitespace` | pre-commit-hooks | Trailing spaces on any line |
| `end-of-file-fixer` | pre-commit-hooks | Files must end with a newline |
| `check-yaml` | pre-commit-hooks | Valid YAML syntax |
| `check-json` | pre-commit-hooks | Valid JSON syntax |
| `check-large-files` | pre-commit-hooks | Files > 1 MB blocked |
| `check-case-conflict` | pre-commit-hooks | Case-insensitive filesystem conflicts |
| `check-merge-conflict` | pre-commit-hooks | Leftover `<<<<<<` markers |
| `debug-statements` | pre-commit-hooks | `print()`, `breakpoint()`, `pdb.set_trace()` in staged code |
| `cognitive-complexity` | flake8-cognitive-complexity | Any function with CC > 11 |
| `check_hexagonal_structure` | `tools/check_hexagonal.py` | Domain importing adapters |
| `check_public_safety` | `tools/check_public_safety.py` | Secrets, PII, hostnames in staged diff |
| `adr_gate` | `tools/adr_gate.py` | Structural changes without a staged ADR |
| `check-empty-file` | `tools/check_empty_file.py` | Committed empty files |
| `mermaid-syntax` | `tools/mermaid_check.py` | Syntax errors in `.mermaid` files |

### Fixing common pre-commit failures

#### ruff auto-fix failures

Most ruff issues are auto-fixed on the first failed run. If ruff still fails after
auto-fix, there is a rule that cannot be auto-resolved:

```bash
# See the exact rule and line
ruff check src/ --output-format=text

# Common unfixable rules:
# E711: comparison to None (use `is None` not `== None`)
# B008: function call in default argument
```

Fix the flagged line manually, then re-stage and commit:

```bash
git add src/billing_service/domain/invoice.py
git commit -m "fix(domain): correct None comparison"
```

#### Cognitive complexity failure (CCR001)

```
src/billing_service/domain/tax.py:45:1: CCR001 \
  `calculate_tax` is too complex (12 > 11)
```

A function with CC > 11 must be split. The `refactor-complexity` skill can do this
automatically. Manually, extract inner loops or conditionals into named helper
functions:

```python
# Before (CC = 13)
def calculate_tax(invoice, customer, rules, overrides, regime):
    total = 0
    for line in invoice.lines:
        if line.exempt:
            continue
        rate = rules.get(regime, 0.16)
        if overrides and line.sku in overrides:
            rate = overrides[line.sku]
        if customer.is_foreign:
            rate = 0
        total += line.amount * rate
    return total

# After (each function CC <= 5)
def _line_tax_rate(line, rules, overrides, regime, is_foreign):
    if line.exempt or is_foreign:
        return 0.0
    if overrides and line.sku in overrides:
        return overrides[line.sku]
    return rules.get(regime, 0.16)

def calculate_tax(invoice, customer, rules, overrides, regime):
    return sum(
        line.amount * _line_tax_rate(line, rules, overrides, regime, customer.is_foreign)
        for line in invoice.lines
    )
```

Re-run the hook to confirm:

```bash
flake8 src/billing_service/domain/tax.py --max-cognitive-complexity=11
# Should produce no output
```

#### Hexagonal architecture violation

```
ERROR tools/check_hexagonal.py: domain/invoice.py imports from adapters.db.models
```

The `domain/` layer must never import from `adapters/`. Introduce a port (abstract
interface) instead:

```python
# WRONG: domain importing from adapters
# src/billing_service/domain/invoice.py
from billing_service.adapters.db.models import InvoiceRow  # violation

# CORRECT: domain defines the port; adapter implements it
# src/billing_service/ports/invoice_repository.py
from abc import ABC, abstractmethod
from billing_service.domain.invoice import Invoice

class InvoiceRepository(ABC):
    @abstractmethod
    def save(self, invoice: Invoice) -> None: ...
    @abstractmethod
    def get_by_id(self, invoice_id: str) -> Invoice: ...

# src/billing_service/adapters/db/invoice_repository.py
from billing_service.ports.invoice_repository import InvoiceRepository
from billing_service.adapters.db.models import InvoiceRow  # OK: adapters can import models

class PostgresInvoiceRepository(InvoiceRepository):
    def save(self, invoice: Invoice) -> None: ...
    def get_by_id(self, invoice_id: str) -> Invoice: ...
```

See [ADR-0013](../adr/ADR-0013-hexagonal-architecture-standard.md) for the full
hexagonal constraint specification.

#### ADR gate block

```
adr_gate: structural change detected but no ADR found in staged files.
Hint: commit docs/adr/ADR-NNNN-<slug>.md to the 'adrs' branch first,
      then create a feature branch and reference the ADR.
```

This gate blocks any commit that modifies Python, shell, or workflow files without a
corresponding ADR. The correct fix is to write the ADR first (see the ADR-first workflow
below). Do not use `--no-verify`. If the change is genuinely trivial (renaming a
variable, fixing a typo in a docstring), use the explicit bypass token in the commit
message:

```bash
git commit -m "fix(domain): correct typo in docstring [skip-adr]"
```

The bypass is logged to `.adr-gate-bypasses.log` and emitted as a telemetry event
for audit. On `hotfix/*` branches, the gate is automatically exempt
([ADR-0068](../adr/ADR-0068-adr-gate-hotfix-exemption-and-precommit-enforcement.md)).

#### check_public_safety block

```
check_public_safety: potential secret detected in staged diff
  src/billing_service/adapters/http/client.py:12: API_KEY = "sk-live-..."
```

Remove the secret from the code. Use environment variables instead:

```python
# WRONG
API_KEY = "sk-live-abc123xyz"

# CORRECT
import os
API_KEY = os.getenv("PAYMENT_API_KEY")
```

Then add the variable name to `.env` scaffold (empty value), commit the corrected code,
and store the real value in your secrets manager.

---

## Pre-push Gate

The pre-push hook runs the full pytest suite before any push is accepted
([ADR-0069](../adr/ADR-0069-pytest-pre-push-gate.md)).

```bash
git push origin feature/add-invoice-export
# Runs: pytest tests/ -q
# If any test fails, the push is blocked.
```

Fix failing tests before pushing:

```bash
pytest tests/ -x --tb=short  # Stop on first failure, show traceback
pytest tests/unit/test_invoice.py::test_specific_case -v  # Run one test
```

---

## The ADR-First Branch Workflow

Every structural code change must be preceded by an Architecture Decision Record
committed to the `adrs` ledger branch. The `adrs` branch is permanent — it never
merges into `main` or `staging`. It is a chronological ledger of all architectural
decisions.

### Full workflow step by step

**Step 1 — Switch to the adrs ledger branch**

```bash
git checkout adrs
git pull origin adrs  # ensure you are up to date
```

**Step 2 — Determine the next ADR number**

```bash
cat docs/adr/index.md | grep "ADR-" | tail -5
# ADR-0090: Use stateless tax calculation for horizontal scaling
# Next: ADR-0091
```

**Step 3 — Create the ADR file**

```bash
cornerstone adr new "Switch database driver to asyncpg"
# Created: docs/adr/ADR-0091-switch-database-driver-to-asyncpg.md
```

Edit the file. Required sections:

```markdown
# ADR-0091 — Switch database driver to asyncpg

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2026-05-14 |
| **Deciders** | <your-name> |

## Context

[What problem are you solving? What constraints apply?]

## Decision

[What did you decide to do?]

## Consequences

### Positive
- [Benefit 1]

### Negative
- [Tradeoff 1]
```

**Step 4 — Commit the ADR to the adrs branch**

```bash
git add docs/adr/ADR-0091-switch-database-driver-to-asyncpg.md
git add docs/adr/index.md  # update the index too
git commit -m "docs(adr): ADR-0091 switch database driver to asyncpg"
git push origin adrs
```

**Step 5 — Create the feature branch from staging**

```bash
git checkout staging
git pull origin staging
cornerstone flow feature start ADR-0091-asyncpg-driver
# Created: feature/ADR-0091-asyncpg-driver
```

**Step 6 — Implement and commit**

Now the ADR gate will see ADR-0091 in the `adrs` branch log when it checks. The
pre-commit hook passes because the ADR is committed (the gate queries `git log adrs`
for ADR files matching the change scope).

```bash
# Implement the change
git add src/billing_service/adapters/db/
git commit -m "feat(db): switch to asyncpg driver (ADR-0091)"
```

**Step 7 — Open a PR to staging**

```bash
cornerstone flow feature publish ADR-0091-asyncpg-driver
gh pr create \
  --base staging \
  --title "feat(db): switch to asyncpg driver" \
  --body "Implements ADR-0091. Closes #issue-42."
```

CI runs automatically. If all gates pass and SonarQube is green, the PR is ready to
merge.

### Hotfix workflow (ADR-0068 exemption)

For emergency production fixes, the `hotfix/*` branch is exempt from the ADR gate.
Write the ADR retroactively within 24 hours of the fix:

```bash
# Fix the production issue
git checkout main
git pull origin main
cornerstone flow hotfix start 0.53.5

# Make the fix
git commit -m "fix(export): correct null pointer in CSV writer"

# Merge to main and staging
cornerstone flow hotfix finish 0.53.5

# Write the ADR retroactively (within 24 hours)
git checkout adrs
cornerstone adr new "Null guard for CSV writer export"
# Commit and push to adrs branch
```

All hotfix branch bypasses are recorded in `.adr-gate-bypasses.log`:

```
2026-05-14T10:32:00Z | branch=hotfix/0.53.5 | file=src/billing_service/adapters/csv.py | bypass=branch-exempt
```

---

## GitOps Branch Strategy

```
main  ←── staging  ←── feature/*, fix/*, chore/*, docs/*
 ^                          (PR to staging; CI gates)
 |
 └── hotfix/*  (emergency; direct to main + back-merge to staging)

adrs  (permanent ledger; never merges anywhere)
```

| Branch | Purpose | Who merges here |
|---|---|---|
| `main` | Production. Tagged with semver. | release/* and hotfix/* only |
| `staging` | Pre-production integration. | feature/*, fix/*, chore/*, docs/*, release/* |
| `feature/<slug>` | Feature development. | Developer, via PR to staging |
| `hotfix/<version>` | Emergency production fix. | Developer, via `cornerstone flow hotfix finish` |
| `release/<version>` | Release preparation. | Developer, via `cornerstone flow release finish` |
| `adrs` | ADR ledger. Permanent. | Developer, direct push (no PR needed) |

---

## CI Pipeline

The CI pipeline runs on every push and every PR to `staging` or `main`.

### Jobs (in order)

**1. policy-gates**

```yaml
# Runs: tools/enforce_gitflow.py, tools/enforce_semver.py,
#        tools/check_adr_coverage.py, tools/check_atomic_commit.py
```

Blocks if:
- Branch name does not follow Gitflow conventions.
- Version in `pyproject.toml` does not follow semver.
- A commit modifies structural files without a corresponding ADR in the commit or in the
  `adrs` branch log.
- A single commit contains unrelated logical changes (atomic commit policy,
  [ADR-0014](../adr/ADR-0014-atomic-commit-policy.md)).

**2. public-safety**

Runs `tools/check_public_safety.py --mode all` on the full repository. Checks for:
- API keys, tokens, passwords in any file.
- PII (email addresses, phone numbers, tax IDs) in committed code.
- Internal hostnames or IP addresses.

**3. test**

```bash
pytest --cov=<package> --cov-report=xml
ruff check <package>/ tools/ tests/
mkdocs build --strict  # Fails on broken links
```

Produces six SonarQube input reports: bandit, flake8, mypy, pylint, ruff, pytest-cov.

**4. roundtrip**

Generates a project from each of the 8 starters in a temporary directory and runs
all pre-commit hooks and the test suite inside that generated project. This ensures
every starter remains valid after any changes to templates or the `common/` overlay.

**5. sonar (PR scope)**

Uploads the six reports to SonarQube. Opens GitHub issues for any findings above the
configured severity threshold, via the `sonar-gh-sync.yml` workflow
([ADR-0067](../adr/ADR-0067-sonarqube-github-issues-sync.md)).

### On push to main (build.yml)

A separate `build.yml` workflow runs the SonarQube Quality Gate with a 5-minute
timeout. If the gate fails, the merge to `main` is blocked. This is the final line of
defense before production.

---

## SonarQube Integration

Cornerstone uses a self-hosted SonarQube instance
([ADR-0027](../adr/ADR-0027-sonarqube-self-hosted-quality-gate.md)).

### Configuration

`sonar-project.properties` in the project root:

```properties
sonar.projectKey=<org>_<project-slug>
sonar.projectName=<project-name>
sonar.sources=src/
sonar.tests=tests/
sonar.python.coverage.reportPaths=coverage.xml
sonar.python.bandit.reportPaths=reports/bandit.json
sonar.python.flake8.reportPaths=reports/flake8.txt
sonar.python.mypy.reportPaths=reports/mypy.txt
sonar.python.pylint.reportPaths=reports/pylint.txt
sonar.python.ruff.reportPaths=reports/ruff.json
```

### Running SonarQube locally

```bash
# Generate all reports first
bandit -r src/ -f json -o reports/bandit.json
flake8 src/ --output-file=reports/flake8.txt
mypy src/ --txt-report reports/mypy-report/ 2> reports/mypy.txt
pylint src/ --output-format=json > reports/pylint.txt
ruff check src/ --output-format=json > reports/ruff.json
pytest --cov=src --cov-report=xml

# Then run the scanner (requires sonar-scanner in PATH)
sonar-scanner \
  -Dsonar.host.url=https://sonar.<your-org>.com \
  -Dsonar.token=$SONAR_TOKEN
```

### Syncing SonarQube issues to GitHub

The `sonar-gh-sync.yml` workflow polls SonarQube for issues above `MAJOR` severity
and creates GitHub issues tagged `sonarqube`. This keeps the issue backlog visible
without requiring developers to log into SonarQube directly.

---

## Telemetry: Instrumenting a New Skill

Cornerstone telemetry is opt-in: if `AGENTIC_TELEMETRY_URL` is not set, all
instrumentation is a no-op with zero overhead. When the URL is set, events are fired
and forgotten via a background thread with a 3-second timeout.

### The two primary decorators

Both decorators live in `.telemetry/decorators.py` (present in every generated project
via the `common/` overlay).

#### `@skill_span`

Use this on functions that invoke an agent skill:

```python
from .telemetry.decorators import skill_span

@skill_span(
    skill_name="tax-calculator",
    skill_path=".agents/skills/domain/tax-calculator"
)
def run_tax_calculation(invoice: Invoice, provider: str = "gemini") -> TaxResult:
    """
    Invokes the tax-calculator skill to compute tax on a given invoice.

    The @skill_span decorator fires a `skill.invoked` event containing:
    - skill_name, skill_path
    - duration_ms
    - provider (LLM provider used)
    - success (True/False)
    - error_message (if success=False)
    """
    # your skill invocation logic
    ...
```

The decorator wraps the function, measures wall-clock duration, catches exceptions,
and posts a `skill.invoked` event to the telemetry receiver.

#### `@tool_span`

Use this on functions that call external tools (bash commands, MCP tool invocations,
database queries):

```python
from .telemetry.decorators import tool_span

@tool_span(
    tool_name="squit-execute-query",
    tool_path="integrations/squit/execute_query"
)
def run_squit_query(query: str, database: str) -> list[dict]:
    """
    Executes a query against the SQUIT MCP server.

    The @tool_span decorator fires a `tool.executed` event containing:
    - tool_name, tool_path
    - duration_ms
    - success (True/False)
    - input_tokens, output_tokens (if available)
    - model (if an LLM call is involved)
    """
    ...
```

### Tracking knowledge events

When a skill creates or uses a knowledge artifact, emit the corresponding event
directly using the helper functions:

```python
from .telemetry.decorators import track_knowledge_created, track_knowledge_used

# When a new FINDINGS.md entry is written:
track_knowledge_created(
    kind="finding",
    path="docs/findings/FINDINGS.md#F-042",
    sha="abc123"  # git SHA of the commit that wrote the entry
)

# When a skill reads from the KDB:
track_knowledge_used(
    kind="kdb_query",
    path="wiki/kb-0023.md",
    context={"query": "tax calculation pattern", "score": 0.91}
)
```

### Firing a CI event

The `emit-event` CLI command is used by GitHub Actions workflows to record CI runs:

```yaml
# .github/workflows/ci.yml
- name: Record CI run
  if: always()
  run: |
    cornerstone emit-event \
      --event-type ci.run \
      --project-slug ${{ github.event.repository.name }} \
      --payload '{
        "branch": "${{ github.ref_name }}",
        "result": "${{ job.status }}",
        "workflow": "ci",
        "sha": "${{ github.sha }}",
        "duration_s": ${{ steps.timer.outputs.duration }}
      }'
  env:
    AGENTIC_TELEMETRY_URL: ${{ secrets.AGENTIC_TELEMETRY_URL }}
```

### Enabling telemetry in a project

Set `AGENTIC_TELEMETRY_URL` in your `.env` (populated locally) or as a GitHub Actions
secret:

```bash
# .env (local, not committed)
AGENTIC_TELEMETRY_URL=https://telemetry.<your-org>.com
```

For community / self-hosted mode, deploy the receiver from `services/observability/`:

```bash
cd services/observability/
docker compose up -d
# Exposes POST /v1/events on port 8080
```

### Debugging telemetry

To see events being fired without a receiver:

```bash
AGENTIC_TELEMETRY_DEBUG=1 AGENTIC_TELEMETRY_URL=http://localhost:8080 \
  python3 -c "
from .telemetry.client import post_event
from .telemetry.schema import build_event
e = build_event('skill.invoked', 'my-project', 'my-user', {'skill': 'test'})
post_event(e)
"
# Should print the event JSON to stderr
```

---

## Event Schema

Every telemetry event follows this envelope schema (`.telemetry/schema.py`):

```json
{
  "event_type": "skill.invoked",
  "project_slug": "billing-service",
  "github_username": "jane-dev",
  "schema_version": "1.0",
  "event_ts": "2026-05-14T10:32:00.000Z",
  "payload": {
    "skill_name": "tax-calculator",
    "skill_path": ".agents/skills/domain/tax-calculator",
    "duration_ms": 1247,
    "provider": "gemini",
    "success": true,
    "model": "gemini-1.5-flash",
    "input_tokens": 2341,
    "output_tokens": 412,
    "cost_usd": 0.0042
  }
}
```

**Supported event types:**

| Event type | Fired by | Key payload fields |
|---|---|---|
| `skill.invoked` | `@skill_span` | `skill_name`, `duration_ms`, `provider`, `success` |
| `tool.executed` | `@tool_span` | `tool_name`, `duration_ms`, `success` |
| `ci.run` | `cornerstone emit-event` (CI workflow) | `branch`, `result`, `workflow`, `sha` |
| `knowledge.used` | `track_knowledge_used()` | `kind`, `path`, `context` |
| `knowledge.created` | `track_knowledge_created()` | `kind`, `path`, `sha` |
| `project.generated` | `cornerstone new` | `starter`, `capabilities`, `version` |

---

## Reading the Observability Dashboard

The observability receiver (`services/observability/`) exposes a React dashboard at
`http://<receiver-host>:8080/dashboard` and a query API at `GET /v1/events`.

### Common queries

**Skills ranked by invocation count this week:**

```bash
curl "https://telemetry.<your-org>.com/v1/events?\
  event_type=skill.invoked\
  &from=2026-05-07T00:00:00Z\
  &to=2026-05-14T23:59:59Z\
  &group_by=payload.skill_name\
  &aggregate=count" | jq .
```

**CI pass rate by project:**

```bash
curl "https://telemetry.<your-org>.com/v1/events?\
  event_type=ci.run\
  &group_by=project_slug,payload.result\
  &aggregate=count" | jq .
```

**Cost burn rate by provider:**

```bash
curl "https://telemetry.<your-org>.com/v1/events?\
  event_type=skill.invoked\
  &group_by=payload.provider\
  &aggregate=sum:payload.cost_usd" | jq .
```

### Prometheus / Grafana

If you have a Grafana stack, connect it to the Prometheus remote-write exporter
bundled in `services/observability/exporters/prometheus.py`. Key metrics exported:

| Metric | Description |
|---|---|
| `cornerstone_skill_invocations_total` | Counter by `skill_name`, `project_slug`, `success` |
| `cornerstone_skill_duration_ms` | Histogram by `skill_name` |
| `cornerstone_tool_executions_total` | Counter by `tool_name`, `success` |
| `cornerstone_ci_runs_total` | Counter by `project_slug`, `result`, `workflow` |
| `cornerstone_cost_usd_total` | Counter by `provider`, `model`, `project_slug` |

---

## Bypass Audit Trail

Every bypass of any gate is logged and emitted as telemetry:

| Bypass | Log file | Telemetry event |
|---|---|---|
| `[skip-adr]` in commit message | `.adr-gate-bypasses.log` | `bypass.recorded` |
| `--allow-non-atomic` on commit-gate | `.atomic-commit-bypasses.log` | `bypass.recorded` |
| `[skip-gitops]` in shell command | `.gitops-gate.log` | `bypass.recorded` |
| `hotfix/*` branch (ADR-0068 exempt) | `.adr-gate-bypasses.log` | `bypass.recorded` |

Review the bypass logs periodically. A high bypass rate on `[skip-adr]` is a signal
that the ADR-first discipline is eroding and should be addressed in a team retrospective.

```bash
# Count ADR bypasses in the last 30 days
grep "$(date -d '30 days ago' +%Y-%m)" .adr-gate-bypasses.log | wc -l
```
