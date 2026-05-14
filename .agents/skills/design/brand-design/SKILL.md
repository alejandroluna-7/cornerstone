---
name: brand-design
description: >
  Use this skill to generate well-branded interfaces and assets for Brand — production code
  or throwaway prototypes. Contains the machine-readable DESIGN.md contract (ADR-0062),
  CSS design tokens, brand assets (logos, icons), and a full portal UI kit.
version: "2.0.0"
user-invocable: true
---

# Brand Design Skill

Read `DESIGN.md` at the root of this skill directory first. It is the **machine-readable
source of truth** — YAML front matter contains all typed design tokens (colors, typography,
radii, spacing, components). The Markdown body provides rationale and usage rules.

Also read `README.md` for brand context, voice/tone rules, and caveats (font substitution,
missing illustrations, icon substitutions).

---

## When invoked for visual artifacts (slides, mocks, prototypes)

Copy assets out of `assets/` and create static HTML files. Always start with:

```html
<link rel="stylesheet" href="path/to/colors_and_type.css">
```

Never re-derive colors or type from scratch — consume the CSS custom properties
(`--brand-navy`, `--brand-orange`, `--brand-shadow-card`, etc.) and the semantic type classes
(`.brand-headline`, `.brand-paragraph`, `.brand-button`, …).

## When invoked for production code

Read `DESIGN.md` front matter to get exact token values. Use the `export` command to
derive format-specific token files for your target stack:

```bash
# Tailwind v4 (CSS @theme block)
npx @google/design.md export --format css-tailwind \
  .agents/skills/design/brand-design/DESIGN.md

# W3C DTCG tokens.json
npx @google/design.md export --format dtcg \
  .agents/skills/design/brand-design/DESIGN.md
```

## Linting

Before committing any change to `DESIGN.md`, run:

```bash
npx @google/design.md lint .agents/skills/design/brand-design/DESIGN.md
```

Zero errors required. Document any accepted warnings in `DESIGN.md` → Do's and Don'ts.

---

## Skill contents at a glance

| File / Dir | Purpose |
|---|---|
| `DESIGN.md` | **Machine-readable design contract** (YAML tokens + rationale). Source of truth per ADR-0062. |
| `README.md` | Brand context, voice/tone rules, visual foundations, iconography caveats. |
| `colors_and_type.css` | CSS custom properties and semantic type classes — derived from `DESIGN.md`. Import in any HTML artifact. |
| `assets/logos/` | Brand logo monogram, dark / white / with or without "Industrial Intelligence". |
| `assets/icons/` | 39 line icons at 24px, currentColor-tinted SVG. |
| `assets/hero-bg.png` | Brand cover photograph — always apply 75% navy overlay before displaying. |

---

## Quick rules (from DESIGN.md)

- **Two brand colours**: Navy `#002D72` carries the system; Orange `#FF6900` is a single
  accent — never a primary button fill (fails WCAG AA on white, ~3.0:1).
- **Primary button**: Blue-600 `#0048B8` fill, white text (~9.7:1 contrast — passes AA).
- **Shadows are blue, not gray**: `0 16px 16px 0 rgba(229,236,255,0.8)`.
- **Radii**: 8px (button/input), 24px (card), 80px (pill).
- **Type**: Manrope (display/UI) + Open Sans (body). Sentence case everywhere.
- **Spanish**: Formal "usted" register. Short, declarative, industrial nouns as labels.
- **No emoji, no marketing language, no scale/translate press animations.**

Refer to `README.md` → *Caveats* for: Infra → Manrope font substitution, 7 Lucide icon
substitutions, missing illustration assets.
