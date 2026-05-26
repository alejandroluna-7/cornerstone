# ADR-0104 — STRIDE Threat Modeling for Security-Critical Flows

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2026-05-21 |
| **Deciders** | Engineering Platform |

## Context

Cornerstone handles OAuth tokens, JWTs, shell execution (cookiecutter hooks), LLM-mediated eval scoring, and agent-to-agent knowledge ingestion. Issue #342 (FM-09) identifies the absence of any formal threat model as a critical risk: no compliance posture is achievable without one, and the system's attack surface spans public internet (Crisol Gateway), local developer machines (CLI bootstrap), and organizational shared infrastructure (KDB/Keystone).

STRIDE is the industry-standard methodology for systematically enumerating threats against data flows: Spoofing, Tampering, Repudiation, Information disclosure, Denial of Service, Elevation of privilege. MITRE ATT&CK provides adversary technique labels for cross-referencing with external threat intelligence.

Four flows carry the highest residual risk and cover all inter-system trust boundaries in the v1.x architecture:

| Flow | Diagram | Primary risk surface |
|------|---------|---------------------|
| F1 — Crisol Gateway Auth | `docs/architecture/crisol_gateway.mermaid` | Public internet, JWT chain, CEL RBAC |
| F2 — CS Server Bootstrap | `docs/architecture/bootstrap.mermaid` | GitHub PAT handling, cookiecutter hooks |
| F3 — Learning Protocol / KDB | `docs/architecture/learning_protocol_kdb.mermaid` | Adversarial content ingestion, RBAC scope |
| F4 — Skills Sync Eval Gate | `docs/architecture/skills_sync_eval_gate.mermaid` | Supply chain (agents_repo), LLM eval oracle |

## Decision

Adopt STRIDE as the security methodology for Cornerstone. Document findings in `docs/architecture/threat_model.md`, with each threat carrying one of three dispositions:

- **Mitigated** — a control already in place reduces the risk to acceptable level.
- **Accepted** — risk is understood, documented, and consciously accepted by Engineering Platform.
- **Transferred** — risk is owned by an external component or team (e.g., IdP, GitHub, Gemini API SLA).

The threat model is a living document: re-run STRIDE whenever a new flow crosses a trust boundary (new MCP backend, new starter capability, new LODGE endpoint). Compliance postures (SOC 2, ISO 27001) require that the threat model be reviewed at minimum annually or after significant architectural change.

MITRE ATT&CK technique IDs are annotated on threats where a specific technique applies, to enable future red-team prioritization.

## Consequences

- Issue #342 (FM-09 — no threat model) is resolved with this ADR + `docs/architecture/threat_model.md`.
- The LODGE webhook receiver (issue #387) inherits this methodology; its specific threat analysis lives in `services/lodge/THREATS.md`.
- Accepted risks must be tracked as open GitHub issues. Any accepted risk that fires in production must trigger an incident review and re-evaluation.
- New features touching OAuth, JWT, secret handling, or shell execution must include a STRIDE section in their ADR before implementation.
