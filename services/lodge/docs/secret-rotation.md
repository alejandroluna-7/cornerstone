<!-- [skip-adr] operational runbook — not an architectural decision -->
# LODGE Webhook Secret Rotation Runbook

> **Secret:** `LODGE_WEBHOOK_SECRET`
> **Last reviewed:** 2026-05-21
> **Owner:** Engineering Platform
> **Rotation cadence:** Every 90 days, or immediately after any suspected compromise

This runbook describes how to rotate the GitHub webhook HMAC secret without dropping webhook events.

---

## Why rotation matters

`LODGE_WEBHOOK_SECRET` is a shared secret between GitHub and the LODGE service. If it is compromised:
- An attacker can forge arbitrary webhook payloads (L-S1 in `THREATS.md`).
- The triage pipeline would process adversarial issues as if they were legitimate GitHub events.

GitHub does not support zero-downtime secret rotation natively — updating the secret in GitHub immediately invalidates all in-flight requests signed with the old secret. The procedure below minimizes the drop window.

---

## Prerequisites

- SSH access to the VPS hosting LODGE
- Admin access to the GitHub organization/repository webhook settings
- Access to the VPS secret store (environment file or secret manager)

---

## Rotation Procedure

### Step 1 — Generate a new secret

On any secure machine (not the VPS terminal):

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Copy the output. This is `NEW_SECRET` (64 hex characters, 256-bit entropy). **Do not commit this value anywhere.**

---

### Step 2 — Stage the new secret on the VPS

The LODGE service reads `LODGE_WEBHOOK_SECRET` from its environment. Stage the new value without restarting the service yet:

**If using a `.env` file (Docker/systemd):**

```bash
# On VPS — edit the environment file
sudo nano /etc/lodge/lodge.env
# Replace the LODGE_WEBHOOK_SECRET= line with the new value
```

**If using systemd `EnvironmentFile`:**

```bash
sudo systemctl edit lodge  # do NOT restart yet
```

Keep both old and new values available if your deployment system supports it (see Step 4 for dual-secret validation).

---

### Step 3 — Update the secret in GitHub

1. Go to **GitHub → Organization Settings → Webhooks** (or the specific repository webhook).
2. Click **Edit** on the LODGE webhook.
3. In the **Secret** field, paste `NEW_SECRET`.
4. Click **Update webhook**.

From this moment, GitHub signs new events with `NEW_SECRET`. Events already in-flight that were signed with `OLD_SECRET` will fail validation if LODGE hasn't been updated yet.

> **The drop window is between Step 3 and Step 4.** Keep this interval as short as possible (< 60 seconds). Failed webhooks during this window are retried by GitHub (up to 3 attempts over 60 minutes) — they will succeed once LODGE is updated.

---

### Step 4 — Restart LODGE with the new secret

```bash
sudo systemctl restart lodge
# or for Docker Compose:
docker compose restart lodge
```

Verify startup:

```bash
sudo journalctl -u lodge -n 20
# Look for: "LODGE_WEBHOOK_SECRET set: yes"
# Do NOT see the secret value in logs — if you do, fix the logging immediately
```

---

### Step 5 — Verify end-to-end

1. In GitHub webhook settings, click **Redeliver** on the most recent event.
2. Check the LODGE logs for a `200 OK` response.
3. Verify the triage pipeline received the event correctly.

If verification fails:
- Check that the correct value was pasted in GitHub (no trailing spaces or newlines).
- Check that the VPS environment file was saved and LODGE restarted.
- Roll back by repeating Step 3 with `OLD_SECRET` (if you recorded it).

---

### Step 6 — Record the rotation

Update the rotation log (internal tracking, not committed to repo):

| Date | Rotated by | Reason | Verified |
|------|-----------|--------|---------|
| 2026-05-21 | (initial setup) | Bootstrap | pending |

---

## Emergency Rotation (Suspected Compromise)

If you suspect `LODGE_WEBHOOK_SECRET` has been leaked:

1. **Immediately** perform Steps 3 and 4 above (in that order, as fast as possible).
2. Audit LODGE logs for requests that passed signature verification in the last 30 days — look for unexpected event types or unusual delivery IDs.
3. File an incident report with Engineering Platform.
4. Check if the secret appeared in any git history, CI logs, or error messages. If yes, file issue #53-equivalent for LODGE.

---

## Rotation Schedule

| Trigger | Action |
|---------|--------|
| 90 days elapsed | Rotate proactively |
| Team member with VPS access offboards | Rotate within 24 hours |
| Secret visible in any log or output | Rotate immediately (emergency procedure) |
| VPS compromise suspected | Rotate immediately + audit |

Set a calendar reminder for the next scheduled rotation: **2026-08-19**.
