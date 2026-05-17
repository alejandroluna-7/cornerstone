# ADR-0063: SonarQube Quality Gate Enforcement and Issue Automation

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-13 |
| **Supersedes** | — |
| **Related** | ADR-0036 (GitHub Branch Strategy), ADR-0029 (Context Routing) |

---

## Context

The SonarQube instance at `http://vps.kronosb.com:9000` (project `DAGENTIC-CornerStone`)
was reporting open coverage and quality failures, yet pull requests were still allowed to merge.

Two root causes were identified:

1. **`ci.yml` (PR gate):** The `sonar` job ran `sonarqube-scan-action` but had no
   `sonarqube-quality-gate-action` step. The scan uploaded results to SonarQube but never
   polled the gate result, so the CI job always succeeded regardless of quality status.

2. **`build.yml` (post-merge gate):** The `SonarQube Quality Gate` step existed but had
   `continue-on-error: true`, meaning GitHub always marked the step as passing and never
   failed the build.

Both workflows used inconsistent references for the Sonar host (`vars.SONAR_HOST_URL` vs
`secrets.SONAR_HOST_URL`). Since the host URL is not a secret, `vars.SONAR_HOST_URL` is
the correct reference; it also allows the condition `if: ${{ vars.SONAR_HOST_URL != '' }}`
to work correctly in `ci.yml`.

A third gap: no mechanism existed to surface SonarQube issues as GitHub Issues, so findings
accumulated in Sonar without being tracked in the team's primary task board.

---

## Decision

### 1. `ci.yml` — enforce quality gate on every PR

Add a `sonarqube-quality-gate-action` step immediately after the scan, without
`continue-on-error`. The job will fail (blocking merge) if the Sonar quality gate fails.
Guard both steps under `if: ${{ vars.SONAR_HOST_URL != '' }}` so the gate is skipped only
when Sonar is not configured (local development forks).

### 2. `build.yml` — remove the bypass

Remove `continue-on-error: true` from the existing quality gate step. Standardize the host
reference to `vars.SONAR_HOST_URL`.

### 3. `tools/sonar_to_github_issues.py` + `sonar-issues.yml` — automate issue creation

A Python script queries the SonarQube Web API for open/confirmed issues filtered to:
- Severity ≥ HIGH (BLOCKER, CRITICAL, HIGH) to avoid flooding the tracker
- `inNewCodePeriod=true` matching the project's new-code window

Before creating each GitHub issue the script checks for an existing open issue whose body
contains the SonarQube issue key (deduplication). Each GitHub issue carries a `sonarqube`
label and a machine-readable key in its body.

The workflow `sonar-issues.yml` triggers as a `workflow_run` after CI completes on
`main` or `staging`. It does NOT run on pull requests from forks to prevent credential
exposure.

---

## Alternatives Considered

| Option | Rejected because |
|---|---|
| Keep `continue-on-error: true`, rely on branch protection | Branch protection would need manual reconfiguration per environment; too fragile |
| Use SonarQube webhook to push to GitHub | Requires inbound network access to GitHub from the VPS; adds network dependency |
| Create issues for all severities | INFO/MINOR issues would flood the tracker; team agreed HIGH+ is the actionable threshold |
| Use a GitHub App instead of GITHUB_TOKEN | More complex setup; GITHUB_TOKEN with `issues: write` is sufficient for this use case |

---

## Consequences

**Positive**
- PRs to `main`/`staging` are blocked when SonarQube quality gate fails (coverage or
  security/reliability thresholds).
- New SonarQube findings are automatically tracked as GitHub issues with deduplication.
- The host URL is consistently referenced as a repository variable, not a secret.

**Negative / Risks**
- If the SonarQube server is unreachable the PR gate will stall until the `timeout-minutes`
  on the quality gate action expires (default 5 min). This is acceptable — unreachable Sonar
  is a signal that infra is broken.
- GitHub branch protection must explicitly list the `SonarQube Quality Gate` check as
  required on `main` and `staging`. Without this step the workflow fix is insufficient
  to block merges via the GitHub UI.
