# FM-02 Implementation Spec: Crisol Gateway RBAC — workspace_groups

**Status:** Draft — Requires ADR before implementation
**Priority:** Blocker
**Related ADRs:** TBD; ADR crisol-018 already exists for the bearer header fork
**Related architecture:** `docs/architecture/crisol_gateway.mermaid` (lines 64–68, `WS_FUTURE` subgraph)

---

## 1. Problem Statement

Crisol Gateway's fine-grained RBAC currently uses hardcoded email-based CEL rules in the
AgentGateway configuration file:

```yaml
mcpAuthorization:
  rules:
    - 'jwt.email.endsWith("@<org-domain>") && mcp.tool.name in ["get_file_contents", ...]'
    - 'jwt.email in ["alice@<org-domain>", "bob@<org-domain>"] && mcp.tool.name in ["create_branch"]'
```

This design has three operational failures:

1. **Redeployment required for user changes.** Adding a user to the `create_branch` allowlist
   requires a config file edit, a PR review, and a gateway redeploy. This is a 30-minute operation
   that blocks any engineer who needs immediate access.

2. **Does not scale.** At 10 users it is manageable. At 100 users across 15 MCP backends, the CEL
   rules become a maintenance liability and a source of access drift (rules that are never removed).

3. **Bypasses the organization's existing RBAC.** The deployer's IdP already manages group
   membership (`<org>-github-read`, `<org>-github-write`, etc.). The CEL rules duplicate that
   information, creating a second source of truth that diverges over time.

The `crisol_gateway.mermaid` diagram marks `workspace_groups.rs` as the planned solution (the
`WS_FUTURE` subgraph, lines 64–68): "fork mínimo del AgentGateway · Consulta Directory API ·
caché ~10 min TTL". That diagram already commits to the Rust-embedded approach (Option A below).
This spec designs that module in full.

---

## 2. Goals

- Replace hardcoded email CEL rules with dynamic group-to-tool-allowlist resolution.
- Resolve group membership from the deployer's IdP Directory API at request time.
- Cache group membership with a configurable TTL (default: 10 minutes) to limit IdP load.
- Provide a safe fallback when the Directory API is unavailable.
- Keep all group names as `<org>-<resource>-<role>` placeholders — no org-specific values in source.

## 3. Non-Goals

- Does not replace Pomerium's coarse-grained group check (`<org>-mcp-acceso`). That check happens
  before the request reaches AgentGateway.
- Does not implement the IdP itself. The module consumes an existing OIDC/Directory API.
- Does not handle billing or quotas per user.

---

## 4. Design Options

### Option A: Rust module embedded in an AgentGateway fork (SELECTED)

`workspace_groups.rs` is a new module in the `crisol-gateway` fork of AgentGateway. It intercepts
the CEL evaluation step and enriches the JWT claims context with a `workspace.groups` field resolved
from the Directory API. CEL rules can then reference `workspace.groups` instead of hardcoded emails.

**Selected because:** The `crisol_gateway.mermaid` diagram explicitly states this approach ("fork
mínimo del AgentGateway"). Tight coupling with AgentGateway internals is acceptable here because
`crisol-gateway` is already a maintained fork. The module is a single file; the fork diff is small.

**Tradeoffs:**
- Requires Rust knowledge to extend.
- Updates to upstream AgentGateway must be rebased onto the fork.
- Faster request path (no extra HTTP hop).

### Option B: Python sidecar over HTTP (NOT SELECTED — retained for reference)

A small FastAPI sidecar (`workspace-groups-sidecar`) receives the JWT email, queries the IdP
Directory API, and returns the group list. AgentGateway calls it via a custom plugin hook.

**Why not selected:** AgentGateway does not have a stable plugin hook for external group resolution
as of the current version. Implementing the hook would require as much fork work as Option A but
with an additional network hop and a second service to deploy and monitor. The latency budget for an
MCP tool call is already tight; adding an intra-cluster HTTP call on every request is a regression.

If the upstream AgentGateway ships a stable external policy hook (OPA-style), reconsider Option B
and write a new ADR at that time.

---

## 5. Data Model

### 5.1 `GroupToolMapping` (catalog entry, per MCP backend)

```python
from pydantic import BaseModel

class GroupToolMapping(BaseModel):
    """
    Maps an IdP group to a set of permitted MCP tools on a named backend path.
    Stored in workspace_groups.yaml, one entry per group-backend combination.
    """
    group: str
    # Example: "<org>-github-read"
    # Convention: <org>-<resource>-<role>

    backend_path: str
    # Example: "/github", "/bigquery", "/context"
    # Must match a Pomerium routing path

    tools: list[str]
    # Example: ["get_file_contents", "list_branches", "search_code"]
    # Empty list means: group has gateway access but no tools on this backend

    read_only: bool = True
    # Informational. Enforced by listing only read tools in `tools`.
```

### 5.2 `WorkspaceGroupsConfig` (module config)

```python
class WorkspaceGroupsConfig(BaseModel):
    directory_api_url: str
    # Example: "https://admin.googleapis.com/admin/directory/v1"
    # Or Azure AD Graph: "https://graph.microsoft.com/v1.0"

    directory_api_secret: str
    # Path to secret containing the service account key or client credentials
    # Example: "/run/secrets/directory_api_key"

    cache_ttl_seconds: int = 600
    # Default: 10 minutes, matching the diagram annotation

    fallback_mode: str = "email_cel"
    # "email_cel"  — fall back to hardcoded email CEL rules (fail-open for readers)
    # "deny_all"   — deny all tool calls when Directory API is unreachable (fail-closed)
    # "allow_read" — allow read-only tools for all authenticated org users

    group_prefix: str = "<org>-"
    # Only groups matching this prefix are considered. Reduces noise from unrelated IdP groups.

    mappings: list[GroupToolMapping]
```

### 5.3 `ResolvedIdentity` (runtime, per request)

```rust
// workspace_groups.rs — Rust struct passed into CEL evaluation context

pub struct ResolvedIdentity {
    pub email: String,
    pub groups: Vec<String>,       // e.g., ["<org>-github-read", "<org>-mcp-acceso"]
    pub resolved_at: SystemTime,
    pub from_cache: bool,
}
```

---

## 6. Integration with AgentGateway

AgentGateway evaluates CEL rules against a `RequestContext` struct. Currently that struct contains
`jwt.email` and `mcp.tool.name`. The fork adds `workspace.groups`.

### 6.1 Patch point in AgentGateway

In the `crisol-gateway` fork, the CEL evaluation step in `src/middleware/authz.rs` is modified:

```rust
// Before (current):
let ctx = CelContext {
    jwt_email: claims.email.clone(),
    tool_name: tool_name.clone(),
};

// After (workspace_groups fork):
let identity = workspace_groups::resolve(
    &claims.email,
    &self.ws_groups_config,
    &self.ws_groups_cache,
).await?;

let ctx = CelContext {
    jwt_email: identity.email.clone(),
    tool_name: tool_name.clone(),
    workspace_groups: identity.groups.clone(),
    // workspace_groups is now available to all CEL rules as `workspace.groups`
};
```

### 6.2 Updated CEL rule format (after migration)

Old format (hardcoded, removed):
```yaml
rules:
  - 'jwt.email in ["alice@<org-domain>"] && mcp.tool.name in ["create_branch"]'
```

New format (group-based, dynamic):
```yaml
rules:
  - '"<org>-github-read" in workspace.groups && mcp.tool.name in ["get_file_contents", "list_branches"]'
  - '"<org>-github-write" in workspace.groups && mcp.tool.name in ["create_branch", "create_pull_request"]'
  - '"<org>-bigquery-read" in workspace.groups && mcp.tool.name in ["run_query", "list_tables"]'
```

The `workspace_groups.yaml` catalog entry for each MCP backend declares the same mappings
declaratively (for tooling and auditing). The CEL rules are the enforcement path; the YAML is the
source of truth used to regenerate the CEL rules when the catalog changes.

---

## 7. Directory API Integration

### 7.1 Supported Providers (v1)

| Provider | API | Auth method |
|---|---|---|
| Google Workspace | Admin SDK Directory API v1 | Service account (domain-wide delegation) |
| Azure AD / Entra | Microsoft Graph API v1.0 | Client credentials (app registration) |
| Okta | Groups API | API token (SSWS) |
| Keycloak | Admin REST API | Client credentials |

The adapter interface (Rust trait):

```rust
#[async_trait]
pub trait DirectoryProvider: Send + Sync {
    async fn get_groups_for_user(&self, email: &str) -> Result<Vec<String>, DirectoryError>;
}
```

One implementation per provider. The active provider is selected by `directory_api_url` prefix in
`WorkspaceGroupsConfig`.

### 7.2 Cache Design

The cache is an in-memory `DashMap<String, CacheEntry>` (Rust crate `dashmap`, already used in
AgentGateway). The key is the user email; the value is:

```rust
struct CacheEntry {
    groups: Vec<String>,
    expires_at: Instant,
}
```

On cache miss: call Directory API, store result, return. On cache hit but expired: return stale
result immediately AND spawn a background task to refresh (stale-while-revalidate pattern). This
avoids adding Directory API latency to the hot request path when TTL expires.

---

## 8. Fallback Behavior

When `workspace_groups::resolve` returns `Err(DirectoryError::Unavailable)`:

| `fallback_mode` | Behavior |
|---|---|
| `email_cel` | Load hardcoded email ACL from `fallback_cel.yaml`. Log warning. Treat as degraded. |
| `deny_all` | Return 403 for all tool calls. Log error. RECOMMENDED for write-capable backends. |
| `allow_read` | Allow read tools only (resolved from `GroupToolMapping.read_only == true`). |

The fallback mode is configured per-backend in `workspace_groups.yaml`. Recommended defaults:
- `/github` write tools: `deny_all`
- `/github` read tools: `allow_read`
- `/bigquery` read tools: `allow_read`
- `/bigquery` admin tools: `deny_all`

This asymmetry implements the FM-02 requirement: "fail-open for readers, fail-closed for writers."

---

## 9. Configuration: `workspace_groups.yaml`

This file lives in the `crisol-gateway` catalog directory alongside `catalog/<name>-mcp.yaml`.

```yaml
# catalog/workspace_groups.yaml
directory:
  provider: google_workspace          # google_workspace | azure_ad | okta | keycloak
  api_url: "https://admin.googleapis.com/admin/directory/v1"
  credentials_secret: "<secret-manager-path-to-sa-key>"
  cache_ttl_seconds: 600
  group_prefix: "<org>-"

fallback:
  default_mode: allow_read            # applied when no per-backend override
  fallback_cel_path: "catalog/fallback_cel.yaml"

mappings:
  - group: "<org>-github-read"
    backend_path: "/github"
    tools:
      - get_file_contents
      - list_branches
      - search_code
      - get_pull_request
      - list_commits
    read_only: true

  - group: "<org>-github-write"
    backend_path: "/github"
    tools:
      - create_branch
      - create_pull_request
      - update_pull_request
      - push_files
    read_only: false

  - group: "<org>-bigquery-read"
    backend_path: "/bigquery"
    tools:
      - run_query
      - list_tables
      - get_table_schema
    read_only: true

  - group: "<org>-bigquery-admin"
    backend_path: "/bigquery"
    tools:
      - create_table
      - delete_table
      - run_query
    read_only: false
```

---

## 10. Migration from Hardcoded CEL Rules

1. Deploy `workspace_groups.rs` module with `fallback_mode: email_cel`.
2. Populate `workspace_groups.yaml` with group mappings that replicate current email ACLs.
3. Verify via test IdP that group resolution returns the correct tools for each group.
4. Switch `fallback_mode` to `deny_all` for write backends after validation.
5. Remove hardcoded email rules from AgentGateway CEL config.
6. Confirm IT/IAM team owns group membership in the IdP directory going forward.

**Rollback:** revert AgentGateway config to the email-based CEL rules. No database migration needed.
`workspace_groups.rs` is additive; removing it restores the previous behavior exactly.

---

## 11. Testing Requirements

- Unit tests (Rust, `#[cfg(test)]`):
  - `resolve()` returns correct groups for a mocked Directory API response.
  - Cache hit: second call does not invoke the mock Directory API.
  - Cache expiry: stale-while-revalidate fires background refresh.
  - `DirectoryError::Unavailable` triggers the configured fallback mode.
  - Empty group list (user not in any `<org>-*` group): tool call returns 403.

- Integration tests (against mock IdP, using `wiremock`):
  - Full request path: JWT with email → group resolution → CEL evaluation → tool allowed/denied.
  - Fallback: mock IdP returns 503 → `allow_read` fallback allows `get_file_contents` but denies
    `create_branch`.
  - `deny_all` fallback: mock IdP returns 503 → all tool calls return 403.
  - Group prefix filtering: user is in `other-org-admin` group; verify it is excluded.

- Load test: 500 concurrent requests with warm cache. Verify p99 latency < 5ms for cache hits.
  p99 latency for cache misses (Directory API round-trip) is allowed up to the IdP SLA.

---

## 12. Open Questions (for ADR phase)

1. Should the CEL rules be auto-generated from `workspace_groups.yaml` at gateway startup, or should
   they be maintained manually as a separate file? Auto-generation prevents drift but adds a
   build step.
2. Should `workspace.groups` be injected into telemetry events for auditing? (Privacy consideration:
   group names may reveal org structure.)
3. Stale-while-revalidate: what is the maximum staleness bound? The current design has no upper
   bound. Should a hard cutoff (e.g., 3x TTL = 30 min) force a deny if refresh fails repeatedly?
4. How should group membership changes propagate for long-lived MCP sessions? (MCP sessions can be
   multi-hour; a user removed from a group mid-session would remain authorized until cache expires.)

---

## 13. References

- `docs/architecture/crisol_gateway.mermaid` — lines 64–68 (`WS_FUTURE` subgraph)
- ADR crisol-018 — Bearer header fork (X-Pomerium-Jwt-Assertion)
- `fm-01-cornerstone-server.md` — Server-side RBAC model (parallel dependency)
- RFC 7591 — OAuth 2.0 Dynamic Client Registration
- AgentGateway CEL documentation (upstream)
