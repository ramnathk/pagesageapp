# Page rail: drag-to-resize and collapse

**Date:** 2026-09-02
**Status:** approved, implementing
**Scope:** `ocrapp/static/` only — no backend, no new dependencies, no build step.

The page rail (`nav#rail`, the per-page worklist on the left) is the only
fixed-width pane left in the editor. The scan/text split and the editor rail
both resize by drag and remember their widths; the rail is stuck at
`--railw: 164px`. This gives it the same two affordances, reusing the machinery
that already exists rather than inventing a third pattern.

## 1. What already exists (and is therefore not being designed)

Three pieces carry over unchanged, which is most of why this is a small change:

| Piece | Where | Reused for |
|---|---|---|
| `drag(el, onMove)` | `app.js` | Pointer-event drag, `setPointerCapture`, `.on` class while dragging |
| `.grip` | `app.css` | 8px transparent hit area, purple rule on hover/drag |
| `--railw` | `app.css:141` | Already drives *both* `.rail` width and `#app` padding-left |

`--railw` existing already is the load-bearing detail: the rail and the content
offset are **already** expressed as one variable, so a drag that sets it moves
both in one step. No layout restructuring is needed.

## 2. Drag to resize

A grip on the rail's **right** edge — the rail/content boundary.

- Position `fixed`, mirroring `.edgrip` rather than the in-grid `.cols .grip`,
  since the rail is itself `position: fixed`. Its `left` tracks `--railw`.
- `setRail(px)` clamps and writes, mirroring `setScan()` / `setEd()`:

  ```js
  function setRail(px) {
    px = Math.min(innerWidth * 0.4, Math.max(120, Math.round(px)));
    R.setProperty("--railw", px + "px");
    localStorage.railw = px;
  }
  ```

- **Min 120px, not 0.** Below ~120px the page-number tiles and the five filter
  buttons stop being legible, and unlike the editor there is nothing to gain
  from a hair-width rail — collapsing is what the toggle is for. Keeping a hard
  floor here means the grip can never be dragged to somewhere it cannot be
  grabbed back from, which is the failure mode `--edw`'s 8px floor exists to
  avoid. **Drag and collapse stay separate mechanisms**; a drag never hides.
- **Max 40% of viewport**, so the rail cannot swallow the page.

## 3. Collapse and restore

A real `<button>` mounted on the rail, not a styled div — keyboard-focusable,
carrying `aria-expanded` and a title.

**Collapsed state is a true 0px**, not a sliver. `--railw: 0` zeroes the rail
width and the content padding together.

The button therefore **cannot live inside the collapsed rail** — it would
collapse with it and strand the user. When hidden it detaches to a small
floating `»` chevron pinned to the left screen edge; when shown it sits at the
rail's top-right as `«`. One element, two positions, driven by a `body` class:

```
shown:              hidden:
┌───────┐«          ┏┓
│ p1    │           ┃»┃  page content …
│ p2    │           ┗┛
└───────┘           floating button, always reachable
```

**Restore returns the previously dragged width, not the 164px default.**
Collapsing writes `railhid = 1` but leaves `localStorage.railw` alone, so the
custom width survives a hide/show cycle. Without this, hiding silently discards
a drag — a small thing that is annoying exactly once per session.

## 4. Persistence

`localStorage.railw` (number) and `localStorage.railhid` (`"1"` / absent), read
in `wirePanes()` beside the existing `scanw` / `edw` restore.

Order matters on load: apply the remembered **width first**, then the hidden
flag. Restoring hidden-without-width would leave nothing to un-hide *to*, and
the rail would reopen at the default having lost the drag.

## 5. The failure mode to avoid

`--railw` has **two consumers** — `.rail`'s `width` and `#app`'s `padding-left`.
Both must move together.

This is not hypothetical. The B7 roadmap entry documents the identical bug with
`--edw`: hiding the editor panel without zeroing the variable left the column
reserved and produced a dead strip the text ran underneath. Because `--railw` is
already shared by both consumers, setting the one variable is sufficient — the
requirement here is to **not** introduce a second, separate way of hiding the
rail (e.g. a `hidden` attribute or `display: none` on `.rail` alone) that would
zero one consumer and not the other.

## 6. Responsive

At ≤900px the existing rule already does the right thing:

```css
@media (max-width: 900px) { .rail { display: none; } #app { padding-left: 0; } }
```

Two additions: the rail grip must hide there (the existing `.grip { display:
none }` in that block covers it if the grip carries the `.grip` class, which it
does), and **the floating toggle must be suppressed too** — otherwise a button
that reopens an unreachable rail floats over the content on a narrow screen.

## 7. Testing

Extend `ocrapp/tests/test_editor_static.py`, which already asserts against the
static markup and stylesheet. Assertions:

- the toggle button exists, is a `<button>`, and carries `aria-expanded`
- a rail grip element exists and carries the `.grip` class
- `--railw` is declared on `:root`
- both consumers (`.rail` width, `#app` padding-left) reference `var(--railw)`
- the ≤900px block suppresses the floating toggle

Drag arithmetic and `localStorage` round-tripping are **not** unit-tested — they
need a live browser, which is the same coverage boundary the existing scan and
editor grips sit behind. Manual check: drag, reload, confirm width persists;
collapse, reload, confirm it reopens to the dragged width.

## 8. Out of scope

- Keyboard resize (arrow-key nudge) — YAGNI until asked.
- Per-book rail state.
- Any change to the rail's filter buttons or row rendering.
