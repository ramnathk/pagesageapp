# Manual footnote linking

**Date:** 2026-09-02
**Status:** design approved, not implemented
**Backlog item:** B18 in [`docs/ROADMAP.md`](../../ROADMAP.md)
**Supersedes:** the `footnote_of`-carries-position sketch in B18's roadmap entry —
position lives in the text, not in the link record (see §3).

## 1. The problem

Footnote linking is reconstructed from geometry
([`ocrapp/footnotes.py`](../../../ocrapp/footnotes.py)): a body block carries a
superscript glyph, the note lands in a `references` block beginning `"N. "`, and
the two are matched by number **within a column**. This works for most of the
corpus, but the 13-page Kālikāpurāṇa fixture leaves **4 markers with no note and
7 notes with no marker**.

These are OCR losses, not linker bugs — most often the marker digit was eaten by
an adjacent Devanagari mātrā, so nothing survives in the text for geometry to
match. No amount of better matching recovers a character that was never
transcribed. They need a human.

The asymmetry (7 vs 4) matters: some notes have **no surviving marker at all**,
so linking cannot merely pair two existing halves. The human must also
reintroduce the marker into the body text, and say where it belongs.

## 2. Vocabulary and layers

Four values per block. The first three are the same text at successive stages of
custody; the fourth is the link.

| name | stored as | layer | notation | mutability |
|---|---|---|---|---|
| **ocr-content** | `content` | OCR input | superscript `³` | immutable, never written |
| **parsed-content** | `parsed_content` | registry (`blocks.json`) | `[^3]` | machine-derived, regenerated at ingest, committed |
| **human-edited-content** | `text` | annotation (`annotations.json`) | `[^3]` | human, absent until edited |
| **footnote_of** | `footnote_of` | annotation | — | human link record |

`content` and `text` keep their existing key names — both have live readers in
`blocks.py`, `build_site.py`, `app.js` and the tests, and `text` appears in the
committed `annotations.json`. Renaming stored keys to match the vocabulary is a
tractable but repo-wide change and deliberately **not** part of this work: it
would rewrite the one irreplaceable artifact for cosmetic reasons. The mapping
above is the contract; prose, comments and UI use the vocabulary names.

### Why parsed-content exists

Two independent reasons, either of which would justify it:

**Notation.** A superscript glyph cannot be typed on an ordinary keyboard, so a
human placing a marker by hand needs a notation they can type, cut and paste.
`[^3]` is Pandoc/Obsidian footnote-reference syntax, so the Markdown corpus gets
correct rendering for free, and `[^12]` is unambiguous where a two-digit
superscript run relies on an adjacency rule to parse.

**Honest edit provenance.** Today `text: null` means "unedited". Seeding the
editing box from ocr-content in order to append a marker would flag the block as
human-edited when not one word changed. With parsed-content as the baseline, a
human edit is a real divergence from it, and the flag tells the truth.

It also gives the machine's own contribution a place to live, which is the seam
a future multi-author model needs: normalization is attributable to the
pipeline, later edits to their authors.

### The conversion is deterministic

parsed-content is ocr-content with every superscript run rewritten to `[^n]`,
using the existing `marker_digits()` scan — the same parse that already drives
geometric linking. No inference, no model, no heuristic.

Verified against the real fixture (`books/kalikapurana`, 13 pages) before this
spec was written:

- 16 blocks contain markers, 24 markers total;
- all 16 convert cleanly — every marker preserved in number and order;
- with the markers removed from both sides, the strings are byte-identical, so
  no surrounding text is disturbed;
- **zero** blocks already contain a `[^` sequence, so the notation introduces no
  collision with existing content.

Blocks with no markers have parsed-content identical to ocr-content.

## 3. The link record

`footnote_of` sits on the **note** block (the orphaned `references` block) and
names its body target:

```json
"kalikapurana-p1-014": {
  "footnote_of": { "target": "kalikapurana-p1-003", "n": 3 }
}
```

That is the whole record: an edge, nothing more. Marker **position** is not
stored here — it is the position of the `[^3]` token inside the target's
human-edited-content, which is where a position naturally lives and where
ordinary text editing can move it.

## 4. The link flow

1. **Select** the orphaned note, choose "link to block", then click the body
   block. The app writes `footnote_of`.
2. **Seed.** If the target has no human-edited-content yet, it is seeded from
   the target's parsed-content with `[^n]` appended at the end. Seeding from
   parsed-content is why the notation is already uniform — nothing has to be
   converted at this point.
3. **Place.** The human drags or retypes the `[^3]` token to its correct
   position in the textarea and saves. Ordinary text editing; no special
   interaction and no glyph to lose.
4. **Clear the flag** when the position is right (§5).

Step 2 appends at the end deliberately: the app knows the marker's number but
not its place, and putting it somewhere provisional and visible is better than
guessing a position — the same "degrade gracefully rather than guess" rule that
governs the geometric linker.

## 5. Two flag channels, kept separate

`needsWork()` in `app.js` is defined as **machine-found problems only** — low
confidence and broken footnote links. That is deliberate (see the comment at
`app.js:81`); it is the cursor the `n`/`N` keys drive.

A human's own todo must not enter that channel, or personal follow-ups compete
with OCR defects in the same cursor. So this work adds a second, independent
block-level annotation field:

```json
"kalikapurana-p1-003": { "text": "...", "flagged": true }
```

- **attention** (existing, machine): the OCR output has a defect.
- **flagged** (new, human): "I left myself a note here."

`flagged` is block-level, not nested inside `footnote_of`, because a block with
no footnote at all must be able to carry one — the field is intended to serve
arbitrary per-block todos later.

For this feature it means "the marker is in the block but not yet in the right
place". Linking sets it as a default the human can clear; **nothing else sets it
automatically**, so it never becomes another machine flag to dismiss. It is a
plain toggle — settable and clearable at will, so a mis-click does not stick.

The "uncited" flag on the note clears as soon as `footnote_of` exists, since the
note is then genuinely cited. `flagged` is independent of that.

## 6. Read-time overlay

`footnote_of` is applied when a page is served (`server.get_page`) and when the
site is built (`build_site`) — **never baked into `blocks.json`**. The registry
is regenerated at ingest, so a human link written into it would be destroyed by
the next re-ingest.

The overlay contributes the reciprocal entries the geometric linker would have
produced had the marker survived:

- a `footnote_refs` entry on the body block, and
- a `footnote_markers` backlink on the note.

Downstream code then sees a manual link as an ordinary one, and neither the
badge logic nor the rail counters need to know the difference.

This is also what keeps rendering correct. `_with_markers()` bails out entirely
when the marker count found in the text differs from the length of
`footnote_refs` — so a hand-added `[^3]` with no matching ref would silently
drop **every** marker in that block. The overlay supplies the ref, so the counts
agree.

### Rendering both notations

`_with_markers()` gains a bracket-notation path. Which path runs is decided by
the layer the string came from: bracket for parsed-content and
human-edited-content, the existing superscript scan for raw ocr-content. One
function, two notations, no ambiguity about which applies.

## 7. `blocks.json` becomes a committed artifact

The Cloudflare hosting design
([`2026-09-01-cloudflare-hosting-design.md`](2026-09-01-cloudflare-hosting-design.md),
R1) already decided this and supersedes the rule in `.gitignore:78`; the
implementation simply has not happened — line 94 still ignores it and no
registry is tracked. This work carries the flip, because parsed-content is
exactly the kind of derived value whose changes must be reviewable: shipping it
inside an ignored file means the first re-ingest can alter every block's
baseline invisibly, underneath the annotations that diverge from it.

- un-ignore `**/blocks.json`;
- commit both fixture registries (~228 KB each, indented JSON, diffs readably);
- invert the `blocks.json` assertion in
  [`ocrapp/tests/test_gitignore.py`](../../../ocrapp/tests/test_gitignore.py);
  the `site/` half of that test stays, and the `annotations.json` guards are
  untouched.

A re-ingest that changes any block's parsed-content then shows up as a
reviewable diff.

## 8. Testing

- **Conversion round-trip** over the whole fixture: every marker preserved in
  number and order, and non-marker text byte-identical. (Already verified
  manually while writing this spec; becomes a test.)
- **Overlay**: a `footnote_of` record produces both directions of the link, and
  survives a registry rebuild.
- **Rendering**: a manually placed `[^3]` renders as a linked superscript, and
  the other markers in the same block still render — the count-mismatch bailout
  is the specific regression guarded against.
- **Flags**: "uncited" clears on link; `flagged` is independent of the machine
  attention channel and does not enter the `n`/`N` cursor.
- **Gitignore**: registries tracked, `site/` still ignored, `annotations.json`
  still both un-ignored and tracked.

## 9. Deliberately out of scope

- **Cross-page linking.** The click target must be on screen, so a note whose
  body lives on another page cannot be linked by this flow. The fixture may not
  contain the case; build it when it appears rather than on spec.
- **Renaming `content` / `text`** to match the vocabulary (§2).
- **Splitting a `references` block that holds two notes inline** — an existing
  known limitation, noted in `footnotes.py`.
