# ADR-0066: Cornerstone Community Edition — Public Safety Enforcement

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-13 |
| **Supersedes** | — |
| **Related** | ADR-0063 (SonarQube Quality Gate), ADR-0007 (OWASP CI/CD Posture) |

---

## Context

Cornerstone is being prepared for public release as **Community Edition — Beta V1**.
A pre-publication audit of the repository identified several categories of sensitive data
committed to tracked files:

1. **Internal IP addresses** — VPS/observability server and worker node IPs
   (tracked as `<VPS_IP>` and `<WORKER_IP>` going forward)
2. **Internal hostnames** — SSH tunnel host and internal SQUIT API endpoint
   (tracked as `<TUNNEL_HOST>` and `<SQUIT_MCP_URL>` going forward)
3. **Strategic business intelligence** — DeAcero infrastructure metrics (repo counts, LOC,
   budget figures, legacy system counts) present in `README.md`, `docs/`, and ADRs
4. **DeAcero-specific skills** — the `squit` skill embeds internal endpoints and data volumes

The risk is not only the current state but **future state**: any agent or developer working on
the repo could inadvertently re-introduce sensitive data in documentation, ADRs, or skill files.
A one-time cleanup without automated enforcement provides no lasting protection.

---

## Decision

### 1. `tools/check_public_safety.py` — canonical scanner

A standalone Python script (stdlib-only) defines the canonical list of forbidden patterns
and scans either staged files (pre-commit) or all tracked files (CI / manual audit).
The pattern list is the single source of truth — updating it updates both the local hook
and the CI gate simultaneously.

Forbidden pattern categories:
- **IP addresses:** internal VPS and worker IPs
- **Internal hostnames:** SSH tunnel hosts, internal API endpoints
- **Business intelligence:** financial figures, infrastructure counts that are DeAcero-specific

### 2. Pre-commit hook `check-public-safety`

Registered in `.pre-commit-config.yaml` as a `local` hook. Runs on every `git commit`
against staged files. Blocks the commit and prints the violation with `file:line` context.
This is the first line of defence — catches issues before they enter git history.

### 3. CI job `public-safety`

A dedicated job in `.github/workflows/ci.yml` that runs `check_public_safety.py --mode all`
against the full working tree on every PR and push to `main`/`staging`.
Positioned before `test` so it fails fast without consuming test infrastructure.
This is the second line of defence — catches anything that bypassed the pre-commit hook.

### 4. `.gitignore` additions

`.claude/settings.local.json` and `.claude/settings.local.json.bak` added to `.gitignore`.
These files contain agent session history including approved Bash commands, which may
accumulate sensitive commands over time.

---

## Alternatives Considered

| Option | Rejected because |
|---|---|
| One-time manual cleanup, no automation | No protection against re-introduction; first bad commit from a new contributor breaks it |
| `detect-secrets` pre-commit hook | Catches credential patterns well but not domain-specific business intelligence (budget figures, counts) |
| GitHub secret scanning (built-in) | Only available once repo is public; doesn't cover business intelligence patterns |
| Separate "community" branch | Divergence from `main`; doubles maintenance burden |

---

## Consequences

**Positive**
- Any agent or developer attempting to commit a forbidden pattern is blocked locally before
  the data enters git history.
- CI provides a backstop: even if `--no-verify` is used to skip the pre-commit hook, the
  CI gate prevents the data from landing in `main` or `staging`.
- The pattern list in `tools/check_public_safety.py` is auditable and version-controlled —
  extending it for new sensitive data requires a PR, which means a review.

**Negative / Risks**
- False positives are possible if documentation legitimately discusses IP addressing
  in a generic context. The `--exclude` flag and per-file suppressions (`# nosafety`) are
  available to handle these cases.
- The tool only scans text files. Binary files (images, PDFs, ZIPs) are excluded and
  must be reviewed manually before each public release.
