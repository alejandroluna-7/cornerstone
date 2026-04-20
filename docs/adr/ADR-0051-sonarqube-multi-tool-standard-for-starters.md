# ADR-0051: SonarQube Multi-Tool Configuration Standard for Starter Templates

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Architect (Claude)
**Date:** 2026-04-14
**Technical Story:** Audit finding — starter templates ship either no SonarQube (`api`), outdated action versions (`cli`, `mcp`, `pipeline` use v4 vs Cornerstone's v6), or coverage-only quality data (all templates). SonarQube quality gate decisions made on coverage alone miss the majority of code quality signal that Cornerstone's own setup captures.

---

## Context and Problem Statement

Cornerstone's own SonarQube configuration feeds six quality tool reports into the scanner: bandit (security), flake8 (style/error), mypy (type safety), pylint (code quality), ruff (fast lint), and coverage (test completeness). Generated project templates currently feed only `coverage.xml`, meaning SonarQube quality gates for DeAcero team projects operate on ~1/6 of the available signal. Additionally, the `api` starter has no SonarQube stage at all, and three starters use SonarQube action v4 while Cornerstone uses v6. **What is the standard SonarQube configuration that all Cornerstone-generated projects must ship?**

---

## Decision Drivers

- A quality gate that operates on incomplete signal is not a quality gate — it is a coverage gate. DeAcero's standard requires security, type safety, and code quality signal, not just test coverage.
- Inconsistent SonarQube action versions across starters creates silent behavioral divergence; pinning to a single version ensures consistent scan behavior.
- The `api` starter has no SonarQube stage at all — a complete governance gap for a template type that is likely to be used for externally-facing services (highest security scrutiny required).
- SonarQube configuration (`sonar-project.properties`) is a structured file; generating it from a cookiecutter template is straightforward and adds no complexity to template maintainability.
- All six tools (bandit, flake8, mypy, pylint, ruff, pytest-cov) are already declared in Cornerstone starters' `pyproject.toml` dev dependencies — their report generation is already set up; only the SonarQube feed is missing.

---

## Considered Options

- **Option 1 — Full multi-tool SonarQube configuration in all starters (parity with Cornerstone)**
  All starters generate reports for all six tools and feed them into SonarQube. Action pinned to v6. `api` starter gets a SonarQube stage.

- **Option 2 — Coverage-only SonarQube (status quo, normalized)**
  Standardize all starters on coverage-only, update action to v6 across the board, add SonarQube to `api`. Simpler CI YAML.

- **Option 3 — SonarQube optional via cookiecutter variable**
  Add a `{{cookiecutter.enable_sonarqube}}` boolean. Teams that want full SonarQube configure it; others get no SonarQube job. Quality becomes opt-in.

---

## Decision Outcome

**Chosen option: Option 1 — Full multi-tool SonarQube configuration in all starters.**

Because: ADR-0049 mandates governance delivery — a quality gate operating on 1/6 of the available signal is not delivering governance, it is performing governance theater. All six tools are already declared as dev dependencies in generated projects and already run during the `test` CI job. Adding their report output as SonarQube inputs is minimal CI YAML change with maximum quality signal gain. Option 2 normalizes an inadequate configuration. Option 3 violates ADR-0049 (opt-in governance is not governance).

### Positive Consequences

- SonarQube quality gate for all DeAcero generated projects operates on full signal from day one.
- Security scanning (bandit) in every generated project's quality gate — critical for DeAcero's modernization context where AI-generated code may introduce vulnerabilities.
- Type safety (mypy) and code quality (pylint) findings visible in SonarQube dashboard for all DeAcero teams.
- Consistent SonarQube action version (v6) eliminates silent behavioral divergence across starters.
- `api` starter gains SonarQube quality gate — appropriate for externally-facing services.

### Negative Consequences

- CI YAML for the `test` job must be extended to write report files in addition to running tools (e.g., `bandit -f json -o reports/bandit.json`, `ruff check --output-format json > reports/ruff.json`).
- `reports/` directory must be created in CI and excluded from coverage/gitignore as appropriate.
- Teams that want to disable a specific tool (e.g., pylint) must modify the template CI — friction for intentional divergence.

---

## Standard Configuration

### SonarQube Action Version

All starters must use: `sonarsource/sonarqube-scan-action@v6`
Quality gate action: `SonarSource/sonarqube-quality-gate-action@v1`

### `sonar-project.properties` Template

```properties
sonar.projectKey={{cookiecutter.project_slug}}
sonar.projectName={{cookiecutter.project_name}}
sonar.sources=src
sonar.tests=tests
sonar.language=py
sonar.python.version=3.11

# Quality tool reports
sonar.python.coverage.reportPaths=coverage.xml
sonar.python.bandit.reportPaths=reports/bandit.json
sonar.python.flake8.reportPaths=reports/flake8.txt
sonar.python.mypy.reportPaths=reports/mypy.txt
sonar.python.pylint.reportPaths=reports/pylint.txt
sonar.python.ruff.reportPaths=reports/ruff.json

# Exclusions
sonar.exclusions=**/migrations/**,**/__pycache__/**,**/tests/**
sonar.coverage.exclusions=**/tests/**,**/migrations/**
```

### CI Job Extension

The `test` job must generate all reports before the `sonar` job runs:
```yaml
- name: Generate quality reports
  run: |
    mkdir -p reports
    .venv/bin/bandit -r src -f json -o reports/bandit.json || true
    .venv/bin/ruff check src --output-format json > reports/ruff.json || true
    .venv/bin/flake8 src --output-file reports/flake8.txt || true
    .venv/bin/mypy src --no-error-summary 2>&1 > reports/mypy.txt || true
    .venv/bin/pylint src --output-format=text > reports/pylint.txt || true
```

Note: `|| true` is intentional — individual tool failures are reported to SonarQube as findings, not as CI job failures. The SonarQube quality gate is the authoritative pass/fail signal.

### Conditional Execution

SonarQube stages remain conditional on `vars.SONAR_HOST_URL` being set (consistent with Cornerstone's own CI). This allows teams without a SonarQube instance to use the templates without CI failures, while teams with SonarQube get full quality gate enforcement.

---

## Pros and Cons of the Options

### Option 1 — Full multi-tool SonarQube

- Good, because quality gate has full signal (security, types, quality, coverage)
- Good, because all tools already run; only report output is added
- Good, because consistent with Cornerstone's own quality standard
- Bad, because CI YAML is longer
- Bad, because teams intentionally skipping a tool must modify CI

### Option 2 — Coverage-only, standardized

- Good, because simpler CI YAML
- Bad, because SonarQube decisions are made on 1/6 of available signal
- Bad, because security findings (bandit) are invisible to the quality gate

### Option 3 — Optional SonarQube via cookiecutter variable

- Good, because teams have full control
- Bad, because governance becomes opt-in — violates ADR-0049
- Bad, because DeAcero's quality standard becomes inconsistent across teams

---

## Links

- Implements ADR-0049 (templates as governance delivery vehicle)
- Follows ADR-0027 (SonarQube self-hosted quality gate)
- Coordinated with ADR-0050 (policy-gate parity — same `test` job that generates quality reports)
- Relates to ADR-0007 (OWASP CI/CD security posture — bandit security scanning)
