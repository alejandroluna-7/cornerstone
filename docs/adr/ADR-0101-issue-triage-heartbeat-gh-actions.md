# ADR-0101: GitHub Actions Issue Triage Heartbeat

**Status:** Accepted
**Deciders:** Cornerstone Platform Team
**Date:** 2026-05-20

---

## Context and Problem Statement

Cornerstone now has a formal five-tier prioritization framework (`docs/priorities.md`) covering 46 open issues. New issues opened after the initial triage will arrive without a `priority:tN` label, creating blind spots in sprint planning and governance visibility.

A lightweight classification agent is needed that:
1. Fires on every new GitHub issue
2. Applies the same framework used during manual triage
3. Produces a label + rationale comment so humans can review or override

Two deployment targets were evaluated:

| Option | Pros | Cons |
|--------|------|------|
| **VPS LODGE service** | Always-on, webhook-driven, full LODGE capability | Blocked by #334 (no deployment artifact), #335 (RBAC unimplemented), #342 (no threat model), #53 (live secret in history) — 4 T1/T2 blockers |
| **GitHub Actions workflow** | Zero new infra, uses existing GH secrets, auditable, reversible | Runs per-issue (seconds), not per-second; adds ~30s latency |

Deploying the VPS option before resolving those blockers would ship a broken security promise and bypass the governance posture that Cornerstone enforces in generated projects (dogfooding violation).

---

## Decision

Implement the triage heartbeat as a GitHub Actions workflow (`on: issues: types: [opened]`) backed by a standalone Python classifier (`tools/triage_issue.py`).

### Classifier design

- Model: `claude-haiku-4-5-20251001` — Tier-2 routing (isolated function, known pattern, classification < 30% complexity)
- System prompt: the full `docs/priorities.md` framework as authoritative context
- Output contract: `{"tier": <1-5>, "rationale": "<160-char sentence>"}` — JSON-only, no markdown
- Side effects via `gh` CLI: add `priority:tN` label + post rationale comment

### Why not LODGE yet

The VPS option is the correct long-term home. Three tracking issues capture that path:
- `feat(lodge): bootstrap minimal LODGE service at services/lodge/` — dependency on #334
- `feat(lodge): GitHub webhook receiver for issue triage` — migration target from this PoC
- `security(lodge): threat model + webhook signature verification` — dependency on #342

This ADR will be superseded when the LODGE migration lands.

---

## Consequences

- **Immediate:** Every new issue gets a `priority:tN` label within ~30 seconds of opening, with a machine-readable rationale that humans can override.
- **Cost:** ~100–200 input tokens per issue (Haiku pricing); negligible at current issue velocity.
- **Reversibility:** Disabling the workflow is a single-file edit with no infrastructure side effects.
- **Auditability:** All triage decisions appear as GitHub comments, permanently visible in issue history.
- **Migration path:** When LODGE is ready, the workflow is replaced by a GitHub webhook pointing at `services/lodge/`; `tools/triage_issue.py` is reused as the classifier module.
