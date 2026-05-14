# ADR-0074: `master` as Alias of `main` in Branch Policy Enforcement

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Opus 4.7 (agentic session)
**Date:** 2026-05-14
**Related:** ADR-0036 (GitHub Branch Strategy and Protection), ADR-0050 (Policy Gate Parity Across Starters)
**Supersedes:** —

---

## Context and Problem Statement

ADR-0036 establishes that `main` is the **release-only** branch (strictly protected, no direct work), `staging` is the **integration hub**, and features must target `staging`. Promotion to `main` happens only from `staging`, `release/*`, or `hotfix/*` PRs.

The Cornerstone repository — and projects generated from its starters — historically use either `main` or `master` as the production / release branch name. The two are functionally equivalent: the same protections, the same role.

The current branch-policy gates (`tools/enforce_gitflow.py` and `cornerstone/runtime/gitflow.py`, the runtime mirror added per ADR-0050) only check `base_ref == "main"`. When a PR targets `master`, **the gate is silent** — it neither denies nor approves; it falls through to the trailing "Gitflow check passed." message.

This manifested in production: `feature/community-v1-beta` had three open PRs simultaneously, one of which (PR #324) targeted `master` directly from a feature branch — a clear violation of ADR-0036 that the gate did not catch.

---

## Decision Drivers

- **ADR-0036 fidelity.** The spirit of the existing decision is "no direct feature work on the production branch". The gate must enforce that regardless of whether the production branch is named `main` or `master`.
- **No new architectural decision.** This is a code fix that brings the gate into line with the existing ADR, not a policy change. ADR-0036 stays binding.
- **Symmetric enforcement across both gates.** ADR-0050 mandates policy parity between `tools/enforce_gitflow.py` (CI-facing) and `cornerstone/runtime/gitflow.py` (runtime CLI). Both must apply the same rules.
- **Future-proofing.** Generated projects may pick either branch name based on the host org's convention. The community framework should not assume one or the other.
- **Defense in depth.** Even if branch-protection settings on GitHub are correctly configured, the gate should reject the malformed PR locally and in CI so developers see the failure before review.

---

## Considered Options

1. **Treat `master` as an alias of `main` in both gates; same rules apply** (chosen).
2. Reject `master` as a base entirely; force all PRs to retarget to `main`. — Disruptive; some org templates assume `master`.
3. Make the production-branch name configurable per project (read from `.cornerstone`). — More flexible but heavier; no immediate need beyond two well-known names.
4. Leave the gate silent on `master`; rely solely on GitHub branch-protection rules. — Fails the ADR-0050 parity requirement and lets the inconsistency persist in CI logs.

---

## Decision Outcome

**Chosen option:** Option 1 — both gates define a constant `RELEASE_BRANCHES = ("main", "master")` and apply identical rules whenever `base_ref` is in that set. PRs to either branch must originate from `staging`, `release/*`, or `hotfix/*`. All other heads are rejected with a clear error pointing to ADR-0036.

### Positive Consequences

- The branch policy in ADR-0036 is enforced regardless of which name the production branch carries.
- Feature → master PRs (like the historical PR #324) are blocked at CI time, with the developer pointed to the correct base (`staging`).
- The two gate copies stay in lockstep, preserving the ADR-0050 invariant.
- Generated projects can keep using `master` as their production branch without losing protection.
- No change to ADR-0036; this is a faithful implementation of the existing decision.

### Negative Consequences

- The change does not address the **deeper smell** of having both `main` and `master` as branch names in the same organization. A future ADR may decide to deprecate one. This ADR explicitly leaves that question open.
- Projects using a third name (e.g. `production`, `trunk`) still fall through the gate. Adding more names is a one-line code change but each addition should be opt-in via configuration, not hardcoded.

---

## Implementation Notes

- **`cornerstone/runtime/gitflow.py`:** Introduce module-level `_RELEASE_BRANCHES = ("main", "master")`. Replace `if base_ref == "main":` with `if base_ref in _RELEASE_BRANCHES:`. Update the failure message to mention both names.
- **`tools/enforce_gitflow.py`:** Mirror the same constant and conditional. Both files stay byte-for-byte equivalent in their rule logic per ADR-0050.
- **`tests/test_runtime_gitflow.py`:** For every test that exercises `main` as base, add a paired test with `master` as base. Add a regression test for the specific PR #324 shape: `head=feature/community-v1-beta, base=master → returns 1`.
- **Backwards compatibility:** Existing PRs to `main` are unaffected. PRs already open against `master` will surface as failing on next CI run, which is the desired behavior.

---

## Open Issues

- **Branch deprecation question:** Should the project eventually consolidate to one production-branch name (`main` *or* `master`)? Not decided here. Tracking as a follow-up if/when a related ADR is opened.
- **Configurable release-branch list:** If a third name emerges as common (e.g. for generated projects), promote `_RELEASE_BRANCHES` from a hardcoded tuple to a value read from `.cornerstone`. Out of scope for v1.x.
