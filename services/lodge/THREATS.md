<!-- [skip-adr] LODGE threat specification — methodology in ADR-0104 -->
# LODGE Threat Model — STRIDE Analysis

> **Service:** LODGE (Lifecycle Orchestration Distribution Governance Events)
> **Scope:** GitHub webhook receiver for issue triage (issues #385, #386, #387)
> **Methodology:** STRIDE (ADR-0104)
> **Last updated:** 2026-05-21
> **Status:** Specification — implementation pending (#385 → #386)

This document is the deliverable for issue #387 (`security(lodge): threat model + webhook signature verification`).
Implementation of the controls described here (HMAC-SHA256 verification, secret rotation, rate limiting) is tracked in #385 and #386.

---

## System Description

LODGE receives GitHub webhook events (primarily `issues` and `issue_comment`) over HTTPS and routes them to the issue-triage pipeline. It runs as a FastAPI service on the VPS (same host as the SonarQube sync receiver, port TBD).

**Trust boundary:** GitHub servers → public internet → VPS HTTPS endpoint → LODGE process → internal pipeline

**Data in scope:**
- GitHub issue payloads: title, body, labels, author, repository metadata
- `X-Hub-Signature-256` header (HMAC-SHA256 of payload, signed with `LODGE_WEBHOOK_SECRET`)
- `X-GitHub-Event` and `X-GitHub-Delivery` headers

**Data NOT in scope for this threat model:**
- GitHub API tokens used for outbound calls (scoped separately)
- The internal triage pipeline downstream of LODGE

---

## Threat Table

| ID | STRIDE | Threat | ATT&CK | Disposition | Required Control |
|----|--------|--------|--------|-------------|-----------------|
| L-S1 | Spoofing | Forged webhook — attacker sends a crafted payload to the LODGE endpoint pretending to be GitHub | T1078.004 | **Mitigated** (by design) | HMAC-SHA256 verification required. Reject any request missing or failing `X-Hub-Signature-256` validation. See [Verification Spec](#hmac-sha256-verification-specification). |
| L-S2 | Spoofing | GitHub IP spoofing — attacker forges source IP to bypass allowlist-only defenses | T1557 | **Mitigated** | Do not rely on IP allowlist alone. HMAC-SHA256 provides cryptographic authentication independent of source IP. GitHub's IP allowlist (published at `api.github.com/meta`) is defense-in-depth only. |
| L-T1 | Tampering | Payload modification in transit — attacker performs MITM to alter issue body between GitHub and LODGE | T1565 | **Mitigated** | HMAC covers the exact raw request body. Any modification invalidates the signature. Requires HTTPS (TLS 1.2+ enforced at nginx). |
| L-T2 | Tampering | Issue body prompt injection — a GitHub issue body contains adversarial text designed to alter triage pipeline behavior | T1565.001 | **Accepted** | LODGE must treat issue body as untrusted text. Parsing must never evaluate issue content as code or shell commands. Pass body as an opaque string to the LLM. |
| L-R1 | Repudiation | No webhook event log — LODGE processes and discards events without recording the raw payload | T1562.008 | **Accepted** | Mitigation: log `X-GitHub-Delivery` (UUID) and event type for every received webhook before processing. Full payload logging is optional (privacy tradeoff with issue content). |
| L-I1 | Info Disclosure | `LODGE_WEBHOOK_SECRET` in process environment or logs | T1552.001 | **Mitigated** | Secret loaded from environment variable at startup. Never logged. Never returned in API responses. Managed via VPS secret store; see [secret-rotation.md](docs/secret-rotation.md). |
| L-I2 | Info Disclosure | Issue content exposed in LODGE logs | T1530 | **Accepted** | Issue content may include sensitive internal information. Log only metadata (delivery ID, event type, repo, issue number). Do not log issue title or body. |
| L-I3 | Info Disclosure | LODGE endpoint exposed without authentication layer | T1190 | **Accepted** | The endpoint is intentionally public (GitHub cannot authenticate to a private endpoint without VPN). HMAC-SHA256 is the authentication mechanism. Ensure no other LODGE routes are public without authentication. |
| L-D1 | Denial of Service | Webhook flood — attacker sends high-volume requests to exhaust LODGE resources | T1498.002 | **Accepted** | Rate limiting at nginx layer (recommended: 10 req/s per IP, burst 20). LODGE itself must be stateless and fast-failing on signature failure (reject before body parsing completes where possible). |
| L-D2 | Denial of Service | Large payload attack — attacker sends oversized request body to exhaust memory | T1499 | **Mitigated** | Set `Content-Length` limit at nginx (recommended: 5 MB max). GitHub webhook payloads are typically <100 KB. |
| L-E1 | Elevation of Privilege | Shell injection via issue body — issue body used unsanitized in a subprocess call or template expansion | T1059 | **Mitigated** (by design) | Issue body must never be passed to `subprocess`, `eval`, or template engines. Pass as opaque string to LLM triage only. Enforced by bandit B602/B603 in pre-commit. |
| L-E2 | Elevation of Privilege | LODGE process runs as root or privileged user | T1548 | **Mitigated** (by design) | LODGE must run as a dedicated non-root system user (`lodge`). Docker: `USER lodge` in Dockerfile. systemd: `User=lodge`. |

---

## HMAC-SHA256 Verification Specification

GitHub signs every webhook payload with `HMAC-SHA256` using the shared secret configured in the repository/organization webhook settings. The signature is delivered in the `X-Hub-Signature-256` header as `sha256=<hex-digest>`.

### Required implementation

```python
import hashlib
import hmac
import os

def verify_signature(raw_body: bytes, signature_header: str | None) -> bool:
    """Return True if the payload matches the GitHub-signed HMAC."""
    if not signature_header:
        return False
    secret = os.environ["LODGE_WEBHOOK_SECRET"].encode()
    expected = "sha256=" + hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    # Use hmac.compare_digest to prevent timing attacks
    return hmac.compare_digest(expected, signature_header)
```

**Critical requirements:**

1. Read `raw_body` from the request **before** any JSON parsing — FastAPI/Starlette body parsers may modify the byte stream.
2. Use `hmac.compare_digest()` — a constant-time comparison. Never use `==` or `!=` on signatures.
3. Reject with HTTP 401 if `X-Hub-Signature-256` is absent.
4. Reject with HTTP 403 if the signature does not match.
5. The secret must be a random string of at least 32 bytes, generated with `secrets.token_hex(32)`.

### FastAPI integration pattern

```python
from fastapi import FastAPI, Header, HTTPException, Request

app = FastAPI()

@app.post("/webhook/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
):
    raw_body = await request.body()
    if not verify_signature(raw_body, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")
    # safe to parse and process
    payload = await request.json()
    ...
```

---

## Secret Management Requirements

`LODGE_WEBHOOK_SECRET` is the single shared secret between GitHub and LODGE.

| Requirement | Detail |
|-------------|--------|
| **Generation** | `python -c "import secrets; print(secrets.token_hex(32))"` — 64 hex chars (256-bit entropy) |
| **Storage** | VPS: environment variable injected at systemd/Docker level. Never in `.env` files committed to repo. |
| **Rotation** | See [`docs/secret-rotation.md`](docs/secret-rotation.md) for the full runbook |
| **Scope** | One secret per webhook configuration (org-level vs. repo-level webhooks use different secrets) |
| **Logging** | Never log the secret value. Log only `LODGE_WEBHOOK_SECRET set: yes/no` at startup. |

---

## Acceptance Criteria for #387

Implementation of LODGE (#385, #386) is unblocked when the following are in place:

- [ ] `verify_signature()` implemented with `hmac.compare_digest()` (no timing attack vector)
- [ ] HTTP 401 on missing `X-Hub-Signature-256`
- [ ] HTTP 403 on invalid signature
- [ ] Raw body read before JSON parsing
- [ ] `LODGE_WEBHOOK_SECRET` loaded from environment; never hardcoded
- [ ] Startup check logs presence/absence of secret without revealing value
- [ ] `Content-Length` limit configured at nginx (≤ 5 MB)
- [ ] LODGE process runs as non-root user
- [ ] Issue body never passed to subprocess or eval
- [ ] `X-GitHub-Delivery` logged for every received event
- [ ] Secret rotation runbook reviewed and accessible at `services/lodge/docs/secret-rotation.md`
