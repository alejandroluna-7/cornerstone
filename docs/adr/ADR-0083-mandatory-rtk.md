# ADR-0083: Mandatory RTK Enforcement

## Status
Accepted

## Context
RTK (Rust Token Killer) provides critical token-compression capabilities that ensure session logs remain efficient and cost-effective as project complexity grows. Previously, RTK was an optional component.

## Decision
1.  **Mandatory RTK:** RTK is now a mandatory component for all projects under Cornerstone governance.
2.  **Automatic Initialization:** `cornerstone init` now automatically initializes RTK at the project scope.
3.  **Governance Enforcement:** `cornerstone status` and `cornerstone doctor` now treat disabled or missing RTK as a failure condition.
4.  **Adoption Integration:** The brownfield adoption pipeline (`cornerstone adopt`) now identifies missing RTK during Phase 1 (Archaeology) and mandates its initialization in the migration plan.

## Consequences
- **Positive:** Guaranteed token efficiency across all projects.
- **Positive:** Unified session log management.
- **Negative:** Increased initial setup complexity (requires RTK binary/cargo).
- **Negative:** Projects failing `status` check if RTK is not configured.
