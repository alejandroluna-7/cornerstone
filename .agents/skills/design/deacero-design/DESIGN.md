---
version: "alpha"
name: "DeAcero Design System"
description: >
  Brand and UI design language for DeAcero's internal and customer-facing portal software.
  A B2B web portal system for one of Latin America's largest steel producers — industrial tone,
  bilingual (Spanish primary), desktop-first at 1920×1080. See ADR-0062.
colors:
  # Brand primaries — primary is navy (the dominant brand color)
  primary: "#002D72"
  navy: "#002D72"
  orange: "#FF6900"
  # Supporting blue scale
  blue-50: "#F8FBFF"
  blue-100: "#E7F0FF"
  blue-200: "#BBD6FF"
  blue-300: "#83B4FF"
  blue-400: "#408BFF"
  blue-500: "#2F62E5"
  blue-600: "#0048B8"
  blue-900: "#001A41"
  # Orange family (accent tints — not for text on white)
  orange-50: "#FFF2E8"
  orange-600: "#EB6100"
  orange-700: "#C35100"
  # Grayscale
  white: "#FFFFFF"
  gray-50: "#FBFBFB"
  gray-100: "#F1F1F1"
  gray-200: "#D9D9D9"
  gray-400: "#969696"
  gray-500: "#5F5F5F"
  gray-700: "#3C3C3C"
  gray-900: "#111111"
  ink: "#231F20"
  # Semantic status
  danger: "#DB0000"
  danger-bg: "#FFEDED"
  success: "#008323"
  success-bg: "#DAFFE3"
  warning: "#AF7500"
  warning-bg: "#FFF2E8"
  info: "#2F62E5"
  info-bg: "#E7F0FF"
typography:
  page-title:
    fontFamily: "Manrope, Infra, system-ui, sans-serif"
    fontSize: 48px
    fontWeight: 600
    lineHeight: 72px
  main-title:
    fontFamily: "Manrope, Infra, system-ui, sans-serif"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 48px
  headline:
    fontFamily: "Manrope, Infra, system-ui, sans-serif"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 36px
  headline-sm:
    fontFamily: "Manrope, Infra, system-ui, sans-serif"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 27px
  body:
    fontFamily: "Open Sans, system-ui, sans-serif"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
  body-sm:
    fontFamily: "Open Sans, system-ui, sans-serif"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
  body-accent:
    fontFamily: "Open Sans, system-ui, sans-serif"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
  button:
    fontFamily: "Manrope, Infra, system-ui, sans-serif"
    fontSize: 14px
    fontWeight: 700
    lineHeight: 21px
    letterSpacing: 0.4px
  label:
    fontFamily: "Open Sans, system-ui, sans-serif"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
rounded:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
  pill: 80px
spacing:
  none: "0px"
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 40px
  3xl: 48px
  4xl: 56px
  5xl: 64px
  6xl: 72px
  7xl: 80px
components:
  # ── Buttons ──────────────────────────────────────────────────────
  button-primary:
    backgroundColor: "{colors.blue-600}"
    textColor: "{colors.white}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "8px 24px"
    typography: "{typography.button}"
  button-primary-hover:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.white}"
    rounded: "{rounded.sm}"
  button-secondary:
    backgroundColor: "{colors.white}"
    textColor: "{colors.blue-600}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "8px 24px"
    typography: "{typography.button}"
  button-ghost:
    backgroundColor: "{colors.white}"
    textColor: "{colors.blue-600}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "8px 24px"
    typography: "{typography.button}"
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.white}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "8px 24px"
    typography: "{typography.button}"
  # ── Form inputs ──────────────────────────────────────────────────
  input-default:
    backgroundColor: "{colors.white}"
    textColor: "{colors.gray-900}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "0 16px"
    typography: "{typography.body}"
  input-active:
    backgroundColor: "{colors.white}"
    textColor: "{colors.gray-900}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "0 16px"
    typography: "{typography.body}"
  input-error:
    backgroundColor: "{colors.danger-bg}"
    textColor: "{colors.gray-900}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: "0 16px"
    typography: "{typography.body}"
  # ── Cards ────────────────────────────────────────────────────────
  card:
    backgroundColor: "{colors.white}"
    textColor: "{colors.gray-900}"
    rounded: "{rounded.lg}"
    padding: "32px"
    typography: "{typography.body}"
  # ── Status badges ────────────────────────────────────────────────
  badge-info:
    backgroundColor: "{colors.info-bg}"
    textColor: "{colors.info}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
    typography: "{typography.label}"
  badge-success:
    backgroundColor: "{colors.success-bg}"
    textColor: "{colors.success}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
    typography: "{typography.label}"
  badge-warning:
    backgroundColor: "{colors.warning-bg}"
    textColor: "{colors.warning}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
    typography: "{typography.label}"
  badge-danger:
    backgroundColor: "{colors.danger-bg}"
    textColor: "{colors.danger}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
    typography: "{typography.label}"
  badge-neutral:
    backgroundColor: "{colors.gray-100}"
    textColor: "{colors.gray-700}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
    typography: "{typography.label}"
  # ── Alert bars ───────────────────────────────────────────────────
  alert-info:
    backgroundColor: "{colors.info-bg}"
    textColor: "{colors.info}"
    height: 77px
    padding: "0 16px"
    typography: "{typography.body}"
  alert-success:
    backgroundColor: "{colors.success-bg}"
    textColor: "{colors.success}"
    height: 77px
    padding: "0 16px"
    typography: "{typography.body}"
  alert-warning:
    backgroundColor: "{colors.warning-bg}"
    textColor: "{colors.warning}"
    height: 77px
    padding: "0 16px"
    typography: "{typography.body}"
  alert-danger:
    backgroundColor: "{colors.danger-bg}"
    textColor: "{colors.danger}"
    height: 77px
    padding: "0 16px"
    typography: "{typography.body}"
  # ── App shell ────────────────────────────────────────────────────
  sidebar:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    width: 264px
    typography: "{typography.body}"
  sidebar-collapsed:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    width: 72px
    typography: "{typography.body}"
  header-bar:
    backgroundColor: "{colors.white}"
    textColor: "{colors.gray-900}"
    height: 72px
    typography: "{typography.headline-sm}"
---

## Overview

**Industrial Intelligence** — the UI sub-brand for DeAcero's portal software. DeAcero is
a Mexican steel manufacturer producing wire rod, rebar, mesh, profiles, and related
construction products. The design language reflects the brand's character: precise,
serious, and engineered.

The system targets **B2B web portals** — quotation tools, order tracking, document hubs —
used by DeAcero's customers and internal teams across Mexico and the USA. The voice is
formal Spanish ("usted" register), bilingual-capable, and completely free of consumer-app
conventions. No emojis, no exclamation marks, no hype words.

**Three breakpoints**: Desktop 1920×1080 (primary), Tablet 1024×768, Mobile 396×945.
Desktop receives the full 12-column layout; the current UI kit covers desktop only.

**Font substitution notice**: The proprietary typeface *Infra* (Atelier Triay) is replaced
by *Manrope* (Google Fonts) until official Infra files are placed in `fonts/`. Manrope
matches Infra's geometric construction and slightly condensed feel. To restore Infra: add
`Infra-Regular.woff2`, `Infra-SemiBold.woff2`, `Infra-Bold.woff2` to `fonts/`, update the
`@font-face` block in `colors_and_type.css`, and update `fontFamily` in all
`page-title`, `main-title`, `headline*`, and `button` tokens above.

---

## Colors

The palette is rooted in two brand primaries and a supporting blue-grey system.

- **Navy (`#002D72`)**: The dominant brand color. Full-bleed surfaces — sidebar, hero block,
  login page overlay. Also used for primary headings on white backgrounds.
- **Orange (`#FF6900`)**: Single accent, used sparingly. Reserved for status pills, the "UI
  Kit" wordmark, and active-state indicators. **Never** the background of a primary button —
  orange on white fails WCAG AA (~3.0:1 for text).
- **Blue-600 (`#0048B8`)**: Primary interactive color. Borders on active inputs, primary
  button fill. Passes WCAG AA on white (~9.7:1).
- **Blue-100 (`#E7F0FF`)**: Background tint for grouped surfaces, info states, and the shadow
  color. The system's signature visual move: shadows use this tint, not gray.
- **Gray-50 (`#FBFBFB`)**: Default application background. Near-white, reduces glare.
- **Gray-500 (`#5F5F5F`)**: Default input border. Intentionally heavier than typical UI
  systems — reflects industrial precision.
- **Semantic pairs** (e.g., `danger` / `danger-bg`) are always used together: colored text on
  its matching tinted background. Never mix semantic text with a different semantic background.

The brand's "blue-on-blue" aesthetic is intentional: navy surfaces, tinted blue shadows, and
a blue interactive layer create depth without introducing unrelated hues.

---

## Typography

Two typeface families divide the type system by register:

- **Manrope / Infra** (geometric sans): Display, UI labels, headings, and buttons. Bold,
  confident. Used at weights 400 (Regular), 600 (SemiBold), 700 (Bold), 800 (ExtraBold for
  the wordmark). No serif, no mono — everything is geometric sans.
- **Open Sans**: Body text, form inputs, helper text, and data tables. Highly readable at
  small sizes. Weights 400 (Regular) and 600 (SemiBold for accented body).

**Type scale** (desktop; mapped from Figma):

| Role | Size / LH | Weight | Font |
|---|---|---|---|
| `page-title` | 48px / 72px | SemiBold | Manrope |
| `main-title` | 32px / 48px | SemiBold | Manrope |
| `headline` | 24px / 36px | SemiBold | Manrope |
| `headline-sm` | 18px / 27px | SemiBold | Manrope |
| `body` | 16px / 24px | Regular | Open Sans |
| `body-sm` | 14px / 21px | Regular | Open Sans |
| `body-accent` | 16px / 24px | SemiBold | Open Sans |
| `button` | 14px / 21px + 0.4px tracking | Bold | Manrope |
| `label` | 12px / 18px | Regular | Open Sans |

**Sentence case everywhere.** Headings, buttons, nav items, and menu options all use sentence
case. ALL-CAPS only inside the logomark ("DEACERO") — never use SHOUTY caps for UI text.

---

## Layout

**8-point grid.** Half-step 4px allowed in compact cases. Spatial decisions derive from
`spacing.1` (4px) through `spacing.11` (80px).

### Desktop (1920×1080)

- 12-column grid.
- Side menu rail: **264px opened** (`sidebar`) / **72px collapsed** (`sidebar-collapsed`).
- Header bar: **72px** tall (`header-bar`).
- The sidebar and header are fixed; all content scrolls.

### Tablet (1024×768)

- 8-column grid. Side rail collapses to 104px.

### Mobile (396×945)

- Full-width content. Bottom-anchored navigation replaces the side rail.

### Fixed structural constraints

- Header: always `72px` tall on desktop, `64px` tablet, `88px` mobile.
- Cards pad `32px`–`48px`; dialog content typically `24px`.
- Standard button: `48px` tall, `8px` radius.
- Standard input: `48px` tall, `8px` radius, `16px` internal padding.

---

## Elevation & Depth

Shadows in this system are **pale blue, not gray**. The tint color (`rgba(229,236,255,0.8)`)
matches `colors.blue-100`, making every elevation read as "blue-on-blue" rather than
"thing-on-white".

| Context | Shadow value |
|---|---|
| Default card | `16px 16px 16px 0 rgba(229,236,255,0.8)` |
| Fixed bar — down | `0 16px 16px 0 rgba(229,236,255,0.8)` |
| Fixed bar — up | `0 -16px 16px 0 rgba(229,236,255,0.8)` |
| Fixed panel — left | `-16px 0 16px 0 rgba(229,236,255,0.8)` |
| Fixed panel — right | `16px 0 16px 0 rgba(229,236,255,0.8)` |
| Heavy drop | `0 4px 4px 0 rgba(0,0,0,0.25)` |

Cards typically omit visible borders and rely on the blue shadow alone for surface separation.
The shadow is the brand's single most recognizable visual signature — preserve it in every
card and panel implementation.

**Transparency layers** used for hover tints and overlay treatment: 2%, 5%, 10%, 25%, 35%
(over navy or white, always black alpha).

**Motion** (inferred; kit ships no explicit motion spec):

| Context | Duration | Easing |
|---|---|---|
| Hover / focus state | 120–200ms | `cubic-bezier(0.2, 0, 0, 1)` |
| Menu open/close | 200–320ms | `cubic-bezier(0.2, 0, 0, 1)` |
| Panel entrance | 200–320ms | `cubic-bezier(0.16, 1, 0.3, 1)` |

No bounce, no spring. Transforms (scale, translate) are not used for press states — use
color changes only. Scale-down press animations read as consumer; avoid them.

---

## Shapes

Corner radii form a deliberate hierarchy from tight chip to full-pill:

| Scale | Value | Use |
|---|---|---|
| `rounded.xs` | 4px | Tight chips, small tags |
| `rounded.sm` | 8px | Buttons, inputs (default) |
| `rounded.md` | 16px | Intermediate surfaces |
| `rounded.lg` | 24px | Cards |
| `rounded.xl` | 48px | Foundation sheets, major surfaces |
| `rounded.pill` | 80px | Status badges, front-page status indicator |

Cards use `rounded.lg` (24px). Buttons and inputs use `rounded.sm` (8px). Status pills use
`rounded.pill` (80px). Do not mix these roles — a badge using `rounded.sm` instead of
`rounded.pill` will read as a button variant, not a status indicator.

---

## Components

### App shell

- **Sidebar** (`sidebar`): Full-height, navy background, white text. Left edge of the active
  nav item shows an orange (`colors.orange`) vertical bar — this is the only sanctioned use
  of orange in structural chrome.
- **Header bar** (`header-bar`): 72px, white, contains page title, in-bar search, language
  switch, notification chip with red badge, and the user pill.

### Buttons

Four variants, all at 48px height and `rounded.sm`:

- **Primary** (`button-primary`): Blue-600 fill, white text. The default interactive action.
- **Primary hover** (`button-primary-hover`): Fill darkens to navy. No scale or translate.
- **Secondary** (`button-secondary`): White fill, blue-600 text and border.
- **Ghost** (`button-ghost`): Transparent fill, blue-600 text.
- **Danger** (`button-danger`): Red fill, white text. Destructive actions only.

**Orange is never a button fill.** Orange conveys attention and status — using it as a
button surface undermines that signal and fails WCAG AA for text contrast.

### Form inputs

All at 48px height, `rounded.sm`, 16px internal padding:

- **Default** (`input-default`): White fill, gray-500 border (heavier than typical — intentional).
- **Active** (`input-active`): Border swaps to blue-600 (`colors.blue-600`). No fill change.
- **Error** (`input-error`): Background tints to `colors.danger-bg`, border to `colors.danger`.

### Cards

`rounded.lg` (24px), white fill, blue-shadow elevation. No border — the shadow alone
separates the card from the `gray-50` application background. Internal padding 32px.

### Badges

Pill-shaped (`rounded.pill`) semantic status chips. Each variant pairs a colored text token
with its matching background tint. Available: `badge-info`, `badge-success`,
`badge-warning`, `badge-danger`, `badge-neutral`.

### Alert bars

Full-width bars 77px tall, with an 8px colored left-edge band. Same semantic pairing as
badges. Available: `alert-info`, `alert-success`, `alert-warning`, `alert-danger`.

### Iconography

The kit ships a custom 24px line-icon family — stroke-only, ink color `#231F20`, no fill,
rounded joints. Icons are available as SVG files in `assets/icons/` (39 icons).

For the 7 icons not exported from Figma (Close, Information, Error, OK-filled, No,
Forbidden, RemoveV2), substitute **Lucide** icons via CDN — they match the 1.5px stroke
aesthetic. Mark substituted icons with `data-icon-sub` attribute.

Usage:
```html
<img src="assets/icons/cart.svg" width="24" height="24" class="da-icon">
```

No emoji anywhere — not in UI labels, not in copy, not in notifications.

---

## Do's and Don'ts

### Do

- **Do** use navy (`colors.navy`) for sidebar, hero blocks, and primary headings.
- **Do** use orange (`colors.orange`) for status pills, active nav indicators, and the hero
  accent word — sparingly, as a single accent per surface.
- **Do** use pale blue shadows (`rgba(229,236,255,0.8)`) on every card and fixed panel.
- **Do** write UI copy in sentence case. Spanish first, formal "usted" register.
- **Do** use Manrope (display) and Open Sans (body) — or Infra in place of Manrope once
  official files are available.
- **Do** use the 8-point spacing grid. Compact exceptions: 4px.
- **Do** use semantic badge/alert pairs together (colored text + matching bg tint).
- **Do** use the blue-600 border on active inputs; gray-500 for default.

### Don't

- **Don't** use orange as a button fill or as body text color on any background — it fails
  WCAG AA on white (~3.0:1) and on most tints.
- **Don't** use gray shadows — the pale-blue shadow is a brand signature; gray shadows
  read as generic.
- **Don't** use scale/translate transforms on press states — color changes only.
- **Don't** use ALL-CAPS text outside the logomark.
- **Don't** use exclamation marks, emoji, or marketing language ("seamless", "powerful",
  "delight"). Copy is engineering-catalogue tone.
- **Don't** use the hero photograph (`assets/hero-bg.png`) without the navy overlay tint
  (75% navy + left-to-right gradient). Never display raw colour photography.
- **Don't** re-derive color tokens from prose — always import `colors_and_type.css` or read
  this file's YAML front matter. `DESIGN.md` is the source of truth (ADR-0062).
- **Don't** mix semantic contexts: a badge radius on a button, or a button color on an alert,
  breaks the visual hierarchy that users rely on to identify interactive vs. informational
  elements.

### Known linter deviations (intentional — documented per ADR-0062)

**Warning — contrast ratio on `badge-warning` / `alert-warning`**: `warning` text (`#AF7500`)
on `warning-bg` (`#FFF2E8`) has a contrast ratio of 3.56:1, below the WCAG AA minimum of
4.5:1. This pairing is lifted directly from the Figma source. The amber-on-warm-white
combination is intentional for visual brand cohesion. **In high-accessibility contexts**
(e.g., public-facing portals or legal/compliance reports), override `textColor` to
`{colors.gray-900}` or `{colors.gray-700}` for warning badges and alert bars. The amber
color should then appear only in the 8px left-edge band, not as the text fill.

**Warning — orphaned color tokens**: Colors `blue-50` through `blue-900`, the orange family
(`orange-50`, `orange-600`, `orange-700`), `gray-50`, `gray-200`, `gray-400`, `gray-500`,
`ink`, and `orange` are defined but not referenced in any named component. This is
intentional — they form the full design vocabulary for agents building novel screens,
data tables, illustrations, and one-off surfaces where no named component exists. Agents
should draw from the palette directly rather than inventing colors outside the system.
