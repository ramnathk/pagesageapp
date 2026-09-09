# Read-first editing: explicit edit entry, in-column editor, selection survives close

**Date:** 2026-09-08
**Status:** §1, §2, §3 shipped and verified. **§2c (scroll containment) not yet
implemented.**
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

## 2c. While editing, only the PDF pane scrolls — NOT YET IMPLEMENTED

**Requirement.** With the editor open, the page scroll must not carry you away
from it. The scan pane remains scrollable — reading the original while
annotating is the whole point of keeping it on screen — but the OCR pane
must not scroll underneath the editor, and the editor must stay put.

This is a consequence of §2a. Reserving the OCR pane's height is what stopped
the book from collapsing, but that height is still *there*: 2200–3500px of
invisible pane sitting under the editor, fully scrollable. So editing a block
near the top of a long page lets you scroll down through thousands of pixels of
nothing and lose the editor off the top of the viewport. The editor's own
`position: sticky` holds it only within its containing block; once the scroll
passes that, it goes.

Not fixed by the §3 scroll-back, which only acts on *close*. This is about
staying oriented *during* editing.

Open question for implementation: scroll containment can come from the editor's
container (`overscroll-behavior`, a fixed-height scroll region) or from locking
the document while `body.editing` is set. The second is simpler but has to not
fight the scan pane's own scrolling, which must keep working. Decide against
measurements, not from the two options as stated here.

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
