# ADR-0102: Vertex AI as Credential Backend for Issue Triage Heartbeat

**Status:** Accepted
**Deciders:** Cornerstone Platform Team
**Date:** 2026-05-20

---

## Context and Problem Statement

ADR-0101 implemented the issue triage heartbeat using `anthropic.Anthropic()` which requires an `ANTHROPIC_API_KEY` GitHub Actions secret. The team has decided to route Claude API calls through Google Cloud Vertex AI instead, which uses GCP service account credentials rather than Anthropic-issued API keys.

This is an authentication backend change with the following implications:
- Different SDK client (`AnthropicVertex` vs `Anthropic`)
- Different model ID format (`claude-haiku@20241022` vs `claude-haiku-4-5-20251001`)
- GCP credentials in GitHub Actions via a `GCP_SA_KEY` secret (service account JSON)
- No `ANTHROPIC_API_KEY` needed anywhere in the CI pipeline

---

## Decision

Replace `anthropic.Anthropic()` with `anthropic.AnthropicVertex()` in `tools/triage_issue.py`.

### Credential flow in GitHub Actions

1. `GCP_SA_KEY` secret holds the base64-encoded service account JSON key
2. The workflow writes the key to a temp file and sets `GOOGLE_APPLICATION_CREDENTIALS`
3. `AnthropicVertex` picks up ADC automatically — no explicit token passing

### Model ID mapping

| Context | Model ID |
|---------|---------|
| Direct Anthropic API | `claude-haiku-4-5-20251001` |
| Vertex AI | `claude-haiku@20241022` |

### Why Vertex AI

- Consolidates AI spend under GCP billing (existing organizational account)
- No Anthropic-issued API key to rotate separately
- Service account follows least-privilege principle (Vertex AI User role only)
- Aligns with the planned LODGE service architecture which will run on GCP

---

## Consequences

- `tools/triage_issue.py` depends on `anthropic[vertex]` instead of bare `anthropic`
- `pyproject.toml` dev dependencies updated to `anthropic[vertex]`
- GitHub Actions workflow gains a GCP auth step before running the classifier
- Local testing requires `gcloud auth application-default login` (or a service account key)
- Vertex AI availability for Claude models must be confirmed in the chosen GCP region
