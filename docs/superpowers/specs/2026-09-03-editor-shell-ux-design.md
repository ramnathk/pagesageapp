# Editor shell: two panes, a scoreboard, and an issue worklist

**Date:** 2026-09-03
**Status:** approved, not yet planned
**Scope:** `ocrapp/static/` plus one read-only server route for book-wide
counts. No new dependencies, no build step, no change to `annotations.json`'s
schema.

The editor's shell has accreted rather than been designed. Three permanent
panes and a seven-group header were each locally reasonable and are
collectively cramped: the header wraps, the rail is too narrow to say anything
useful, and the editor occupies 320px whether or not a block is selected.

This reshapes the shell around what the tool is actually for — **find work,
fix it, see that it landed** — without changing what any of it does.

## 1. The goals this serves

Stated by the user, plus two found while brainstorming:

1. **Find** issues across a book of hundreds of pages — orphaned references,
   low-confidence OCR, unreviewed pages.
2. **Fix** them in the right pane while reading the scan on the left.
3. **Track** them: a visible worklist and a legible sense of what is left.
4. **Verify** a fix landed (the user's "push to the book version", resolved in
   §6 to mean seeing the corrected text, not a deploy).
5. *(added)* **Resume** — 800-page books mean sessions end mid-book.
6. *(added)* **Repetition** — most fixes are the same fix applied N times.

Goals 5 and 6 are acknowledged but **not built here**; see §8.

## 2. Diagnosis: the panes are permanent, and each is single-purpose

The three-pane layout is not wrong in itself. The problem is that every pane is
always present while each is needed in only one phase of the work:

| Pane | Actually needed when |
|---|---|
| Rail | Choosing what to work on — *before* fixing anything |
| Scan | Fixing text, when you must read the original |
| Blocks | Always |
| Editor | Only when a block is selected |

Paying for all four permanently is why nothing has room, and why the header
absorbed the overflow. **The header is the symptom, not the disease** — it
holds seven control groups (book picker, two scan toggles, one text toggle, a
settings popover, an attention counter, the book link, page nav) because there
was nowhere else to put them.

## 3. The shape

```
┌─────────────────────────────────────────────────────────────┐
│ Kālikāpurāṇa ▾                        ◀ 7 / 868 ▶      ⋯    │  row 1: where
├─────────────────────────────────────────────────────────────┤
│ ⚯ 11 refs   ◉ 112 low conf   ✎ 89 edited   640 unreviewed   │  row 2: what's left
├──────────────┬────────────────────────┬─────────────────────┤
│ p7  ⚯ marker │                        │  … block …          │
│     3 has no │                        │  … block …      ✎   │
│     note     │        scan            │  … block …          │
│ p7  ⚯ note 5 │                        │                     │
│     uncited  │                        │                     │
│ p12 ⚯ marker │                        │                     │
└──────────────┴────────────────────────┴─────────────────────┘
     rail                                     right pane
```

Four changes, each independently shippable:

1. The **editor stops being a pane** and becomes a state of the right pane.
2. The **header splits into two rows**, the second a clickable scoreboard.
3. The **rail lists issues**, not pages, and absorbs the filter chips' job.
4. **Blocks show their correction inline**, which is what makes goal 4 free.

## 4. The editor becomes a state, not a pane

Clicking a block's ✎ replaces the right pane's contents with the editor for
that block, headed by a back control. `←` or `Esc` returns to the block list.

**Why a pane state and not inline expansion.** Inline expansion (the editor
opening beneath the selected block) was proposed first and rejected by the
user: it reflows the list on every selection and the form drifts as you scroll.
A pane state keeps the form at a fixed position and the list undisturbed.

**Why not a tab strip.** An earlier draft had three tabs — blocks, reading,
editing. §6 removes the reading tab, and with two states left, one of which is
always entered *from* a specific block, tabs are the wrong control: you cannot
meaningfully click "editing" without first choosing what to edit. A back
control expresses the actual relationship.

What this buys:

- **320px reclaimed permanently.** `--edw` and `#app`'s `padding-right`
  compensation both disappear.
- **A class of layout bugs disappears with them** — `--edw`'s 8px floor, the
  reopen-a-collapsed-rail-at-320px special case in `select()`, and the
  fixed-position `.ed` overlay are all consequences of the editor being a
  fourth thing competing for width.
- **`j`/`k` while editing** moves to the next block *without leaving the
  editor*, which makes a repetitive sweep one keystroke per block. This is the
  cheapest partial answer to goal 6.

## 5. The header: two rows, seven groups to three

**Row 1 — where you are.** Book name (click for the picker), page nav, `⋯`.

**Row 2 — what is left.** One count per issue type, book-wide, each clickable
to filter the rail to that set.

| Today | Proposed |
|---|---|
| book picker + spelled-out title | book name, click to switch |
| scan toggles (boxes, labels) | `⋯` menu |
| text toggle (dim clean) | `⋯` menu |
| ⚙ popover (cutoffs, legend) | `⋯` menu |
| attention counter | row 2, split by type |
| `book ↗` | `⋯` menu (see §6) |
| page nav | unchanged — already constant-width at any book length |

The three view toggles are **set-once-per-session preferences**, not per-page
controls, so they earn a menu rather than permanent pixels.

### 5a. The scoreboard replaces the rail's filter chips

Today the rail has five chips (`all attn conf refs unrev`) that filter without
counting, and the header has a counter that counts without filtering. These are
the same control, split in half. Merging them:

- Each header count filters the rail to exactly its set.
- The rail loses five buttons, freeing width for issue rows (§7).
- Every count becomes **a target you drive to zero**, which is the "am I done?"
  signal the app has never had. Today's single `⚠ 47 need attention` cannot say
  which kind of work is left, nor that a category is cleared.

**Counts are book-wide, not page-scoped** — driving to zero is a book-level
ambition, and a page-scoped count says nothing about progress. *(Decided
without the user; the alternative is a page-scoped or dual count.)*

**A cleared category stays visible at zero**, rendered in a "done" treatment
rather than hidden. A category that vanishes when cleared destroys the evidence
of progress, and reappears confusingly when a later edit reintroduces an issue.

### 5b. The header height must stop being a magic number

`.edgrip`, `.railgrip`, `.ed`, and `.rail` each hardcode `top: 46px`. Two rows makes
that ~76px, but hardcoding the new number repeats the mistake: **this exact
coupling is bug B10**, where the header wrapped to 71px and overlapped an
editor rail pinned at 44px.

The height becomes a custom property (`--barh`) set on `:root`, with every
consumer reading it. This is a prerequisite for the two-row header, not a
nice-to-have.

## 6. Verification without a reading view

A block that has been edited renders **both** its OCR content and its
correction:

```
┌───────────────────────────────────────┐
│  vedodharma-nūlam tadvidēm smṛtiśile  │  ← OCR, muted grey
│  vedoddhāra-mūlaṃ tadvidāṃ smṛtiśīle  │  ← correction, normal weight
└───────────────────────────────────────┘
```

This makes the block list itself the verification surface: the correction is
visible in place, against the scan, without changing views. Goal 4 costs one
conditional in `pageSection()` — both values are already in hand, since the
field rename on `feat/manual-footnote-linking` gives the renderer `ocr_content`
and `human_edited_content` separately.

**Presentation: muted grey above, normal below.** *(Decided without the user.)*
Not strikethrough — Devanagari carries mātrās above and below the baseline and
a line through the middle is genuinely hard to read. Not a character diff — it
is noise in a script where a one-codepoint change redraws a conjunct.

**Consequence: `book ↗` leaves the fix→verify loop.** The reflowed reading view
is now only needed to check *reflow* — how blocks join into running text — not
whether an edit landed. That is a rarer question, so it becomes a `⋯` menu
item, still opening in a new tab, unchanged in behaviour.

This is why the design has no reading tab: the cheaper answer to the same goal
removed the need for it.

## 7. The rail lists issues

Rows become issues rather than pages, each carrying its page number:

```
p7   ⚯ marker 3 has no note      “…tathā ca ॥४८॥”
p7   ⚯ note 5 uncited            “5. Kṛtya-kalpataru”
p12  ⚯ marker 1 has no note      “…devyāḥ”
```

A page with four orphans is four rows. Clicking a row goes **straight to that
block** — today's rail can only jump to the *first* matching block on a page
(`railJump()`), which is why a page with several issues needs several visits.

- **The page number stays on every row.** An earlier draft claimed issue rows
  would lose page identity and used that to argue for a separate full-width
  triage mode; the user corrected this, and the correction removed the need for
  the mode. There is one frame, not two.
- **A text preview per row**, so most rows can be judged without navigating.
- **"my edits" joins the filters**, which is roadmap item **B8** for free — same
  row machinery, different predicate, and `annotated()` already defines it.
- **The page-by-page sweep survives** as the "all pages" filter, rendering
  today's page rows. Both working modes the user described — issue sweep and
  page sweep — live in one surface without a mode switch.

**Default width 280px, up from 164px.** *(Decided without the user.)* A preview
at 164px is roughly fifteen characters. The rail is now the primary find
surface and should be legible by default; it remains drag-resizable and
collapsible exactly as B22 built it, so the default is only a default.

## 8. Deliberately not in scope

- **Batch edit** (goal 6) — real, but a distinct feature. The scoreboard and
  the issue rail make the repetition *visible* first; `j`/`k`-while-editing
  (§4) takes the cheap half. Build the rest when the friction is felt.
- **Resume position** (goal 5) — one line of `localStorage` recording the last
  block. Fold it into the rail work rather than designing it.
- **A separate triage mode** — removed during brainstorming once issue rows
  kept their page numbers. Recorded here because the reasoning is easy to
  rediscover.
- **Any framework.** Vanilla JS, CSS grid, no build step, as now.

## 9. Data and testing

**No schema change.** Every count and every rail row derives from data the
frontend already loads: `SCORES` (all blocks), `ANN` (stored annotations), and
the existing `isLow()`, `fnCounts()`, `annotated()`, and `needsWork()`
predicates. `pageStats()` already aggregates per page; book-wide totals are one
reduce over the same map.

**One server-side question is open.** Book-wide counts need every page's
blocks, and the editor currently loads one page at a time. Either the frontend
fetches all pages up front (fine at 13 pages, questionable at 868) or the
server exposes a summary route. **Resolve this during planning by measuring**
the fixture and estimating at 868 pages; do not guess. A read-only
`GET /api/books/{slug}/summary` returning per-page counts is the likely answer,
and is additive.

**Testing follows the existing pattern**: static assertions over the served
HTML/CSS/JS in `ocrapp/tests/test_editor_static.py`, plus headless-Chrome
verification of the interactions that static tests cannot reach — entering and
leaving the editor state, `j`/`k` while editing, a scoreboard click filtering
the rail, and the two-row header at 1400px and 800px. B22's verification is the
model.

## 10. Decisions the user has not seen

Four were settled without confirmation and are cheap to reverse:

| Decision | §  | Alternative |
|---|---|---|
| Rail default 280px | 7 | Keep 164px; previews become tooltips |
| All three view toggles in `⋯` | 5 | Any flipped often enough stays inline |
| OCR muted grey above the correction | 6 | Strikethrough, or a diff |
| Counts book-wide | 5a | Page-scoped, or both |
