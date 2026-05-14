# DeAcero Design System

A design system distilled from the **DeAcero UI Kit (Copy Enablers)** Figma file — a
B2B web portal pattern library for one of Latin America's largest steel
producers. Everything in this folder is a build-block for spinning up
DeAcero-flavoured prototypes, slides, and mocks fast.

## What is DeAcero?

DeAcero is a Mexican steel manufacturer producing wire rod, rebar, mesh,
profiles and related construction products. The "Copy Enablers" kit appears
to be the design language for **internal and customer-facing portal
software** — quotation tools, order tracking, document hubs — built around
their **"Industrial Intelligence"** sub-brand. The UI is bilingual (Spanish
primary, English supported via a language switcher) and supports Mexico /
USA market contexts.

The kit covers a single product surface (the portal) at three breakpoints:
**Desktop 1920×1080**, **Tablet 1024×768**, **Mobile 396×945** (dp).

## Sources

- **Figma (mounted virtual filesystem)**: `DeAcero UI Kit (Copy Enablers).fig` — 31 pages, 120 frames. Pages: Foundations, Brand, Alerts, Avatars, Badges, Buttons, Cards, Checkbox, Chips, Date-pickers, Dividers, Drag-and-drop-desktop, Header, Illustrations, Inputs, Links, Lists, Menu, Pagination, Progress-indicators, Radio-buttons, Scroll-control, Search-field, Smartphone-interface, Stepper, Switches, Tabs, Tooltips.
- **No codebase** was attached — patterns are reverse-engineered from the Figma pseudocode.

---

## Index

| File | Purpose |
| --- | --- |
| `README.md` | This file. Brand context, content/visual/iconography fundamentals. |
| `colors_and_type.css` | All design tokens. Import this in any HTML artifact. |
| `SKILL.md` | Agent-Skill manifest — makes the system invocable by Claude Code etc. |
| `assets/logos/` | DeAcero logo, light + dark, with / without "Industrial Intelligence" lockup. |
| `assets/icons/` | 24px line icons copied straight from the Figma file (curated set). |
| `assets/hero-bg.png` | Brand cover photo (steel-mill imagery used on the front page). |
| `preview/` | One small HTML card per token group. Wired up to the Design System tab. |
| `ui_kits/portal/` | High-fidelity working recreation of the portal: shell, dashboard, catalogue, quotes, order detail. |

---

## Content Fundamentals

The kit's working copy is Spanish (Mexico). Translate any product copy you
write to match the audience; the underlying voice rules carry across.

### Tone & voice

- **Direct and informational.** Sentences are short and declarative. Copy
  reads like a serious engineering catalogue, not a consumer app.
- **Formal "usted" register** for the customer. Spanish portal strings
  default to formal third person — "Iniciar sesión", "Sus pedidos",
  "Mis cotizaciones" — never "tú" or imperatives addressed to "you".
- **No jokes, no exclamation marks, no hype words.** "Bienvenido" not
  "¡Hola!". The brand sells structural steel; the tone reflects that.
- **Plain industrial nouns** as labels: *Pedidos*, *Cotizaciones*,
  *Catálogo*, *Documentos*, *Seguimiento*, *Facturación*. English
  equivalents: Orders, Quotes, Catalogue, Documents, Tracking, Invoicing.

### Casing

- **Sentence case** everywhere: headings, buttons, nav items, menu options.
  Examples observed: "Mallas y alambres, alambrón y varilla.",
  "En proceso", "Crear nueva cotización".
- **ALL-CAPS only inside the logomark** ("DEACERO"). Never use SHOUTY caps
  for UI text.
- **Page titles** are statements or category names, not questions.

### Examples lifted from the kit

- Hero title block: "UI Kit" / Status pill: "En proceso"
- Product card: "Mallas y alambres, alambrón y varilla."
- Empty-state illustration labels: "Crear nueva cotización", "Orden de fabricación", "Seguimiento de pedido", "No image"
- Alert types: Error / Warning / Success / Information (one-word titles)
- User chip: plain name, no honorific — "Peter Doe"
- Language switcher: full language name — "Español" / "English"
- Loading / unfinished status: "En proceso" (literally "in progress")

### Punctuation & numbers

- Decimal commas in numbers if Spanish locale: "1.245,50 t". Use periods
  only when writing English copy.
- Currency: "MXN" or "$" prefix. Always show units after measurements:
  *t* (tonnes), *kg*, *m*, *mm*.
- Phone numbers use country codes with flags (Mexico/USA components in
  the kit).

### What to avoid

- **No emoji** anywhere — the kit uses icons, never emoji.
- **No marketing fluff** ("seamless", "delight", "powerful"). Steel
  language is concrete.
- **No "you/your" everywhere**. Mix "Sus pedidos" with neutral "Pedidos
  recientes" so the page doesn't read like a chatbot.

---

## Visual Foundations

### Colors

Two brand colours carry the system: **Navy `#002D72`** (the logo blue) and
**Orange `#FF6900`** (single accent, reserved for moments of attention —
status pills, hero accents, the "UI Kit" wordmark). Everything else is a
supporting blue-grey palette.

- **Navy** appears on full-bleed surfaces: side menu, hero block, alert
  text, primary headings on white.
- **Orange** is used sparingly — never for a default primary button
  surface; mostly for status / category banding and one-off attention
  marks. Primary buttons are blue-on-blue, not orange.
- Pale blue `#E7F0FF` is the working background tint for grouped surfaces
  and the colour of every shadow (see Elevation).

See `colors_and_type.css` for the full palette.

### Typography

- **Display + UI**: *Infra* (Atelier Triay, proprietary) at weights
  Regular, SemiBold, Bold. The kit's full type scale is
  48/32/24/18/16/14/12 with line-heights 72/48/36/27/24/21/18.
- **Body / form input text**: *Open Sans* Regular, 12–16px.
- **No serif. No mono.** Everything is geometric sans.

**FONT SUBSTITUTION (flag for the user)** — Infra is paid; we substitute
**Manrope** (Google Fonts) until the official Infra files are added to
`fonts/`. Manrope matches Infra's geometric construction and slightly
condensed feel. Drop `Infra-Regular.woff2`, `Infra-SemiBold.woff2`,
`Infra-Bold.woff2` into `fonts/` and adjust the `@font-face` block in
`colors_and_type.css` to switch back.

### Spacing

8-point grid. Half-step 4px allowed in compact cases. Common values:
8, 16, 24, 32, 48, 64. Cards pad 32–48px, dialog content typically 24.

### Layout & grids

- **Desktop**: 12-column grid inside a 1920×1080 frame. Two header
  variants — *opened menu* (264px side rail) and *collapsed menu* (72px
  rail).
- **Tablet**: 8-column, side rail collapses to 104px.
- **Mobile**: full-width with bottom-anchored navigation.
- Fixed elements are the side menu and the 72px header bar. Everything
  else scrolls.

### Backgrounds

- **Default app background**: `#FBFBFB` — near-white grey.
- **Surface cards**: pure white with the tinted blue shadow.
- **Hero / login / front page**: full-bleed photograph of steel-mill
  imagery (saved as `assets/hero-bg.png`) tinted with a 75% navy overlay
  and a left-to-right navy gradient that fades from solid to transparent.
  Never use the photo unfiltered.
- **No hand-drawn patterns, no textures, no noise.**

### Shadows / elevation

This is the system's signature visual move: shadows are **pale blue, not
gray**.

```
default card:   16px 16px 16px 0 rgba(229,236,255,0.8)
fixed-down bar: 0 16px 16px 0 rgba(229,236,255,0.8)
fixed-up bar:   0 -16px 16px 0 rgba(229,236,255,0.8)
fixed-left:    -16px 0 16px 0 rgba(229,236,255,0.8)
fixed-right:   16px 0 16px 0 rgba(229,236,255,0.8)
heavy drop:    0 4px 4px 0 rgba(0,0,0,0.25)
```

The tint colour matches the lightest blue in the palette, so every
elevation reads as "blue-on-blue" rather than "thing-on-white".

### Borders

- 1px solid for default inputs/cards.
- Default input border: `#5F5F5F` (mid-gray, surprisingly heavy).
- Active / primary border: `#0048B8` (brand blue).
- Error border: `#DB0000` paired with `#FFEDED` fill.
- Cards usually omit borders entirely and lean on the blue shadow alone.

### Corner radii

- `8px` for buttons and inputs (default)
- `24px` for cards
- `48px` for foundation sheets and major surfaces
- `80px` (pill) for status badges and the front-page status indicator
- `4px` only for tight chips / small visual elements

### Transparency

The kit publishes a transparency scale for layering navy / black:
**35%, 25%, 10%, 5%, 2%** — used for hover tints, dim overlays, and
the front-page photo treatment.

### Animation

The kit doesn't ship motion specs. Defaults applied here:

- 120–200ms for hover / focus state changes
- 200–320ms for menu transitions
- Easing: `cubic-bezier(0.2, 0, 0, 1)` (standard) for general motion,
  `cubic-bezier(0.16, 1, 0.3, 1)` (ease-out-expo) for entrance.
- **No bounces.** No springy / playful motion. Match the industrial tone.

### Hover / press / focus

Lifted from the Buttons / Cards component states in Figma:

- **Hover** (primary button): fill stays blue, border darkens. Cards get
  a brighter shadow.
- **Focused**: 1px solid blue ring (the brand blue `#0048B8`) with no
  outer ring offset. Inputs swap their gray border to blue.
- **Pressed**: fill desaturates to a lighter blue tint (`#83B4FF` /
  navy-on-light). No shrink, no scale.
- **Disabled**: muted gray fill, no shadow, body opacity ~50%.

Tints / backgrounds change on state; **transforms (scale, translate) do
not.** Avoid scale-down press animations — they read as consumer.

### Imagery vibe

The one available brand photo (`assets/hero-bg.png`) is a cool steel-mill
interior shot, deeply tinted navy. Any imagery added later should follow:

- Cool tones / industrial subject matter (mills, scaffolding, structural
  steel)
- Heavy navy tint or duotone — never raw colour photography
- No people-centric stock photography; no hands-on-keyboard

### Component dimensions (reference)

- Header bar: 72px tall (desktop), 64px tablet, 88px mobile
- Side menu rail: 264px opened / 72px collapsed (desktop)
- Cards (image card): 384×472px
- Standard button: 48px tall, 8px radius
- Standard input: 48px tall, 8px radius, 16px internal padding
- Alert bar: 77px tall with an 8px coloured "band" on the left edge

---

## Iconography

The kit ships a custom 24px line-icon family. Stroke-only, ink colour
`#231F20` (a near-black `rgb(35,31,32)`), no fill, slightly rounded
joints. Three sizes are present: **16px, 24px, 32px**.

### Coverage

The full set, by name: Add, AddV2, Attach, Box, Calendar, Camera, Cart,
Close, Document, Documents, Down, Download, Edit, Error, Exchange,
Filter, Forbbiden (sic), Gear, Hide, Home, Information, Left, Like, Link,
List, Load, Location, Logout, Mail, Men (hamburger menu), More,
MoreVertical, No (alert), Notification, Ok, OkV2, Open (eye), Order,
Phone, Power, Print, QuoteList, Remove, RemoveV2, Right, Save, Search,
Secured, Send, Share, Shipment, Sort, Time, Trash, Up, Upload, User,
View, Warning. Plus country flags: Mexico, USA.

### What ships in `/assets/icons/`

A curated subset of **39 of the most-used icons**, copied directly out of
the Figma file as individual `.svg` files. Each has been normalized to a
24×24 viewBox and stroked via `fill="currentColor"`, so you can recolour
them with CSS `color`. List:

```
add (placeholder)  attach  box  calendar  camera  cart  document  documents
down  edit  filter  gear  hide  home  left  like  link  list  location
mail  notification  ok  ok-v2  open  order  phone  power  print
quote-list  right  save  search  secured  send  share  trash  up  user  view
```

The full 16/24/32px set exists in Figma but a handful — Close, Information,
Error, OK (filled), No, Forbbiden, RemoveV2 — are built from inline stroke
paths in Figma instead of standalone SVG files. For those we substitute
**Lucide** icons (CDN: `https://unpkg.com/lucide@latest`) which match the
1.5px stroked aesthetic. Flag is in the codebase via the `data-icon-sub`
attribute on substituted glyphs.

### Usage

```html
<!-- preferred: CSS-recolourable line icon -->
<img src="assets/icons/cart.svg" width="24" height="24" class="da-icon">

<style>
  .da-icon { color: var(--da-navy); }  /* currentColor */
</style>
```

For substituted icons:

```html
<!-- Lucide fallback (matches stroke weight) -->
<i data-lucide="x" data-icon-sub="figma-not-exported"></i>
```

### No emoji, no unicode dingbats

The kit uses zero emoji and no unicode arrow/star characters as icons.
Even the asterisk (`*`) used in mandatory-field labels is just a typed
glyph, not a stylised symbol.

### Logos

- `deacero-logo-dark.svg` — circular DA monogram in navy on transparent
- `deacero-logo-dark-ii.svg` — same, "Industrial Intelligence" variant
- `deacero-logo-white.svg`, `deacero-logo-white-no.svg`,
  `deacero-logo-white-ii.svg` — white versions for navy backgrounds

The mark is a stylised "D" overlapping an "A" inside a circle. **NEVER**
redraw it or modify proportions; always use the SVG. The full lockup
"DEACERO" wordmark is built from per-glyph vectors in Figma and isn't
exported as a single file — when you need a horizontal wordmark, set
"DEACERO" in `Manrope ExtraBold` letter-spaced `0.04em` next to the
monogram. Mark this with a comment so the user knows to swap in the real
artwork later.

---

## Caveats & known limitations

- **Font substitution.** Infra → Manrope. Drop real Infra files into `fonts/` to restore.
- **Icon substitutions** for 7 inline-path icons (see Iconography). Documented.
- **Illustrations** in the Figma file are complex multi-path vectors (catalogue category illustrations: "Crear nueva cotización", "Orden de fabricación", "Seguimiento de pedido", "Mallas y alambres", "Perfiles", "Master document"). They didn't export cleanly as single SVGs; the UI kit uses tinted placeholder tiles instead. **Ask the user to provide the illustration source files** if you need pixel-perfect coverage.
- **No mobile or tablet UI kit recreations** in this initial pass — only the desktop portal. Components are responsive-friendly but not battle-tested at small widths.
- **No codebase or production CSS** was attached, so motion, hover gradient timing, etc., are inferred.
