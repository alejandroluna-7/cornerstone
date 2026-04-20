# ADR-0046 — Align `status` optional-check behavior with `doctor`

**Date:** 2026-04-14
**Status:** Accepted
**Deciders:** Claude (TPM), 360° Arsenal Audit

---

## Context

`cornerstone status` and `cornerstone doctor` both inspect project health but disagree on two optional checks:

| Check | `doctor` behavior | `status` behavior before this ADR |
|---|---|---|
| Missing `.env` | `! .env file missing (optional but recommended)` → exits 0 | `✗ Environment` → exits 1 |
| No `AGENTIC_TELEMETRY_URL` set | Not checked | `✗ Observability Service` → exits 1 |

Running `doctor` after `status` shows contradictory results even though the underlying state is identical. This erodes trust in both commands.

## Decision

Align `status._check_env` and `status._check_observability` with `doctor`'s view that both are **optional**:

1. **`.env` missing** → `status` returns `True` (optional, same as `doctor`). If `.env` exists but required keys are absent, it still returns `False`.
2. **`AGENTIC_TELEMETRY_URL` not configured** → `status` returns `True`. Only probe the endpoint when a URL is actually set; treat an unconfigured URL as "not deployed yet", not a failure.

## Consequences

- `cornerstone status` and `cornerstone doctor` now agree when `.env` is absent and observability is not configured.
- Projects that deliberately omit telemetry (internal dev, air-gapped) no longer show persistent `✗` on every `status` run.
- If `.env` exists but is misconfigured, `status` still catches it.
- If `AGENTIC_TELEMETRY_URL` is set but the service is unreachable, `status` still fails correctly.

## Alternatives Considered

- **Add `✗` to doctor** — stricter but would break `doctor` for clean dev environments with no `.env`.
- **Document the difference only** — deferred to this ADR but not the right long-term fix; two commands should not disagree on facts.
