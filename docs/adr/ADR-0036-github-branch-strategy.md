# ADR-0036: GitHub Branch Strategy and Protection

- **Status:** Accepted
- **Deciders:** @elcubonegro, @cvlechia
- **Date:** 2026-03-29

---

## Context and Problem Statement

As the Cornerstone framework and its associated agentic templates continue to grow, pushing code directly to the main branch introduces a high risk of breaking the templates or disrupting the Continuous Integration/Continuous Deployment (CI/CD) pipelines of teams that rely on them.

To ensure stability and maintain a high standard of quality, we need a formal branching and release strategy that enforces peer review and prevents accidental or untested code from reaching production templates.

## Decision Drivers

- Stability: The `main` branch must always represent a stable, production-ready release state.
- Quality Assurance: All changes must undergo automated testing and human review before merging.
- Accountability: Changes to core agentic infrastructure and documentation must be explicitly approved by designated code owners.

## Decision Outcome

We will adopt a strict Git Flow-style workflow with the following branch taxonomy and rules:

1. **`main` Branch Protection:** The `main` branch will be strictly protected and will act solely as the environment for **final releases**. Direct pushes to `main` are prohibited.
2. **`staging` as the Integration Hub:** We are introducing a `staging` branch (replacing `develop`). This branch serves as the staging area and the primary integration branch for all active development. It mirrors the future state of `main`.
3. **Transient Branches:** All development must occur on appropriately prefixed transient branches:
   - `feature/*`: For new features and non-emergency bug fixes. Branched from `staging` and merged back into `staging` via Pull Request.
   - `hotfix/*`: For critical production fixes. Branched from `main` and merged back into both `main` and `staging` via Pull Requests.
   - `release/*`: For preparing a new version (bumping versions, updating changelogs). Branched from `staging` and merged into `main` and `staging` via Pull Requests.
4. **Mandatory Approvals:** All Pull Requests targeting the `main` or `staging` branches must be explicitly approved by at least one of the designated code owners:
   - `@elcubonegro`
   - `@cvlechia`
5. **Automated Checks:** Branch protection rules will require that the CI pipeline (`ci.yml` - Test & Lint, ADR Gate, Roundtrip) passes successfully before a merge is allowed on both `staging` and `main`.
6. **CODEOWNERS configuration:** We have updated the `.github/CODEOWNERS` file to mandate approval from the designated owners for the root repository and critical subdirectories like `docs/adr/` and `cornerstone/`.

### Consequences

- **Positive:** Increased stability of the `main` branch, ensuring that consumers of the agentic CI templates are not disrupted by incomplete or failing features.
- **Positive:** Clear accountability and enforced review by core maintainers.
- **Negative:** Slightly slower time-to-merge for trivial changes due to the strict review requirement. This is an acceptable trade-off for framework stability.
