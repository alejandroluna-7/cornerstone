# ADR-0088: SonarQube Project Inscription — Template Fix and Auto-Provisioning

**Status:** accepted
**Deciders:** DeAcero Platform Team
**Date:** 2026-05-15

---

## Context and Problem Statement

ADR-0027 established a self-hosted SonarQube instance and wired scan jobs into every starter's
CI workflow. Three bugs were discovered that prevent projects from being correctly inscribed in
the SonarQube server (`snr.kronosb.com`):

1. **Single-brace Jinja2 substitution bug** — five starters (`base`, `cli`, `mcp`, `rtk`, `api`)
   use `{cookiecutter.project_slug}` (single braces) in `sonar-project.properties`. Cookiecutter
   delegates rendering to Jinja2, which requires `{{ variable }}` (double braces). Single-brace
   syntax is NOT substituted; it is emitted literally. Every project generated from these starters
   sends `{cookiecutter.project_slug}` as the SonarQube project key, causing all projects to
   collide into one entry on the server.

2. **`secrets.SONAR_HOST_URL` used instead of `vars.SONAR_HOST_URL`** — ADR-0078 mandates that
   non-sensitive configuration (URLs, hostnames) must be stored as GitHub Actions *variables*
   (`vars.*`), not secrets. `SONAR_HOST_URL` is a public URL; storing it as a secret is a
   governance violation and causes the CI guard condition `if: secrets.SONAR_TOKEN != ''` to be
   unreliable (GitHub secrets evaluate to empty string in fork PRs regardless of value).

3. **No idempotent project provisioning step** — if the SonarQube project does not exist when
   the first scan runs, the scan fails. There is no step that creates the project before scanning.

Additionally, the `api` starter has no SonarQube job in its `ci.yml` at all — a parity gap with
all other starters.

---

## Decision Drivers

- Zero project collisions on `snr.kronosb.com` — each generated project must have a unique key
- ADR-0078 compliance — non-sensitive config in `vars.*`, secrets only for credentials
- Idempotent CI — first scan must not fail due to missing server-side project registration
- Starter parity — all starters must have equivalent SonarQube coverage

---

## Considered Options

### Option A — Fix template substitution only

Fix the single-brace bug, leave provisioning and `vars.*` as separate follow-up.

**Rejected:** incomplete — the `secrets.SONAR_HOST_URL` violation is a governance issue that
must be resolved together; leaving it open risks being overwritten by `cornerstone update`.

### Option B — Fix template + vars, add manual provisioning guide

Fix both template and `vars.*`, document that operators must manually create SonarQube projects
before first CI run.

**Rejected:** manual steps in CI are operationally fragile. The API call is trivial and
idempotent; deferring it creates unnecessary toil.

### Option C — Fix template + vars + idempotent API provisioning (chosen)

Fix single-brace substitution in all affected starters, move `SONAR_HOST_URL` to `vars.*`,
add a `Provision SonarQube project` step that calls `POST /api/projects/create` before the
scan. The step exits 0 if the project already exists (HTTP 400 with "KEY_ALREADY_EXISTS").

**Chosen:** complete, idempotent, aligned with ADR-0078, and eliminates all three bugs atomically.

---

## Decision Outcome

**Chosen option: Option C.**

### Changes

**sonar-project.properties (5 starters: base, cli, mcp, rtk, api)**

```properties
# Before (broken — Jinja2 does not substitute single braces)
sonar.projectKey={cookiecutter.project_slug}
sonar.projectName={cookiecutter.project_name}

# After (correct)
sonar.projectKey={{ cookiecutter.project_slug }}
sonar.projectName={{ cookiecutter.project_name }}
```

**ci.yml sonarqube job (all starters with the job)**

```yaml
# Before
SONAR_HOST_URL: ${{ secrets.SONAR_HOST_URL }}

# After (vars.* for non-sensitive config per ADR-0078)
SONAR_HOST_URL: ${{ vars.SONAR_HOST_URL }}
```

**Guard condition (all starters)**

```yaml
# Before — unreliable (secrets always empty in fork PRs)
if: ${{ secrets.SONAR_TOKEN != '' }}

# After — secrets.SONAR_TOKEN stays as-is (it IS sensitive); vars.SONAR_HOST_URL is the tell
# The guard remains on SONAR_TOKEN because that's the actual credential gate.
# The job now uses vars.SONAR_HOST_URL for the URL only.
```

**New `Provision SonarQube project` step (all starters with sonarqube job)**

```yaml
- name: Provision SonarQube project
  env:
    SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
    SONAR_HOST_URL: ${{ vars.SONAR_HOST_URL }}
  run: |
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
      -u "${SONAR_TOKEN}:" \
      -X POST \
      "${SONAR_HOST_URL}/api/projects/create?name={{ cookiecutter.project_name }}&project={{ cookiecutter.project_slug }}")
    if [ "$HTTP_STATUS" -ne 200 ] && [ "$HTTP_STATUS" -ne 400 ]; then
      echo "SonarQube project provisioning failed (HTTP $HTTP_STATUS)"
      exit 1
    fi
    echo "SonarQube project ready (status: $HTTP_STATUS)"
```

HTTP 200 = created; HTTP 400 = already exists (idempotent); any other code = hard failure.

**api starter — add full sonarqube job to ci.yml**

The `api` starter's `ci.yml` lacked the `sonarqube` job entirely. It is added with the same
shape as all other starters, including the new provisioning step.

---

## Consequences

### Positive
- Projects are correctly inscribed with unique keys on `snr.kronosb.com`
- First CI run self-provisions the SonarQube project — zero manual setup
- ADR-0078 compliance restored across all starters
- `api` starter reaches parity with all other starters

### Negative
- The token used for scanning must have the `Provision Projects` global permission on the
  SonarQube server in addition to `Execute Analysis`. Operators must verify this when rotating
  the `SONAR_TOKEN`.
- `SONAR_HOST_URL` must be migrated from `secrets` to `vars` in every GitHub organisation /
  repository that already has it as a secret. This is a one-time operator action.

### Neutral
- `build.yml` parity gap (only `base` and `rtk` have it) is out of scope for this ADR.
  Tracked separately.

---

## Implementation

Files changed:
- `cornerstone/data/starters/{base,cli,mcp,rtk,api}/{{cookiecutter.project_slug}}/sonar-project.properties`
- `cornerstone/data/starters/{base,cli,mcp,rtk,api,agents,archaeology,pipeline}/{{cookiecutter.project_slug}}/.github/workflows/ci.yml`
- `cornerstone/data/starters/{base,rtk}/{{cookiecutter.project_slug}}/.github/workflows/build.yml`
