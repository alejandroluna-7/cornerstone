# ADR-0067: SonarQube → GitHub Issues Bidirectional Sync

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Sonnet 4.6 (agentic session)
**Date:** 2026-05-13
**Technical Story:** Manual inspection of SonarQube issues — no traceability to GitHub; developers lack visibility of quality gate failures in their workflow.

---

## Context and Problem Statement

Cornerstone's SonarQube instance (`snr.kronosb.com`, project `DAGENTIC-CornerStone`) accumulates quality issues (bugs, vulnerabilities, code smells) that are invisible to contributors unless they actively visit the SonarQube UI. How do we surface these issues in GitHub — the developers' primary workflow surface — and attribute them to the responsible commit author automatically?

---

## Decision Drivers

- Developers should not need to visit a separate tool to see quality debt they own.
- Attribution must be automatic: `git blame` at the issue's file/line, resolved to a GitHub `@login`.
- Syncing must be idempotent — re-running must not create duplicate issues.
- SonarQube analysis results (post-CI scan) must trigger a near-real-time update in GitHub.
- No credentials may be embedded in committed code; the tool must read from environment variables.

---

## Considered Options

1. **`tools/sonar_sync.py` + SonarQube Webhook → GitHub `repository_dispatch` → GH Action** (chosen)
2. SonarQube native GitHub integration (SonarQube PR decoration only)
3. Manual triage — developers periodically export SonarQube CSV and file issues by hand
4. Third-party SonarQube↔GitHub bridge service (e.g., Sonar GitHub App)

---

## Decision Outcome

**Chosen option:** Option 1 — `tools/sonar_sync.py` + webhook pipeline, because it keeps the sync logic in the repository (reviewable, versioned, testable), uses infrastructure already in place (VPS + GitHub Actions), and requires zero third-party SaaS dependencies.

### Positive Consequences

- Every SonarQube `OPEN` issue gets a corresponding GitHub issue with severity label, responsible `@mention`, and a `<!-- sq-key -->` idempotency marker.
- Re-running the script safely skips already-created issues.
- `git blame` at the issue line maps to a GitHub login — giving developers direct ownership signals.
- The webhook pipeline (`SonarQube → POST /gh-dispatch → repository_dispatch → GH Action`) fires automatically after each CI scan.
- The sync tool doubles as a one-shot bulk import for the existing backlog.

### Negative Consequences

- GitHub issues are a lagging view: closed SonarQube issues are not automatically closed in GitHub (requires a separate reconciliation pass, deferred).
- `git blame` attribution is best-effort: deleted files, auto-generated code, or large refactor commits may attribute to the wrong author; the issue body includes a fallback email.
- SonarQube webhooks fire per-analysis (not per-issue), so the receiver must call the issues API to find new/resolved issues since the last sync.

---

## Pros and Cons of the Options

### Option 1 — `tools/sonar_sync.py` + webhook pipeline

Script reads `SONAR_TOKEN` / `SONAR_HOST_URL` from env, pages the `/api/issues/search` endpoint, runs `git blame --porcelain` per issue, resolves the commit SHA to a GitHub login via `/repos/{owner}/{repo}/commits/{sha}`, and calls `gh issue create`. Idempotency key: `<!-- sq-key: {uuid} -->` HTML comment in the body. Webhook fires a GitHub `repository_dispatch` event which triggers a GH Action that runs the script with stored secrets.

- Good, because entirely self-hosted — no SaaS dependency.
- Good, because the script is version-controlled, testable, and auditable.
- Good, because `repository_dispatch` decouples the SonarQube webhook receiver from GitHub API calls.
- Bad, because requires a lightweight webhook receiver on the VPS (simple FastAPI endpoint or nginx redirect).
- Bad, because GitHub secondary rate limits require throttling (~1 issue/sec for bulk imports).

### Option 2 — SonarQube native GitHub PR decoration

SonarQube can comment on PRs with inline annotations. Does not create persistent GitHub issues. Requires SonarQube GitHub App installation.

- Good, because zero custom code.
- Bad, because only annotates PRs — no persistent issue tracker integration.
- Bad, because requires SonarQube GitHub App (SaaS dependency / org-level GitHub permission).
- Bad, because no `git blame` attribution beyond the PR author.

### Option 3 — Manual triage

Developers periodically export SonarQube issue CSVs and create GitHub issues by hand.

- Good, because no infrastructure needed.
- Bad, because does not scale (143 open issues currently; grows with each analysis).
- Bad, because attribution is manual and error-prone.

### Option 4 — Third-party bridge service

Tools like `sonarqube-issue-tracker-bridge` or Zapier-style automation.

- Good, because minimal configuration.
- Bad, because adds external SaaS dependency.
- Bad, because no `git blame` attribution — only SonarQube-assigned data.
- Bad, because not auditable or customisable.

---

## Implementation Notes

- **Script location:** `tools/sonar_sync.py`
- **Webhook receiver:** lightweight endpoint on `vps.kronosb.com` that forwards the SonarQube payload as a `repository_dispatch` event to GitHub.
- **GH Action:** `.github/workflows/sonar-gh-sync.yml` — triggered by `repository_dispatch` with event type `sonarqube-analysis-completed`.
- **Secrets needed:** `SONAR_TOKEN`, `SONAR_HOST_URL` (already configured), `GH_SYNC_TOKEN` (new — PAT with `issues:write`).
- **Idempotency:** search for `<!-- sq-key: {key} -->` before creating; skip if found.
- **Rate limiting:** 1-second sleep every 10 issues; GitHub secondary rate limit threshold is ~60 write ops/min.
- **Closed-issue reconciliation:** deferred to a future ADR — out of scope for initial implementation.
