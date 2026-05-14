# ADR-0062: DESIGN.md as the Agentic UI Contract

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-12 |
| **Supersedes** | — |
| **Related** | ADR-0021 (Skill Files as Executable Prompt Logic), ADR-0030 (Agentic Skill Evolution), ADR-0054 (Agents Starter for Skill Repositories) |

---

## Context

Enterprise agents generate UI artifacts — prototypes, portal screens, dashboards, and
production components — across multiple projects at the organization. Without a machine-readable
design contract, every agent re-derives visual values (colors, radii, spacing) from
unstructured prose, producing inconsistent output that drifts from the brand.

The [google-labs-code/design.md](https://github.com/google-labs-code/design.md) spec defines
`DESIGN.md`: a two-layer file that pairs **YAML front matter** (machine-readable design tokens)
with **Markdown prose** (human-readable rationale). The spec ships a linter (`@google/design.md
lint`) that catches broken token references (error), WCAG contrast failures (warning), and
structural violations (warning/info), making the contract machine-verifiable.

The organization's design system was previously delivered only as:
- An HTML/CSS prototype handoff bundle (`Enterprise Design System-handoff.zip`)
- A CSS custom-properties file (`colors_and_type.css`) with no linting contract
- An unstructured `SKILL.md` pointing at prose documentation

This left agents relying on natural-language instructions with no validation path.

---

## Decision

### 1. Adopt DESIGN.md as the canonical agent UI contract for the organization

Author `DESIGN.md` following the `alpha` specification at
`https://github.com/google-labs-code/design.md/blob/main/docs/spec.md`. This file becomes the
**normative source of truth** for token values. `colors_and_type.css` is a derived artefact —
tokens flow one-way: `DESIGN.md → CSS export`.

The lint command `npx @google/design.md lint DESIGN.md` is the acceptance gate. The file must
pass with zero errors before merging to `staging`.

### 2. Place DESIGN.md inside the existing Cornerstone skill system

The organization's brand is **customer-domain content**, not framework content. Cornerstone's own
framework has no brand. The correct container is the agent skill at:

```
.agents/skills/design/enterprise-design/
├── DESIGN.md         ← machine-readable contract (this ADR's deliverable)
├── SKILL.md          ← agent-invocable manifest; updated to reference DESIGN.md
├── README.md         ← brand prose (from Figma handoff)
├── colors_and_type.css  ← derived CSS (export target of DESIGN.md)
└── assets/           ← logos, icons, hero photo
```

A new skill category `design/` is introduced alongside the existing `core/`, `infrastructure/`,
`security/`, `software/`, and `archaeology/` categories.

### 3. Source-of-truth direction

`DESIGN.md` is authoritative. When token values diverge between `DESIGN.md` and
`colors_and_type.css`, `DESIGN.md` wins and the CSS must be regenerated via:

```bash
npx @google/design.md export --format css-tailwind \
  .agents/skills/design/enterprise-design/DESIGN.md
```

The CSS file is retained in the skill directory for agent convenience (zero-build prototyping),
but agents that read design tokens for production code must consume `DESIGN.md`.

### 4. AGENTS.md skill table update

The `enterprise-design` skill is added to the AGENTS.md routing table under a new row:

| Task / Context | Use Agent Skill |
|---|---|
| Enterprise UI generation, brand-conformant prototypes | `enterprise-design` |

---

## Alternatives Considered

| Option | Rejected because |
|---|---|
| Place `DESIGN.md` at the repo root | Cornerstone is a framework; the repo root is for framework config, not customer brand tokens |
| Keep prose-only SKILL.md | No machine-verifiable contract; agents drift from brand on every generation |
| Embed tokens in `CLAUDE.md` | `CLAUDE.md` is agent context, not a typed token schema; no linter, no export pipeline |
| Derive CSS as source of truth, generate DESIGN.md | The spec defines DESIGN.md as the contract; inverting the direction loses linting and diff tooling |

---

## Consequences

**Positive**
- Agents that read `DESIGN.md` produce brand-conformant output on first try, without prose hunting.
- The linter catches broken token references before they reach production.
- The `diff` command (`npx @google/design.md diff`) provides a changelog for design token updates.
- The `export` command bridges to Tailwind v3/v4 and W3C DTCG tokens for production CSS pipelines.

**Negative / Risks**
- `DESIGN.md` spec is `alpha` — the token schema may change. Pin the npm package version in CI.
- Infra → Manrope font substitution is a known caveat. The `DESIGN.md` documents this;
  agents must flag the substitution in any deliverable for the user to swap in real Infra files.
- Orange (`#FF6900`) on white has ~3.0:1 contrast (WCAG AA fail for body text). The system
  intentionally uses orange only for status pills and attention marks — never as a primary
  button color. The linter will warn on any component pairing that violates this.

**Guidance**
- Before authoring a new UI screen for the organization, invoke the `enterprise-design` skill.
- After any Figma update to the brand, diff `DESIGN.md` against the new handoff and update
  tokens. Run `npx @google/design.md lint` before committing.
- Any linter warning that is intentionally accepted (e.g., orange on tinted-orange bg for status
  pills) must be documented in the `DESIGN.md` "Do's and Don'ts" section.
