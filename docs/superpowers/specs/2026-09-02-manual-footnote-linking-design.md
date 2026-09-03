# Manual footnote linking

**Date:** 2026-09-02
**Status:** implemented on `feat/manual-footnote-linking`, not yet merged
(2026-09-03, 232 tests passing). Section 7a, §6's "matched by number", and §4's
paste rules were added *after* implementation — from review findings and first
live use. They are requirements now, not history.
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
| **ocr-content** | `ocr_content` | OCR input | superscript `³` | immutable, never written |
| **parsed-content** | `parsed_content` | registry (`blocks.json`) | `[^3]` | machine-derived, regenerated at ingest, committed |
| **human-edited-content** | `human_edited_content` | annotation (`annotations.json`) | `[^3]` | human, absent until edited |
| **footnote_links** | `footnote_links` | annotation | — | human link record |

The stored keys match the vocabulary exactly. This renames two existing fields —
`content` → `ocr_content` in the registry and `text` → `human_edited_content` in
the annotations — because a design that introduces a third text layer cannot
afford two of the three to be called by names that do not say which layer they
are. `content` next to `parsed_content` invites exactly the confusion this
design exists to remove.

**Blast radius, measured:** the rename touches `blocks.py`, `build_site.py`,
`footnotes.py`, `app.js` and five test files. `blocks.json` is regenerated, so
it carries no migration cost. The fixture's committed `annotations.json`
currently holds **zero records**, so it needs no migration either. Book
directories outside this repo may hold records with the old `text` key; a
one-shot rename over those files' keys covers them, and it is a key rename with
no value transformation.

Done as its **own commit, first on the branch** — revertable on its own, and it
means the feature is written in the final vocabulary rather than renamed
afterwards.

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

`footnote_links` sits on the **body** block — the one whose text the human is
editing — and lists the notes it cites:

```json
"kalikapurana-p1-003": {
  "human_edited_content": "...dharma[^3] and...",
  "footnote_links": [{
    "target": "kalikapurana-p1-019",
    "n": 3,
    "target_hash": "sha1:9c1e5b0a2f77"
  }]
}
```

A list, not a single value: a body block routinely cites several notes (page 1
block 16 cites 3, 4 and 5 today). The record lives on the body block because
that is where the human acts — the same block whose text they are editing —
so the edge and the text it annotates are written together.

Direction of storage is not a constraint on direction of use: the read-time
overlay (§6) generates **both** sides, so a note still knows what cites it.

### 3.1 `n` is read, never assigned

`n` is the note's own printed number, copied from its `footnote_n`. The human
supplies only the note's *identity*; the number is the machine's to know (§4).

It is deliberately **not** drawn from a separate range reserved for manual
links. A marker must render the same digit that is printed beside the note —
`[^99]` in the body against `3.` under the rule would be wrong on the page.

Nor is a reserved range needed to avoid collisions: **duplicate `n` within a
page is already normal**. Numbering resets per column, so page 1 of the fixture
holds two notes numbered 1, two numbered 2, and so on through 5. Notes have
always been identified by **block id**, never by number, and two notes sharing a
number in different columns are already distinguished today.

### 3.2 `target_hash` detects a moved target

Block ids are minted from `(book, page, source_index)`, so re-importing
unchanged OCR input reproduces them exactly — verified: 261 ids, identical
across two builds. Existing links keep resolving.

A re-**OCR** is the case that can break them. If Mistral emits a different
number or order of blocks, `source_index` shifts and an id can come to name a
different block; a stored link would then point somewhere wrong, silently.

So each link carries `target_hash`, a copy of the target's `content_hash` at
the time it was made. On read, a mismatch means the block that id names is no
longer the note that was linked. The link is **surfaced as stale, not dropped** —
the human made a judgment and the app does not get to discard it on a heuristic;
it flags it for review. A link written before this field existed has no hash and
is never treated as stale.

This complements rather than replaces committing `blocks.json` (§7): the commit
makes such a renumbering visible in review, and the hash makes it detectable at
runtime.

The record is otherwise an edge and nothing more. In particular, position is not
stored here — it is the position of the `[^3]` token inside the block's
human-edited-content, which is where a position naturally lives and where
ordinary text editing can move it.

## 4. The link flow

The human works from the **body block**, pasting in the id of the note it cites.
Block ids are already click-to-copy in both panes (`.bid`, "click to copy id"),
so the note's id is one click away — including on another page, which is what
makes cross-page linking fall out for free (§4.1).

Below the text area in the editor rail sits a list of links, one row per cited
note:

1. **`+`** adds a row: an empty text field.
2. **Paste** the note's block id into it. The app looks the id up in the
   registry, reads that note's own number (`footnote_n`), shows it as a
   **read-only label** beside the field, and appends `[^N]` to the end of the
   text area above.
3. **Place.** The human moves the `[^N]` token to its correct position in the
   text area and saves. Ordinary text editing; no special interaction, no glyph
   to hunt for on a keyboard.
4. **`−`** on a row removes that link and its `[^N]` token from the text.
5. **Clear the flag** when the position is right (§5).

**`N` is never typed.** It is read from the pasted note and displayed read-only,
so the human supplies only the identity of the note; its number is the machine's
to know. A pasted id that is not a `references` block, or has no footnote
number, is rejected rather than guessed at.

**A pasted id is matched case-insensitively.** Block ids are lowercase by
construction (`mint_id`), so an id differing only in case names the same block,
not a different one — `Kalikapurana-p1-010` must resolve. The field is rewritten
to the normalized form so the human sees what was matched. Anything else remains
a genuine miss.

**A rejection has to persist visually.** A transient message is not enough: it
fades and leaves a row that looks half-linked, with no label and no stated
reason. A rejected row keeps a red border until its id resolves. Learned in
first live use — a capital letter in a pasted id read as "nothing happened".

Step 2 appends at the end deliberately: the app knows the marker's number but
not its place, and putting it somewhere provisional and visible beats guessing a
position — the same "degrade gracefully rather than guess" rule that governs the
geometric linker.

Step 4 strips the token as well as the row. An `[^N]` left behind with no link
backing it would re-trigger the count-mismatch bailout in `_with_markers()` and
silently drop every marker in the block (§6). If the human already deleted the
token by hand, removal simply drops the row.

### 4.1 Cross-page linking is the normal case

Measured on the fixture, the orphans mostly do **not** pair up within a page:

```
orphan markers (marker, no note)     uncited notes (note, no marker)
  p2 blk014  n=4                       p1 blk011 n=5      p2 blk015 n=1
  p5 blk002  n=1                       p1 blk019 n=3      p2 blk016 n=2
  p5 blk012  n=2                       p2 blk008 n=3      p5 blk015 n=1
  p6 blk002  n=1                       p8 blk042 n=1
```

Page 6 has an orphan marker and no uncited note at all; page 1 has two uncited
notes and no orphan marker. All four orphan markers sit at low block indices
(`002`, `012`, `014`) — consistent with a marker near the top of a page citing a
note printed at the foot of the previous one.

An earlier draft of this design required clicking the target block on screen,
which would have left most of these unfixable. Pasting an id has no such limit:
an id is an id, so a note two pages back links exactly like one in view. No
armed-link mode, no cross-page navigation state, no separate code path.

## 5. Two flag channels, kept separate

`needsWork()` in `app.js` is defined as **machine-found problems only** — low
confidence and broken footnote links. That is deliberate (see the comment at
`app.js:81`); it is the cursor the `n`/`N` keys drive.

A human's own todo must not enter that channel, or personal follow-ups compete
with OCR defects in the same cursor. So this work adds a second, independent
block-level annotation field:

```json
"kalikapurana-p1-003": { "human_edited_content": "...", "flagged": true }
```

- **attention** (existing, machine): the OCR output has a defect.
- **flagged** (new, human): "I left myself a note here."

`flagged` is block-level, not nested inside `footnote_links`, because a block with
no footnote at all must be able to carry one — the field is intended to serve
arbitrary per-block todos later.

For this feature it means "the marker is in the block but not yet in the right
place". Linking sets it as a default the human can clear; **nothing else sets it
automatically**, so it never becomes another machine flag to dismiss. It is a
plain toggle — settable and clearable at will, so a mis-click does not stick.

The "uncited" flag on the note clears as soon as a `footnote_links` entry names
it, since the
note is then genuinely cited. `flagged` is independent of that.

## 6. Read-time overlay

`footnote_links` is applied when a page is served (`server.get_page`) and when the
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

**All three read paths must apply the overlay**, not just the two the editor
uses: `server.get_page`, `server.preview_book`, **and `build_site.build`**. The
first implementation wired only the two server routes, so manual links appeared
in the local preview and vanished from the published site — and preview is
precisely the thing that must rehearse publish faithfully. The overlay runs
before annotations are merged and before `reflow()`, identically in all three.

### Rendering both notations

`_with_markers()` gains a bracket-notation path. Which path runs is decided by
the layer the string came from: bracket for parsed-content and
human-edited-content, the existing superscript scan for raw ocr-content. One
function, two notations, no ambiguity about which applies.

### Refs are matched by number, never by position

`_with_markers()` originally paired the *k*-th marker found in the text with the
*k*-th entry of `footnote_refs`. That holds for OCR-derived refs only because
`link_page()` builds them by scanning left to right, so they arrive in text
order by construction.

**The overlay cannot maintain that invariant.** It appends manual refs to the
end of the list regardless of where their token sits — and §4 step 3 has the
human *move* the token into position. The moment a manual marker moves ahead of
a surviving geometric one, positional pairing crosses the wiring. Because the
rendered digit comes from the ref rather than from the text, both the digit and
the link are wrong:

```
refs: [{n:3, target:note-3}, {n:1, target:note-1, manual:true}]
text: "[^1]word[^3]"
   →  <sup><a href="#note-3">1</a></sup>word<sup><a href="#note-1">3</a></sup>
```

Marker 1 links to note 3 and vice versa — silently, on the published page, in
the feature's primary workflow.

So each token selects the ref whose `n` matches it, consuming refs in order
among equal numbers (a block may legitimately cite one note twice). A token
whose number has no ref left falls back to the same bail-out as a count
mismatch: render nothing rather than guess a pairing.

The count-mismatch bail-out itself stays, and stays first.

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
- commit both fixture registries (**~315 KB each**, indented JSON, diffs
  readably — parsed-content duplicates each block's text, so a registry is
  roughly double its pre-feature size, and this scales per book);
- invert the `blocks.json` assertion in
  [`ocrapp/tests/test_gitignore.py`](../../../ocrapp/tests/test_gitignore.py);
  the `site/` half of that test stays, and the `annotations.json` guards are
  untouched.

A re-ingest that changes any block's parsed-content then shows up as a
reviewable diff.

## 7a. `annotations.json` writes must be atomic

Added 2026-09-03 after a real corruption during first live use.

Two `uvicorn` servers were running against the same books directory. Both wrote
`annotations.json`; the second write was **shorter** than the first, and a plain
write does not truncate what it does not overwrite. The old file's tail survived
past the end of the new document, so the file held one valid JSON document
followed by the remains of another:

```
}                 <- end of the new, valid document
tion to these two as the direct sources of dharma[^3] assigns the Vedas ...
  }
}                 <- tail of the previous, longer version
```

Two consequences, both worse than the write itself:

1. **Every page in the app died.** `annotations.load()` is on every read path —
   `get_page`, `preview_book`, `build`. A `JSONDecodeError` propagated straight
   out of the request handler as a 500 naming nothing, so the app appeared
   simply broken with no pointer to the file at fault.
2. **A human edit was unrecoverable.** The surviving tail was truncated at the
   front, so the block's stored text could not be reconstructed from it. This is
   the one artifact in the project that cannot be regenerated (§2).

Therefore:

- **`save()` writes atomically** — serialize to a temp file in the same
  directory, then `os.replace()` onto the target. Truncation becomes structural
  rather than something a write has to remember, and an interrupted or
  concurrent write cannot leave a half-file. `os.replace` within one directory
  is a same-filesystem rename, so it is atomic.
- **`load()` fails with the path and the reason**, and states that the file is
  hand-made and must be repaired rather than deleted. A read path over an
  irreplaceable file owes the human a diagnosis, not a traceback.

This is a property of the annotation layer generally, not of footnote linking —
it is recorded here because this feature's writes are what exposed it.

**Not addressed:** nothing prevents two servers from sharing a books directory.
Atomic writes make each write whole, so neither corrupts the file, but a
last-writer-wins race can still discard the other's edit. A lock file or a
single-writer check is the fix if this recurs; it was not built on speculation.

## 8. Testing

- **Conversion round-trip** over the whole fixture: every marker preserved in
  number and order, and non-marker text byte-identical. (Already verified
  manually while writing this spec; becomes a test.)
- **Overlay**: a `footnote_links` record produces both directions of the link, and
  survives a registry rebuild.
- **Rendering**: a manually placed `[^3]` renders as a linked superscript, and
  the other markers in the same block still render — the count-mismatch bailout
  is the specific regression guarded against.
- **Flags**: "uncited" clears on link; `flagged` is independent of the machine
  attention channel and does not enter the `n`/`N` cursor.
- **Cross-page**: a link whose note is on another page resolves in both
  directions — the p6/p1 case from §4.1, which has no same-page pairing.
- **Paste validation**: a non-`references` id, an id with no footnote number,
  and an unknown id are each rejected with a message and change nothing.
- **Staleness**: a link whose `target_hash` no longer matches the target is
  flagged, not dropped; a link with no hash at all is never called stale.
- **Row removal**: `−` drops the row and its `[^N]`, and the block's remaining
  markers still render.
- **Gitignore**: registries tracked, `site/` still ignored, `annotations.json`
  still both un-ignored and tracked.
- **Rendering by number, not position**: a manual marker moved *ahead* of a
  geometric one in the text still renders each with its own digit and its own
  href. This is the defect all nine per-task reviews missed, because no test fed
  an overlay result through `_with_markers()` — the ref-level tests asserted
  counts and numbers but never rendered.
- **All three overlay call sites**: a link is visible in the built site, not
  only in the preview route.
- **Atomic writes**: a shorter `save()` over longer content leaves no tail
  behind, and no temp file survives a successful write (§7a).
- **Corrupt-file diagnosis**: `load()` on invalid JSON names the file and says
  it cannot be regenerated.
- **Paste normalization**: an id differing only in case resolves; an
  unresolvable id leaves the row visibly marked.

## 9. Deliberately out of scope

- **Splitting a `references` block that holds two notes inline** — an existing
  known limitation, noted in `footnotes.py`. Page 8 block 42 is the live case
  (`1. "सम्भवम् M. 2. एकवर्तितयः V.`), and it is one of the seven uncited notes,
  so linking it reaches only its first note.
- **Automatic re-linking after an OCR re-run.** A moved target is *detected*
  (§3.2) and surfaced for review, but re-pairing it is left to the human —
  guessing a new target is the failure mode spec §6a rejected.
- **Multi-writer coordination.** Atomic writes (§7a) make each write whole, but
  two servers on one books directory can still last-writer-wins away each
  other's edits. Build a lock only if it recurs.
- **Duplicate-link dedup.** Two rows naming the same note produce two identical
  refs and a doubled backlink. Cosmetic — the marker/ref counts still agree, so
  rendering is unaffected.
