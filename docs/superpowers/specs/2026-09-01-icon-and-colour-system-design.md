# Icon and colour system

**Status:** proposed
**Date:** 2026-09-01
**Affects:** `ocrapp/static/app.css`, `ocrapp/static/app.js`,
`ocrapp/static/index.html`

## Problem

Icons and colours accumulated ad hoc, one glyph at a time, with no shared
vocabulary. Three concrete symptoms:

1. **Glyphs were hard-coded at each use site** — `✎` in a CSS `content:`, `⚠`
   as a `⚠` escape in a template literal, `↓` inline in two different
   functions. Changing one meant grepping two files in two syntaxes.
2. **Mixed visual registers.** The Unicode glyphs are typographic marks that
   inherit the serif body font; a colour emoji (🧠, briefly) rendered as a
   full-colour bitmap that matched nothing around it. Neither is a designed
   icon set.
3. **Colours were reused across unrelated meanings.** Amber `#b45309` meant
   "low OCR confidence" — and was then also used for the inference marker, so
   two independent signals rendered identically. There was no written rule
   preventing the next such collision.

## Requirements

### Icons

**R1 — One icon set: Lucide.** Every icon in the app comes from
[Lucide](https://lucide.dev). No mixing sets, no ad-hoc Unicode glyphs, no
emoji.

*Why Lucide over Flaticon:* Lucide is **ISC licensed** — no attribution
required anywhere, including on the public site that `build_site.py` generates.
Flaticon's free tier requires visible attribution on published work, which would
put a credit obligation on the corpus site for the sake of five glyphs. Lucide
also ships each icon as a standalone SVG file, which is what makes R2 possible.

**R2 — Icons are inlined as data-URI CSS masks; no build step, no runtime
fetch.** Each icon is one `--icon-<name>` custom property in `:root` holding a
URL-encoded SVG. Elements render it through the shared `.ico` class.

*Why not the alternatives:* an icon font, an SVG sprite sheet, or the Lucide npm
package would each add a build step or a network request to a codebase whose
defining constraint is that it is **no-build vanilla JS**. Inlined masks keep
that intact: no extra request, no flash of missing icons, works offline.

**R3 — Icons inherit `color`.** `.ico` uses `mask` + `background-color:
currentColor`, never `background-image`. One icon definition therefore serves
every colour state, and an icon inside a coloured element is automatically
correct.

**R4 — An icon never carries meaning alone.** Every icon is accompanied by
visible text, a `title`, or an `aria-label`. Icons are `<span class="ico">` with
no text content, so a screen reader gets nothing from the glyph itself.

**R5 — Adding an icon means adding a token.** Copy the `<path>` data from the
Lucide source, URL-encode the whole `<svg>`, add one `--icon-*` line. Never
hard-code a glyph at a use site. The rule is stated in the stylesheet header so
it is visible where it is violated.

**R5a — Icon tokens are named for the shape; colour tokens for the purpose.**
`--icon-pencil`, not `--icon-edited`. `--c-human`, not `--c-green`.

*Why the two differ:* a colour token has exactly one meaning by R6, so the
purpose **is** the definition. An icon is a reusable shape that may legitimately
serve several purposes — `triangle-alert` marks a footnote mismatch today and
could mark an export error tomorrow. A purpose-named icon token forces a choice
between a misleading name and two identical SVGs under different names, which is
the duplication a token layer exists to prevent.

Shape-naming also preserves traceability, which R5 depends on: the token name
matches the Lucide filename exactly (`--icon-triangle-alert` ↔
`triangle-alert.svg`), so any icon can be found, verified, or upgraded at the
source. `--icon-footnote-mismatch` would sever that link.

**The purpose lives in the rule that binds them**, which is the layer that
already exists:

```css
.blk.ann::after {                          /* purpose: a human edited this */
  mask: var(--icon-pencil);                /* shape  */
  background-color: var(--c-human);        /* meaning */
}
```

### Colour

**R6 — Each hue means exactly one thing.** The vocabulary, as tokens in
`:root`:

| Token | Hue | Meaning |
|---|---|---|
| — | violet `#7c3aed` | app chrome, links, active state |
| `--c-human` | green `#16a34a` | a human edited this |
| `--c-inferred` | teal `#0f766e` | the machine inferred this |
| `--c-inferred-soft` | pale teal `#99c6c1` | an inferred value since vetted |
| `--c-lowconf` | amber `#b45309` | low OCR confidence |

Block-*type* colours (`TYPE_COLORS` in `app.js`) are a separate categorical
scale and are not part of this semantic vocabulary.

**R7 — teal-700, specifically.** `#0f766e` was chosen over the more obvious
teal-600 `#0d9488` for two measured reasons:

- **Contrast:** 5.47:1 on white, clearing WCAG AA for small text. teal-600
  manages only 3.74:1 and would fail.
- **Separation:** 16° of hue from the `#0891b2` cyan that tags `references`
  blocks — and `references` blocks are exactly the ones carrying a `unit_type`
  guess, so the two marks appear together constantly.

**R8 — State is never carried by colour alone.** Where an icon has two states,
the **shape** differs too, so the distinction survives greyscale printing and
colour-blind vision. Concretely: sparkles = an open guess, plain diamond = a
vetted one.

## Current icon inventory

Token names match the Lucide filename exactly (R5a).

| Token | Lucide source | Used for |
|---|---|---|
| `--icon-pencil` | `pencil.svg` | block edited by a human (`.blk.ann`) |
| `--icon-sparkles` | `sparkles.svg` | machine-inferred, not yet vetted |
| `--icon-diamond` | `diamond.svg` | machine-inferred, vetted |
| `--icon-triangle-alert` | `triangle-alert.svg` | footnote marker/target mismatch |
| `--icon-arrow-down` | `arrow-down.svg` | worst-token confidence badge |

## Verification

- `test_inferred_marker_does_not_reuse_the_low_confidence_colour` — asserts the
  provenance rules never reference `#b45309`. (R6)
- `test_inferred_icon_carries_a_text_label` — asserts `aria-label` and `title`
  are set. (R4)
- Rendered check: all five icons screenshot correctly under headless Chrome with
  colour inheritance working.

## Consequences

- **Icons cost bytes, not requests.** Five inlined SVGs add ~4 KB to `app.css`,
  uncompressed. That is cheaper than one HTTP request for a sprite sheet and it
  cannot fail to load.
- **`mask` needs the `-webkit-` prefix.** Still required for Safari; both
  properties are written at every use site. A future cleanup can drop the prefix
  once the baseline moves.
- **Lucide is vendored, not tracked.** The SVG path data is copied into the
  stylesheet, so a Lucide upgrade will not propagate automatically. This is
  deliberate — five icons do not justify a dependency — but it means a visual
  refresh is a manual re-copy.
