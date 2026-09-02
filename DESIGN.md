---
name: PageSage
description: A conservator's bench for Sanskrit OCR, and the quiet reading wall it feeds.
colors:
  # ── Reading site: the manuscript palette ──
  aged-leaf: "#faf8f4"
  iron-gall-ink: "#1a1714"
  burnt-sienna: "#7a4b2a"
  fibre-line: "#e2ddd3"
  faded-marginalia: "#8a8175"
  reference-grey: "#a49a89"           # footnote text on the reading wall
  target-highlight: "#fdf3d7"         # the :target flash when a footnote is jumped to
  aged-leaf-night: "#16140f"
  iron-gall-ink-night: "#e8e3da"
  burnt-sienna-night: "#c9915f"
  fibre-line-night: "#322d25"
  faded-marginalia-night: "#918876"
  # ── Editor: the five-hue signal vocabulary ──
  chrome-violet: "#5b21b6"
  chrome-violet-bright: "#7c3aed"
  chrome-violet-wash: "#ede9fe"
  chrome-violet-deep: "#6d28d9"      # .ttl, a shade under chrome-violet
  chrome-violet-edge: "#ddd6fe"      # border on an active violet chip
  chrome-violet-tint: "#7c3aed0f"    # 6% wash: selected-block background
  chrome-violet-flash: "#7c3aed45"   # 27%: the one-shot select flash, fades to tint
  human-green: "#16a34a"
  human-green-deep: "#15803d"        # hover on an active verify stamp
  human-green-tint: "#16a34a14"      # 8% wash behind a stamp hover
  human-green-soft: "#4a9a68"        # a cleared attention counter
  inferred-teal: "#0f766e"
  inferred-teal-soft: "#99c6c1"
  inferred-teal-deep: "#115e59"      # hover on a provenance button
  lowconf-red: "#dc2626"
  lowconf-amber: "#b45309"
  lowconf-amber-ink: "#a8763a"       # the attention counter's own label
  lowconf-amber-edge: "#eaba6d"      # its hover border
  lowconf-amber-wash: "#fdf3e2"      # its hover fill
  link-blue: "#1d4ed8"               # footnote links -- the one blue in the editor
  refs-cyan-ink: "#0e7490"           # `references` body text, darker than type-references
  # ── Editor: block-type coding ──
  type-title: "#7c3aed"
  type-text: "#2563eb"
  type-references: "#0891b2"
  type-table: "#64748b"
  type-image: "#db2777"
  type-header: "#9aa0a6"
  # ── Editor: chrome neutrals ──
  # Two ramps on purpose. The cool greys are UI furniture (borders, disabled
  # text); the warm ones share the reading surface's hue so panels sitting on
  # bench-surface do not read as a different material.
  bench-surface: "#f4f2ee"
  bench-panel: "#ffffff"
  bench-ink: "#111111"
  bench-rule: "#cccccc"
  bench-quiet: "#999999"
  bench-ink-soft: "#444444"          # secondary control text
  bench-ink-muted: "#666666"          # tertiary: threshold labels, gear
  bench-grey: "#888888"               # page-nav "of N", footnote body
  bench-grey-cool: "#a1a1aa"          # zinc: an annotated row's icon
  bench-grey-slate: "#6b7280"         # the footnote map's caption
  bench-rule-soft: "#dddddd"          # the header's bottom rule
  bench-rule-faint: "#eeeeee"         # rules inside a popover
  bench-rule-cool: "#d1d5db"          # dashed rule above the footnote map
  # Warm ramp -- these carry bench-surface's hue, not neutral grey.
  bench-warm-ink: "#6b6660"           # the current book's name
  bench-warm-quiet: "#b0aca6"         # uppercase group labels
  bench-warm-faint: "#c4c1bb"         # an icon that only appears on hover
  bench-warm-dim: "#b8b5af"           # a zeroed counter
  bench-warm-rule: "#d8d5cf"          # table cell borders
  bench-warm-line: "#e5e3df"          # the 8px band between pages
  bench-warm-hair: "#f2f0ec"          # hairline between rail rows
  bench-warm-hover: "#f1f0ed"         # page-nav button hover
  bench-warm-sunk: "#f6f5f3"          # a recessed well
  bench-rule-mid: "#bbbbbb"           # a mid-weight rule
  bench-warm-edge: "#c9c6c0"          # the scan pane's border
  # ── Ink-on-white alphas ──
  # Borders and hover washes are black at low alpha, not opaque greys, so they
  # darken whatever they sit on instead of fighting it. One scale, four steps.
  ink-a04: "#0000000a"                # 4%: hover wash on a control
  ink-a05: "#0000000d"                # 5%: a sunken field
  ink-a06: "#0000000f"                # 6%: the faintest rule
  ink-a12: "#0000001f"                # 12%: grip hairline at rest
  ink-a13: "#00000022"                # 13%: the standard control border
  ink-a07: "#00000011"                # 7%: an inner divider
  ink-a03: "#11111108"                # 3% of bench-ink: barely-there tint
  panel-veil: "#fffffff2"             # 95% white: the blurred sticky bar
  # ── Status pairs (ink + wash), used by the popover and stamp components ──
  status-amber-ink: "#8a4b09"
  status-amber-wash: "#fffbf2"
  status-amber-edge: "#f5d9a8"
  status-green-ink: "#166534"
  status-green-wash: "#f3fdf6"
  status-green-edge: "#bbf7d0"
  # ── Zinc: the cool grey used only where a control must read as machine UI ──
  zinc-ink: "#18181b"
  zinc-mid: "#3f3f46"
  zinc-soft: "#52525b"
  zinc-quiet: "#555555"
typography:
  display:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "1.9rem"
    fontWeight: 600
    lineHeight: 1.2
  body:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "1.05rem"
    fontWeight: 400
    lineHeight: 1.75
  verse:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "1.1rem"
    fontWeight: 400
    lineHeight: 1.75
  title:
    fontFamily: "system-ui"
    fontSize: "15px"
    fontWeight: 700
    letterSpacing: "-0.2px"
  control:
    fontFamily: "system-ui"
    fontSize: "12px"
    fontWeight: 600
  # Two steps between control (12px) and mono (10px). Both are real and reused:
  # 11px is secondary control text, 13px is editor body copy.
  caption:
    fontFamily: "system-ui"
    fontSize: "11px"
    fontWeight: 400
  field:
    fontFamily: "'Noto Serif Devanagari', Georgia, serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "system-ui"
    fontSize: "9px"
    fontWeight: 600
    letterSpacing: "0.6px"
  tile-numeral:
    fontFamily: "system-ui"
    fontSize: "34px"
    fontWeight: 300
    lineHeight: 0.82
    letterSpacing: "-1.5px"
    fontFeature: "tabular-nums"
  mono:
    fontFamily: "ui-monospace, monospace"
    fontSize: "10px"
    fontWeight: 600
  # ── Reading site (site.css). Sized in rem, not px: the editor's chrome is
  # fixed UI, but the reading wall must scale with the reader's own setting. ──
  site-heading:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "1.25rem"
    fontWeight: 600
  site-book-link:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "1.15rem"
    fontWeight: 400
  site-commentary:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "0.97rem"
    fontWeight: 400
  site-annotation:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "0.88rem"
    fontWeight: 400
  site-source:
    fontFamily: "'Noto Serif Devanagari', Georgia, 'Times New Roman', serif"
    fontSize: "0.85rem"
    fontWeight: 400
rounded:
  none: "0"
  xs: "2px"
  sm: "3px"
  md: "4px"
  lg: "5px"
  xl: "6px"
spacing:
  xs: "3px"
  sm: "5px"
  md: "9px"
  lg: "14px"
  xl: "18px"
  reading-gutter: "1.5rem"
  reading-measure: "42rem"
components:
  toggle:
    backgroundColor: "{colors.bench-panel}"
    textColor: "#444444"
    typography: "{typography.control}"
    padding: "4px 9px"
  toggle-active:
    backgroundColor: "{colors.chrome-violet-wash}"
    textColor: "{colors.chrome-violet}"
    typography: "{typography.control}"
    padding: "4px 9px"
  attn-counter:
    backgroundColor: "#fffbf2"
    textColor: "#8a4b09"
    rounded: "{rounded.lg}"
    typography: "{typography.control}"
    padding: "4px 9px"
  attn-counter-clear:
    backgroundColor: "#f3fdf6"
    textColor: "#166534"
    rounded: "{rounded.lg}"
    typography: "{typography.control}"
    padding: "4px 9px"
  block-id-chip:
    backgroundColor: "#0000000d"
    textColor: "#555555"
    rounded: "{rounded.sm}"
    typography: "{typography.mono}"
    padding: "0 5px"
  type-tag:
    textColor: "{colors.bench-panel}"
    rounded: "{rounded.sm}"
    typography: "{typography.label}"
    padding: "1px 6px"
  rail-row:
    backgroundColor: "{colors.bench-panel}"
    textColor: "#3f3f46"
    padding: "8px 9px"
  rail-row-current:
    backgroundColor: "{colors.chrome-violet-wash}"
    textColor: "{colors.chrome-violet}"
    padding: "8px 9px"
  field-input:
    backgroundColor: "{colors.bench-panel}"
    textColor: "{colors.bench-ink}"
    rounded: "{rounded.md}"
    padding: "5px 6px"
  toast:
    backgroundColor: "{colors.bench-ink}"
    textColor: "{colors.bench-panel}"
    rounded: "{rounded.xl}"
    typography: "{typography.control}"
    padding: "8px 14px"
---

# Design System: PageSage

## Overview

**Creative North Star: "The Conservator's Workbench"**

PageSage is two rooms with one door between them. In the first, a conservator
works on a damaged manuscript under strong light: every instrument is out, every
seam is visible, the machine's uncertainty is measured and marked in the margin.
In the second, the restored text hangs on a wall — warm, quiet, uninterrupted —
and none of the apparatus is in the frame. The **editor** is the bench. The
**public reading site** is the wall. That they look nothing alike is the
philosophy, not an inconsistency to reconcile.

The bench is **dense, but restraint-first**. Controls are 12px system-ui and
packed tight, because the operator is scanning a thousand-page book and every
row of vertical space is a row of work not visible. Yet colour is rationed: the
chrome is grey and violet, and the four signal hues appear only where the data
earns them. A well-annotated page is visually silent. A page with a broken
footnote link is not. The bench never decorates — a shadow means "this floats
above the scroll", a colour means "this is a state", and nothing carries weight
merely to look designed.

The wall is the opposite discipline. One serif family (Noto Serif Devanagari)
sets both Devanagari and IAST Latin, one 42rem measure, hairline rules, and a
warm paper ground that shifts to a dark manuscript tone by system preference.
The reader is here to read a verse, so the interface's ambition is to disappear:
no shadows, no chrome, no colour beyond a single earth-brown accent on links.
Where the bench shows its machinery, the wall hides all of it — the confidence
score, the bounding box, the block id, and the private note never cross the
door.

**Key Characteristics:**

- Two deliberate visual worlds — instrument-dense bench, near-monochrome wall
- Colour is state, never decoration; the resting UI is grey
- Every signal survives greyscale (shape and border-style carry it too)
- One serif family covers Devanagari and IAST; no CDN, no second face
- Flat by default — depth only where something is genuinely fixed or transient
- Reasoning lives in the CSS beside the rule that encodes it

## Colors

Two palettes serve two rooms: a warm manuscript set for reading, and a rationed
signal vocabulary for work.

### Primary

- **Burnt Sienna** (`#7a4b2a`): the reading site's only accent. Links, hover
  states, and the printed-page marker on hover. Nothing else on the wall is
  chromatic, which is what gives one brown its authority. Lifts to `#c9915f` in
  dark mode so it stays legible on the night ground.
- **Chrome Violet** (`#5b21b6`, bright `#7c3aed`, wash `#ede9fe`): the bench's
  application chrome. Active toggles, the current rail row, drag handles under
  grab, and the app's own links. It is the one hue that means "the app", not
  "the data" — which is precisely why no data state is allowed to use it.

### Secondary — the signal vocabulary

Four hues, each carrying one meaning about the *state of a block*.

- **Human Green** (`#16a34a`): a person edited this. The pencil marker on an
  annotated block, the verify stamp on a reviewed page, and the zero state of
  the attention counter.
- **Inferred Teal** (`#0f766e`, vetted `#99c6c1`): the machine guessed this.
  Chosen at teal-700 for two reasons that must survive any future adjustment —
  it clears 5.47:1 on white, and it sits 16° off the `#0891b2` cyan that tags
  `references` blocks, which are exactly the blocks most likely to carry a
  guess. The soft variant marks a guess a human has vetted.
- **Low-Confidence Red** (`#dc2626`, muted text `#b45309`): the OCR doubts its
  own reading. The 3px inset bar beside a block, the corner tick on its box.
- **Footnote Amber** (`#b45309`): a footnote link that never resolved — an
  orphan marker or an uncited note.

### Tertiary — block-type coding

Six hues encoding Mistral's semantic `type`, used only inside the editor's scan
overlay and text pane, and always accompanied by the legend and a text tag:
**Title Violet** (`#7c3aed`), **Text Blue** (`#2563eb`), **References Cyan**
(`#0891b2`), **Table Slate** (`#64748b`), **Image Magenta** (`#db2777`),
**Header Grey** (`#9aa0a6`).

### Neutral

- **Aged Leaf** (`#faf8f4`): the reading ground. Warm, not white — a white page
  under a serif Devanagari face reads clinical, and these are printed books.
- **Iron-Gall Ink** (`#1a1714`): reading text. Near-black with a brown cast,
  matching the ink of the sources rather than a screen default.
- **Fibre Line** (`#e2ddd3`): every rule and divider on the wall. Hairline only.
- **Faded Marginalia** (`#8a8175`): source notes, page markers, the home link.
- **Bench Surface** (`#f4f2ee`) / **Bench Panel** (`#ffffff`): the editor's
  scrolling ground and its fixed panels. The panel is the only pure white in
  the system.

### Named Rules

**The One Hue One Meaning Rule.** In the editor, each signal hue carries exactly
one meaning: violet is chrome, green is human, teal is machine, red is low OCR
confidence, amber is a broken footnote link. Before introducing a colour for a
new signal, check whether an existing hue already means that thing. Adding a
sixth is allowed when a genuinely new semantic category appears — but it must be
documented here with its reasoning, the way the four existing ones are.

**The Paired Attention Rule.** Red and amber are the two "needs attention"
signals and always appear together as a channel. Wherever one can show — the
block's inset bar, the scan's corner tick, the rail row's edge — so can the
other, and a block carrying both shows a split of the two rather than one
silently winning.

**The Rationed Colour Rule.** The resting bench is grey. Chrome, labels,
counters, and unproblematic blocks all sit in neutrals; colour is spent only
where a state exists. A page with nothing wrong should look like nothing is
wrong.

**The One Accent Rule.** The reading site has exactly one accent colour. Type
colour, confidence, provenance, and every other editor signal is stripped at the
door — the wall shows the text, its structure, and its attribution, nothing more.

## Typography

**Reading Font:** Noto Serif Devanagari (with Georgia, Times New Roman fallback)
**Interface Font:** system-ui
**Mono Font:** ui-monospace

**Character:** One serif family carries the entire reading experience because it
is the only one verified to carry the whole job — all 65 Devanagari characters
*and* all 58 IAST Latin characters present, with the GSUB shaping tables
(`akhn`, `half`, `cjct`, `rkrf`, `rphf`, `nukt`, `blwf`) that conjuncts like
क्ष्म्र्य and ऋद्धिः require. Self-hosted as woff2 under `static/fonts/` (SIL
OFL). The interface, by contrast, uses no webfont at all: system-ui at 12px is
faster, sharper at small sizes, and keeps the bench feeling like an instrument
rather than a document.

### Hierarchy

- **Display** (600, 1.9rem, 1.2): the book title on a reading page. The only
  large type on the wall.
- **Body** (400, 1.05rem, 1.75): reading text, capped at a 42rem measure. The
  generous leading is for Devanagari, whose above- and below-base marks need
  vertical room that a 1.5 line-height crowds.
- **Verse** (400, 1.1rem, `white-space: pre-wrap`): `mula` units keep their
  printed line breaks and take a 2px left rule; prose reflows. This is the one
  typographic distinction the wall makes between unit types.
- **Title** (700, 15px system-ui, -0.2px): the editor's product mark.
- **Control** (600, 12px system-ui): every toggle, counter, button, and select
  on the bench. One size for nearly all interactive text — the density comes
  from tight padding, not from shrinking type further.
- **Label** (600, 9px system-ui, 0.6px, uppercase): the group labels naming what
  each cluster of controls acts on (`book` / `scan` / `text`).
- **Tile Numeral** (300, 34px/0.82 system-ui, -1.5px, tabular): the page number
  in the rail. Light weight at large size so it reads as a tile rather than a
  heading, and tabular figures so 8 and 88 share a left edge while scrolling.
- **Mono** (600, 10px ui-monospace): block ids and confidence scores — anything
  meant to be copied or compared column-wise.

### Named Rules

**The Two Voices Rule.** Serif is for the text being studied; system-ui is for
the machinery studying it. A control never uses the reading face, and reading
content never uses system-ui. The one intentional crossing is the editor's
`text` textarea, which is serif — because what you are typing there *is* the
text.

**The Tabular Figures Rule.** Any number that appears in a scrolling column or
updates in place — page numbers, block counts, confidence scores — uses tabular
figures. Digits that shuffle horizontally as you scroll are unreadable at rail
speed.

## Layout

**The reading site** is a single centred column: 42rem maximum measure, 1.5rem
gutters, 3rem top padding on the header, 6rem of bottom air. Printed-page
markers float into the left margin at `-3.2rem` so the citation stays available
without entering the reading column; below 46rem they fall inline. There is no
grid and no sidebar — the column is the whole layout.

**The editor** is a three-zone fixed frame around a scrolling centre:

- A **46px sticky bar** across the top, which must never wrap. The `.scan` and
  `.ed` top offsets are pinned to that height, so a wrapping bar overlaps the
  panes below it. Nav is pushed right with `margin-left: auto` to keep the row
  on one line at any width.
- A **164px fixed page rail** on the left (`--railw`) and a **resizable editor
  rail** on the right (`--edw`, default 320px). Both are `position: fixed` so
  they stay put while the page list scrolls.
- The centre is a **CSS grid per page** (`var(--scanw) 8px 1fr`): scan pane, an
  8px drag gutter, then text. Pane widths live on `:root`, not per page — a
  section is rendered per page, so per-page state would drift as you navigate.
  Widths persist in `localStorage`.

Below **900px** the editor collapses to one column: the grid becomes `1fr`, and
the drag grips and page rail are dropped. The rail is an affordance rather than
content, so it goes before the text column does.

**Spacing rhythm** on the bench is tight and odd-numbered — 3 / 5 / 9 / 14 /
18px — which reads as deliberate density rather than a loosely-followed 8pt
grid. The reading site uses rem-based vertical rhythm instead (1.1rem between
units, 1.6rem around verse, 2.4rem before a heading).

### Named Rules

**The Reserved Gutter Rule.** `#app` always reserves the editor rail's width,
whether or not the editor is open. Adding the gutter on open reflows every block
and the page jumps vertically on the first click.

**The Floor Every Collapsible Rule.** Both consumers of `--edw` floor their
width (`max(var(--edw), 16px)` for padding, `8px` for the grip). Without the
floor, collapsing the editor to zero leaves the text column running under the
drag handle with no way to grab it back.

**The Page-Count-Blind Rule.** No affordance may render one element per page.
Page nav is a number input, not a row of links; the rail is a virtualisable list
of tiles, not thumbnails. A real volume is 868+ pages, and the fixture's 13 will
lie to you.

## Elevation & Depth

**Flat by default.** Neither surface uses shadow to suggest material or to
decorate. Depth exists for exactly two reasons: something is **fixed in space
while content scrolls past it**, or something is **transient and overlaid**.
Everything else — blocks, cards, controls, rows, tags — is flat, and carries
state through border, inset bar, and fill instead.

The reading site has **no shadows at all**. Structure there is hairline rules
(`#e2ddd3`) and whitespace, full stop.

### Shadow Vocabulary

- **Fixed-left** (`box-shadow: 4px 0 14px #0000000a`): the page rail. Directional
  and nearly invisible — it says "this edge is anchored", not "this is raised".
- **Fixed-right** (`box-shadow: -4px 0 14px #0000000f`): the editor rail. Same
  role, mirrored.
- **Transient overlay** (`box-shadow: 0 4px 14px #0000001f`): the ⚙ settings
  popover. The strongest shadow in the system, and reserved for things that
  appear and disappear.
- **Focus/selection ring** (`outline: 2px solid`, `outline-offset: 1px`): not a
  shadow. Selection uses a black outline; hover uses the block's own type colour;
  keyboard focus uses a black outline. These are three visually distinct states
  and must stay so.

### Named Rules

**The Anchored-or-Transient Rule.** A shadow is permitted only when the element
is fixed while content scrolls beneath it, or when it is a transient overlay.
Never for rest-state hierarchy, never for a card, never for a button.

**The Backdrop Blur Pairing Rule.** Wherever a translucent surface sits over
scrolling content (`#fffffff2`), it carries `backdrop-filter: blur(6px)` — the
top bar and the rail's filter chips both do. Translucency without the blur lets
Devanagari strokes read through and turns both layers to mush.

## Shapes

The form language is **small radii and hairline borders**. Nothing on either
surface is pill-shaped, and nothing is sharply architectural either; corners are
softened just enough to read as controls (2–6px) while the reading site is
almost entirely square.

- **Radius scale:** 2px (tags, id chips), 3px (rail filter chips, legend
  swatches), 4px (nav buttons, inputs, text blocks' right corners), 5px
  (toggles, the attention counter, the verify stamp), 6px (the popover, the
  toast). Larger than 6px appears nowhere.
- **Borders** are `1px solid` hairlines, most often expressed as alpha over the
  surface (`#0002`, `#0001`) rather than a fixed grey, so a control reads
  correctly on both the white panel and the warm ground.
- **The asymmetric block.** A text block is `border-radius: 0 4px 4px 0` — square
  on the left where its 4px type-colour bar runs, rounded on the right. The bar
  is the block's spine and must meet the edge flush.
- **Dashed means doubt.** A dashed border is reserved for problem states: a
  low-confidence or unresolved box on the scan (`2px dashed`), and the dashed
  top rule on a footnote map. Nothing decorative is ever dashed.
- **Signals survive greyscale.** Provenance uses shape as well as hue — a
  **sparkle** for an open guess, a plain **diamond** for a vetted one — so a
  monochrome or colour-blind reading still distinguishes the states.

### Named Rules

**The Left-Edge Channel Rule.** A block's left edge is a stack of meaning read
outward: a 4px type-colour bar, a 2px spacer in the page ground, then a 3px
problem bar (red, amber, or split). The block's 12px left padding absorbs all of
it, so no text ever shifts when a state appears or clears.

**The Shadow-Order Rule.** `box-shadow` insets paint first-on-top, so the
background-coloured spacer must be declared *before* the coloured bar it
separates. Never trim an inset with a negative spread — it shrinks the shadow on
every side at once.

## Components

### Toggles (segmented control)

Grouped into a bordered, `overflow: hidden` container so the set reads as one
control. Each is a `<label>` wrapping a hidden checkbox.

- **Shape:** the container rounds (5px); the children are square, separated by
  1px hairlines, with the last child's divider removed.
- **Rest:** white ground, `#444` text, 12px/600 system-ui, `4px 9px` padding.
- **Hover:** `#0000000a` — a wash, not a colour change.
- **Active:** `.tg:has(:checked)` → violet wash ground, violet text.
- Toggles are grouped under a 9px uppercase label naming **what they act on**
  (`scan` / `text`), not what kind of widget they are.

### The Attention Counter

The system's signature control: a book-level work counter that is also a jump
target. Deliberately **not** styled as a toggle, because it is a status readout
and a navigation control, not a view setting — so it carries the amber problem
hue rather than the toolbar's neutral grey.

- **Problem state:** `#fffbf2` ground, `#f5d9a8` border, `#8a4b09` text, with a
  triangle-alert icon and a tabular count.
- **Zero state:** flips to green (`#f3fdf6` / `#bbf7d0` / `#166534`) and swaps
  the icon to a check. Zero is the goal, so it stops shouting.
- It **remains present and clickable at zero** (it toasts "nothing needs
  attention"). A control that vanishes at zero makes the toolbar reflow while
  you work.

### The Page Rail

A worklist, not a thumbnail strip. **No page images by design** — at 164px every
Devanagari page is the same grey rectangle, while the counters are what actually
say where the work is.

- **Row:** a two-column grid — the large tile numeral, then two stacked counter
  lines (progress above, problems below).
- **Numeral colour is the row's state:** `#c9c6c0` idle · `#18181b` needs
  attention · `#52525b` in progress · `#16a34a` reviewed · violet when current.
- **Left edge** carries the problem kind as a 3px inset (red / amber / split),
  declared *before* the current-row rule so navigation state wins the edge while
  you stand on it.
- **Counters are buttons** that jump to the first block of their kind; they gain
  a white ground and hairline border on hover.
- **Filter chips** stick to the rail's top with a blurred translucent ground.

### The Verify Stamp

A state toggle that must not read as a checkbox. A column of grey ticks is the
grammar of a checklist awaiting bulk selection — which does not exist here. So
the resting state shows **nothing**; the affordance appears at 0→1 opacity on
row hover, and only a stamped page carries a persistent green mark. It is
absolutely positioned out of the grid flow onto the tile's corner, so it can
never push the counters to a second line, and carries a double white
`drop-shadow` halo so the numeral's strokes don't read through it.

### The Provenance Button

A per-field marker inside the editor, `.infb`. Sparkles in Inferred Teal = the
machine guessed this field and no one has vetted it; a plain diamond in the soft
teal = vetted. Shape carries the state alongside colour, and the `aria-label`
states it in words either way. Borderless and background-free — it lives inside
a field label and must not compete with the field.

### Inputs / Fields

- **Style:** white ground, `1px solid #bbb`, 4px radius, `5px 6px` padding.
- **Text areas use the serif reading face** (13px/1.5) — you are editing the
  text itself. Selects use 12px system-ui.
- **Numeric inputs** are fixed-width (52–56px), centred, 600 weight.
- **Focus:** `outline: 2px solid #111` with 1px offset on the provenance button;
  fields otherwise rely on the native ring.

### Blocks (the text pane's primary unit)

- **Shape:** 4px left bar in the type colour, `0 4px 4px 0` radius, `3px 0 3px
  12px` padding, 9px vertical margin, `scroll-margin-top: 60px` so a jumped-to
  block clears the sticky bar.
- **Hover:** `color-mix(in srgb, var(--c) 22%, transparent)` fill plus a 2px
  outline in its own type colour.
- **Selected:** black 2px outline with a `#11111108` wash — deliberately
  distinct from the type-coloured hover.
- **Annotated:** a green pencil at the top-right corner. **Inferred:** a teal
  diamond or sparkle offset left of the pencil slot, so a block that is both
  never collides.
- **Skipped:** 45% opacity with the body text struck through.
- **Dimmed** (filtered out): 28% opacity.

### Icons

Lucide glyphs (ISC), inlined as URL-encoded data-URI **masks** on CSS custom
properties. A mask rather than a background-image means every icon inherits
`color`, so one glyph serves the teal, green, and amber states alike — and the
no-build vanilla-JS setup stays intact with no extra request and no loading
flash. Token names match the Lucide source name (`--icon-triangle-alert`,
`--icon-arrow-down`) so any glyph is traceable back upstream.

### Toast

Near-black `#111` ground, white 12px/600 text, 6px radius, fixed bottom-centre,
fading on opacity over 150ms. The only feedback surface in the app, and
deliberately minimal.

### Reading Page (site)

- **Header:** title at 1.9rem/600, an uppercase letterspaced "all texts" home
  link in Faded Marginalia, and the source attribution beneath — separated from
  the text by a single Fibre Line rule.
- **Units:** `.t-mula` keeps printed line breaks behind a 2px left rule;
  `.t-commentary` steps down to .97rem; `.t-reference` sets at .82rem with a
  hanging indent (`margin-left: 1.5rem; text-indent: -1.5rem`).
- **Footnote markers** are superscripts; an unlinked one (OCR dropped the note)
  keeps the superscript but gets **no anchor** — it reads as printed without
  offering a dead link. A targeted note flashes `#fdf3d7`.
- **Dark mode** is a full token swap under `prefers-color-scheme`, not an
  inversion.

## Do's and Don'ts

### Do:

- **Do** keep the top bar on one line at every width. `.scan` (`top: 56px`) and
  `.ed`/`.rail` (`top: 46px`) are pinned to its 46px height; a wrap overlaps them.
- **Do** give every new state a non-colour carrier as well — a shape, a border
  style, or a word. The provenance sparkle/diamond pair is the model.
- **Do** name control groups by what they act on (`scan`, `text`, `book`) rather
  than by widget type.
- **Do** put the reasoning in a CSS comment beside any rule whose *order* or
  *choice of mechanism* matters. This codebase's comments explain why a
  `box-shadow` is declared before another, why a span exists instead of a
  pseudo-element, why teal-700 and not teal-600 — that practice is part of the
  system.
- **Do** use tabular figures for any number in a scrolling column.
- **Do** check contrast against WCAG AA before adding a signal hue, and record
  the measured ratio the way `#0f766e` (5.47:1 on white) is recorded.
- **Do** self-host any font. No CDN, ever — it would leak every reader's IP.

### Don't:

- **Don't** render one element per page anywhere in the editor. A real volume is
  868+ pages.
- **Don't** let a machine guess and a human edit share a visual treatment. Teal
  and green exist precisely to keep them apart, and a guess must never look
  settled.
- **Don't** add a shadow for rest-state hierarchy. Fixed-in-space or transient
  overlay only.
- **Don't** use `background-image` on a block to carry a state — `.blk.hl` sets
  the `background` shorthand and will silently erase it. Use a child element.
- **Don't** put a radius above 6px on any control, or make anything pill-shaped.
- **Don't** let an editor signal — confidence, type colour, block id, bounding
  box, private notes — reach the public site. The build's field allowlist is the
  enforcement; the visual rule is that the wall shows text, structure, and
  attribution only.
- **Don't** hard-code an icon glyph inline. Add a `--icon-*` token named after
  its Lucide source.
- **Don't** introduce a second reading face. One family covers Devanagari and
  IAST, and that verification is expensive to redo.
