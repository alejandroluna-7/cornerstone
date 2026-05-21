# ADR-0106: Enforce GitOps and LODGE integration on project scaffolding

**Status:** Accepted
**Deciders:**
**Date:** 2026-05-20
**Technical Story:**

---

## Context

Cornerstone projects scaffolded via `cornerstone new` historically relied on the developer to manually invoke `bash tools/install_hooks.sh` to initialize Git and install the mandatory GitOps pre-commit hooks (including the ADR gate). This manual step was frequently skipped or forgotten (e.g., in LODGE), leaving new repositories unversioned and un-gated from second zero. Furthermore, there was no automated lifecycle step linking the newly created project to the LODGE central registry or to GitHub.

---

## Decision

We have updated the `cornerstone.domain.scaffold.scaffold_project` execution path to strictly automate the entire project initialization lifecycle:
1. **Pre-flight Checks**: Verify `gh auth status` before scaffolding to ensure remote repository creation won't fail.
2. **GitOps Enforced**: Automatically run `git init`, natively inject the `commit-msg` ADR gate hook (bypassing bash OS constraints), and execute the initial commit.
3. **GitHub Push**: Utilize the GitHub CLI (`gh repo create --push`) to seamlessly generate the remote repository.
4. **LODGE Registration**: Transmit the new project's metadata to the LODGE `/api/v1/projects` registry using standard environment variables (`LODGE_URL`, `LODGE_API_KEY`).

---

## Decision Drivers

- [driver 1, e.g., a force, facing concern, constraint]
- [driver 2]
- ...

---

## Considered Options

- [option 1]
- [option 2]
- [option 3]
- ...

---

## Decision Outcome

**Chosen option:** "[option N]", because [justification — which driver it satisfies, why alternatives were rejected].

### Positive Consequences

- [improvement, follow-up decision enabled, risk removed, ...]
- ...

### Negative Consequences

- [trade-off accepted, follow-up required, risk introduced, ...]
- ...

---

## Pros and Cons of the Options

### [option 1]

[example | description | pointer to more information]

- Good, because [argument a]
- Good, because [argument b]
- Bad, because [argument c]

### [option 2]

[example | description | pointer to more information]

- Good, because [argument a]
- Bad, because [argument b]

---

## Links

- [Link type] [Link to ADR or external reference]
