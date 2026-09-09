# Read-first editing: explicit edit entry, in-column editor, selection survives close

**Date:** 2026-09-08
**Status:** shipped and verified in Chromium and WebKit.
**Scope:** `ocrapp/static/` only — no backend, no new dependencies, no build step.

The editor was reachable only by accident: clicking any block, in either pane,
opened it. That made the app unusable for its other job — *reading* the book to
find what needs fixing. This turns editing into something you ask for, moves the
editor into the pane it replaces, and makes leaving it return you to your place.

Three changes, shipped in that order. Each is independently revertable.

## 1. Selection and editing are different things

`select(id)` did two jobs: highlight a block (plus its footnote links), and open
the editor (`body.editing` + fill the form). All five callers got both — text-pane
click, scan-pane click, `j`/`k`, `n`/`N`, rail jumps.

Split into `select(id)` (highlight only) and `openEditor(id)` (which calls
`select`, then opens). Fixing the shared function rather than the two click
handlers is what stops the other three paths from staying broken.

**Entry into the editor is now exclusively:**

| Path | Behaviour |
|---|---|
| Hover **Edit** button on a block | Opens the editor on that block |
| `Enter` with a block selected | Opens on `SEL`; once open, focuses the text area |
| Everything else (click, `j`/`k`, `n`/`N`, rail jump) | Selects only |

`n`/`N` and the rail jumps deliberately do **not** auto-open. One rule — the
editor opens only when asked — beats a per-path judgement about intent.

**Consequences that needed handling.** A block can now be selected with the
editor closed, which was previously impossible — and three shortcuts assumed
otherwise:

- `s` (skip) and `1`–`5` (unit_type) write *through* the form fields, so ungated
  they would save whatever the form last held onto the newly selected block.
  Both are gated on `editing()`.
- `Enter` used to focus the text area directly, which only made sense when a
  selection implied an open editor. It now opens the editor when closed and
  focuses the text area when already open, so the keystroke keeps working from
  either state.

`editing()` reads the `body.editing` class rather than tracking a second flag.

The Edit button sits inline in the block header beside the id and confidence
chips — not absolutely positioned in a corner, because `.blk` has 3px of bottom
padding and a corner button would cover the last line of the text being read. It
uses `visibility: hidden` rather than `display: none` so the header does not
reflow when it appears, and `:focus-visible` reveals it for keyboard users. The
icon is the existing `i-pencil` from the Lucide mask set — no new asset.

## 2. The editor replaces the OCR pane, not the screen

`body.editing .pg { display: none }` hid **every** page section, so opening the
editor blanked both panes — including the scan you are annotating against.

`openEditor()` now calls `mountEditor(id)`, which moves the single `#editor` node
into the selected block's `.cols` grid, where `.cols.editing` swaps `.ocr` out
for it. One node moved, not one editor per page: every reference to the form is
by element id, so its DOM position is free to change.

- The **PDF pane keeps its column**, its `--scanw` width and its sticky offset.
- Other pages stay rendered and scrollable.
- The editor is `position: sticky` on `.scan`'s offset with `align-self: start`
  and a `max-height`/`overflow-y`, or a long form stretches to the page height
  and defeats the stickiness.

`#app.innerHTML` is written exactly once per load (book switching is a full
navigation), so a mounted editor can never be destroyed out from under `F.*`.
This was checked rather than assumed: that call replaces `#app`'s entire
subtree, and a mounted editor inside it would be destroyed, leaving every `F.*`
reference pointing at a detached node.

Two stale comments were corrected as part of this: `.ed`'s own header ("not a
fourth column ... the page list hidden") and `.rail`'s ("Fixed like `.ed`"),
both of which described the pre-move `position: fixed` arrangement.

### 2a. The OCR pane keeps its height

`.cols.editing > .ocr` is `visibility: hidden`, **not** `display: none`, with
the editor stacked in the same cell (`grid-column: 3; grid-row: 1` on both).

The OCR column runs **2200–3500px taller than the scan on every page**. Taking
it out of layout collapsed the `.pg` by that difference — the document lost
1506px on one measured open — and since the scroll offset does not move, the
entire book below slid up underneath it. The result: clicking Edit appeared to
"jump to the next page and show the PDF pane", with the editor above the
viewport and reachable only by scrolling back up.

**`scrollY` is the wrong instrument here.** It stayed constant across the bug,
which is exactly why three rounds of checks called this fixed. The right
measurements are `document.scrollHeight` and `elementFromPoint()` — what is
actually under the viewport, not where the viewport claims to be.

### 2b. Two width regressions this exposed

Both were invisible on a clean browser profile and are the reason the fix needed
a second pass. **A test asserting `is_visible()` cannot catch either** — the
element was visible, just unusably narrow.

- **`--scanw` starvation.** Outside the grid the editor was `position: fixed`, so
  the scan/OCR split never applied to it. Inside the grid it inherits `--scanw`,
  a *remembered drag* that clamps at 85% — leaving the editor **143px**. Text
  reflows into a narrow column; a form of fixed-width controls does not.
  `.cols.editing` overrides the split with
  `minmax(0, var(--scanw)) 8px minmax(var(--edminw), 1fr)` so the **scan yields
  instead**. `--edminw: 420px`, dropped to `0px` inside the `max-width: 900px`
  query where `.cols` is a single column and a floor would only force a
  sideways scroll.
- **Breakpoint leak.** `.cols.editing` is declared *after* the `max-width: 900px`
  query that collapses `.cols` to one column, so unscoped it re-imposed three
  columns on narrow screens — a **28px** editor. It is wrapped in
  `@media (min-width: 901px)`.

## 2c-REVISED. The PDF column is a continuous reader; the editor is pinned

**This supersedes §2c and §2d below, which are kept for the reasoning.**

**Requirement.** With the editor open, the left column scrolls through the
*whole book's* scans — page 1 into page 2 into page 3 — so you can read ahead or
check a following page without closing the editor. The editor stays on the block
being edited no matter where you scroll; scrolling never silently changes what
you are annotating.

- `body.editing .ocr, body.editing .grip { display: none }` — the OCR columns
  and their drag grips leave the whole book, the scans all stay.
- `body.editing .cols { grid-template-columns: 1fr }` — one column left.
- The editor is **`position: fixed`**, not sticky. Sticky holds only within its
  containing block, so the editor left with its own `.pg` the moment the scans
  scrolled past. Fixed detaches it from page flow entirely.
- `body.editing #app { padding-right: calc(var(--edminw) + 32px) }` — a fixed
  editor is out of flow, so the padding is what keeps the scans clear of it.
- `--edminw` now sets the editor's width outright rather than a grid track's
  floor.

**Dropped with it:** the `.scan` private scroller from §2c-i (a scroller inside
one page stops the wheel ever reaching the next), and all three navigation
guards from §2d — every page is rendered, so nothing strands, and closing on
navigation would throw away the form you are working in. `closeEditor`'s
`keepScroll` parameter went too, having no callers left.

**Opening has to re-anchor the scroll.** Hiding the OCR columns collapses the
document (34521px → 11175px) and the scroll offset survives that, so the content
under the viewport changes completely: opening `p1-013` from `scrollY` 1815 —
deep in page 1's *text* column — landed on **page 4's scan**, since that is what
1815px into a scans-only document is. It drifts further the lower the block.
`mountEditor()` scrolls the edited page's scan into view, **inside a
`requestAnimationFrame`**: the `.editing` class has only been set at that point,
and scrolling in the same turn measures the pre-collapse layout and lands in the
same wrong place. Verified across 16 blocks spanning all 13 pages in both
engines. Closing needs no equivalent — `closeEditor()`'s scroll-back already
runs after the class comes off, so it measures the restored layout.

The rail and nav box follow the **scan** you are reading, not the block being
edited. Scrolling to page 4's scan shows "4 / 13" while the editor still holds
`p1-003` — that is the honest answer to "where am I reading".

---

## 2c. While editing, the scroll is confined to the page being edited — SUPERSEDED

**Requirement.** With the editor open, the page scroll must not carry you away
from it. The scan pane remains scrollable — reading the original while
annotating is the whole point of keeping it on screen.

This is a consequence of §2a. Reserving the OCR pane's height is what stopped
the book collapsing, but that height is still *there*: 2200–3500px of invisible
pane under the editor. Both `.scan` and `#editor` are `position: sticky`, which
holds them only while their own `.pg` is on screen — measured, past `scrollY`
~7287 of a 33454px document **both** scroll away together and the editor is
gone. So this is not "the OCR pane scrolls under the editor"; the whole section
leaves.

**There is only one scroller: the document.** Neither pane is independently
scrollable (`overflow-y: visible`, `scrollHeight == clientHeight` on both), so
"only the PDF pane scrolls" cannot mean routing wheel events to a second
scroller — there isn't one. What it means is that the document must not extend
past the page being edited.

`body.editing .pg:not(.editing) { display: none }` — every page *except* the
edited one leaves the document, which shrinks to that page (33454px → 2387px).
There is nowhere else to scroll, so the editor cannot be left behind, and the
scan still scrolls within the page.

**This is not the rule that caused the full-screen takeover.** That one was
`body.editing .pg`, hiding every page including the one being edited. The
`:not(.editing)` is the whole difference; `mountEditor()` marks the page and
`closeEditor()` unmarks it.

### 2c-i. Why the scroll is not split between panes — SUPERSEDED

The follow-up ask was to route scrolling to the PDF pane while editing, rather
than freezing the document. Measurement says there is nothing for it to do:

- The scan is **732–746px** and the editor **~604px**, both under a 900px
  viewport. Nothing overflows, so neither pane has anything to scroll *to*.
- Both are `position: sticky` and pin at `y=86`. Scrolling 0 → 1600 while
  editing moves the editor, the scan and the scan image by **zero pixels** —
  the travel is entirely through the reserved OCR height, showing blank space.

A per-pane scroller would be machinery for a scroll with no destination. If a
future book has scans taller than the viewport, revisit: the scan pane becomes
its own scroller (`overflow-y: auto` + a height cap), which is a change to
`.scan` alone and does not disturb this design.

### 2c-ii. Hidden pages broke the current-page tracker

`current()` picks the last page whose top has passed under the toolbar. A
hidden page is a **zero-height box at the origin**, so `top <= 47` holds for all
twelve of them and the last match wins: editing page 1 and scrolling 400px
reported **page 13** in both the nav box and the rail. `current()` now skips
`r.height === 0`. Found by screenshot while investigating the scroll split —
not by any assertion, which is its own lesson about what these checks cover.

### 2d. Navigation has to leave the editor — SUPERSEDED (see 2c-REVISED)

Hiding the other pages means a jump to one scrolls to an element with **no
box** — silently stranding you on the edited page with `scrollY: 0`. Found by
probing the rail while the editor was open; `j`/`n` had the same fault, leaving
`SEL` on a zero-size block.

The guard goes in `select()`, which every block-level path routes through
(`j`/`k`, `n`/`N`, footnote chips, rail jumps), plus `go()` and `jumpToBlock()`
for page-level navigation that does not select first. Crossing onto another
page calls `closeEditor(true)`; staying on the edited page keeps the editor
open.

`keepScroll` exists because `closeEditor()`'s §3 scroll-back and the caller's
own scroll are two competing smooth scrolls in one frame. The caller's target
is the one the user asked for. **`#edBack`/`#edClose` must wrap the call** —
assigned by reference the click event arrives as `keepScroll`, truthy, killing
the scroll-back on the two buttons whose entire job is returning you to your
block.

## 3. Leaving the editor returns you to your block

`closeEditor()` set `SEL = null` and stripped every `.sel`, so Back landed you in
an unmarked pane with no indication of where you had been. `Enter`-to-reopen
(§1) also silently could not work, since it reads `SEL`.

**Requirement:** Back (`#edBack`) and close (`#edClose`) both

1. keep `SEL` and the block's `.sel` highlight, and
2. scroll that block back into view if it is not already visible.

Both buttons behave identically. They sit inches apart doing near-identical
things; a subtle difference between them reads as a bug, not a feature.

The scroll is **not** cosmetic — measured, not assumed. The editor is sticky and
the document keeps its full height while the OCR pane is hidden, so the page
still scrolls during editing (verified: `scrollY` 6009 → 7209 on a wheel). On
Back the browser restores the offset, but the block lands wherever that leaves
it (measured: y=292 before opening, y=779 after Back). Only scroll when the
block is off-screen, matching the existing counterpart-scroll rule in `wire()`
— moving something already in view is its own annoyance.

`SEL` surviving is what makes `Enter` reopen on the same block, closing the loop
between §1 and §3.

### 3a. `onScreen()`, because `inView()` asks the wrong question

`inView()` (used by `wire()` for the counterpart scroll) tests *containment* —
the whole element inside the viewport. The tallest blocks in the fixture are
**~912px against a 900px window**, so it is false for them however well placed
they are, and reusing it would have scrolled on every single close.

`onScreen(el)` tests *overlap* (`r.bottom > 0 && r.top < innerHeight`) — "can I
see any of it". `inView()` is left alone: containment is the right test for its
own caller, which is deciding whether to bring a counterpart fully into view.

## Testing

Eight static tests in `ocrapp/tests/test_editor_static.py` (no browser in CI),
one per claim above:

| Test | Guards |
|---|---|
| `selecting_a_block_does_not_open_the_editor` | `select()` free of `editing` / `F.text` |
| `edit_button_is_the_click_path_into_the_editor` | `data-edit`, `openEditor`, `stopPropagation` |
| `form_writing_shortcuts_require_an_open_editor` | `s` and `1`–`5` gated on `editing()` |
| `editor_replaces_the_ocr_pane_not_the_whole_page` | `body.editing .pg` gone; `mountEditor` uses `closest(".cols")` + one `appendChild` |
| `editor_track_cannot_be_starved_by_the_scan_split` | `minmax(` present **and** scoped to `min-width: 901px` |
| `closing_the_editor_unmounts_it` | no stale `.cols.editing` |
| `leaving_the_editor_keeps_the_block_selected` | no `SEL = null`, no `.sel` strip, scroll-back present |
| `returning_uses_overlap_not_containment` | `onScreen` tests overlap |
| `editing_confines_the_scroll_to_the_page_being_edited` | `:not(.editing)` rule; page marked and unmarked |
| `navigating_off_the_edited_page_leaves_the_editor` | `closeEditor(true)` in `select`, `jumpToBlock`, `go` |
| `close_buttons_do_not_pass_the_click_event_as_keepscroll` | `#edBack`/`#edClose` wrap the call |

One existing test moved rather than being duplicated:
`annotation_text_uses_value_not_innerhtml` now inspects `openEditor` instead of
`select`, since the form fill moved there. The XSS guarantee it protects is
unchanged.

Browser verification via Playwright against a local uvicorn, since the layout
regressions above prove the static tests cannot see layout. The matrix that
matters: viewports 1500/1280/1100/860px, rail shown and hidden, and a
**pre-seeded `localStorage.scanw`** — a clean profile lands at a comfortable
50/50 and hides exactly the bug the user hit.

**In both engines.** The daily driver here is Orion, which is WebKit; every
check until the page-collapse bug ran Chromium only. `playwright install webkit`
makes this one command.

Three assertions that each failed to catch a real bug, and what replaced them:

| Too weak | Missed | Use instead |
|---|---|---|
| `is_visible()` | a 143px and a 28px editor | `bounding_box()["width"]` against a floor |
| `scrollY` unchanged | the whole book sliding up under a fixed offset | `document.scrollHeight` + `elementFromPoint()` |
| clicking a block already scrolled into view | the natural reading path | open from where the block naturally sits |

## Deliberately not done

- **Pane rename.** `.scan` and `.ocr` keep their names; `scan`/`ocr` read fine
  and the rename would have swept app.js, app.css, `--railw`, `railJump`,
  `RAIL_GO` and several test files for no user-visible gain.
- **Collapsing `body.editing` into the per-`.cols` flag.** Two flags is mildly
  redundant, but `#app` padding and the `editing()` keyboard guard both read the
  body class.
- **The pre-existing horizontal scroll**, present before the editor opens at
  every width tested. Unrelated to this work.
