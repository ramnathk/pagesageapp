# What can be wrong with a page

A catalogue of the problems a **page or a block** can have once it's been
scanned and OCR'd — written in terms of **what's wrong with the text**, not
what's wrong with the code. For each one: what it looks like, how bad it is,
what we do about it today, and what we should probably do instead.

This is a "what to build next" list. It is not a bug list and not a user guide.

**Scope: one page at a time.** Problems with a whole volume — too big to OCR in
one pass, no confidence scores, only a partial extract captured, nothing
checking quality before publish — are deliberately out of scope here and tracked
in [`ROADMAP.md`](ROADMAP.md).

---

## How to read the entries

Each problem gets the same four questions:

| | |
|---|---|
| **What it looks like** | How you'd recognise it, as a person reading the page |
| **Why it happens** | The underlying cause — usually the printed page, not the software |
| **Today** | What the annotation tool shows you, and what a reader of the published text gets |
| **Open question** | The decision that hasn't been made |

**One term worth pinning down**, because it's used throughout: a **block** is
one chunk of text the OCR carved the page into — roughly a paragraph, a verse,
a heading, or a single footnote. It's the unit everything is counted in.

---

# The problems

## 1. A footnote marker that points nowhere

**What it looks like.** The verse has a little superscript `4` in it, but
there's no footnote 4 printed at the bottom of that column. A reader sees a
number and has nothing to look up.

**Why it happens.** Almost never a linking mistake — the footnote text is
genuinely missing from what we captured. The usual cause is that the tiny
superscript digit was printed on top of a Devanagari vowel mark, and the OCR
read the two overlapping marks as one character and dropped the digit. Sometimes
the note is simply on a page we haven't scanned.

**Today.**
- *In the tool:* the block gets an amber warning, `⚠ 1 unlinked`, and a dead
  chip reading `4 → (no footnote)`. It counts toward the "refs" total in the
  header, and you can click that to get a list of every one in the book.
- *For a reader:* the `4` is printed, greyed, and followed by a small `°` —
  `4°` — with a hover note reading "Footnote 4 is missing from the scanned
  page". It is no longer clickable *and no longer pretends to be*. A line under
  the book title states the convention.

**If you can fix it** — the note does exist, the tool just didn't connect it —
you paste the note's id into the block's "cites footnotes" list, and the tool
drops a `[^4]` marker at the end of the text for you to drag into place.

**Open question.** Most of these *can't* be fixed, because the text isn't on the
page. Right now there's no way to say "I checked, it's genuinely lost" — so they
sit in the problem count forever and it can never reach zero. See §7.

## 2. A footnote nothing refers to

**What it looks like.** Footnote 3 is printed at the bottom of the page, but no
`3` appears anywhere in the text above it. The note is there; the pointer to it
isn't.

**Why it happens.** Same cause as §1, from the other direction — the marker got
eaten instead of the note. These two are two halves of one broken link, and
usually you fix both in the same visit.

**Today.**
- *In the tool:* `⚠ no marker`, counted in the same "refs" total as §1.
- *For a reader:* the note carries the same trailing `°` as a dead marker —
  one convention covers both halves of the broken link, so a reader learns a
  single thing rather than two.

⚠️ **One imprecision, accepted knowingly.** A note whose marker sits on
*another* page (which manual linking exists to record) is correctly **not**
marked — the reader site resolves this across the whole book, not page by page,
because telling a reader a working reference is broken is worse than saying
nothing. But a block holding two notes inline (`p8-042`, `1. … 2. …`) is
registered as note 1 only and does get a `°`. The claim stays true of it — a
reference wasn't recovered — just imprecise about which.

## 3. Garbled or unreadable text

**What it looks like.** A word or line that's clearly wrong —
`vedodharma-nūlam` where the page says something else. Nonsense, not a typo.

**Why it happens.** Usually genuine damage to the printed page: faded ink,
bleed-through from the other side, a crease. Occasionally the OCR misreading a
clean page. The distinction matters — one is fixable by re-reading the scan,
the other isn't fixable at all.

**Today.** The OCR reports how confident it was on every block. Anything below
about 0.85 is flagged red as "low confidence" and lands in the review list.
That threshold catches real damage reliably — good blocks score around 0.986.
A reader of the published text sees the garbled words with no warning.

**Open question.** There's an idea on the roadmap to re-read just the damaged
blocks with a better model. Worth testing on a genuinely faded block first — if
a better reader can't recover it, the effort doesn't pay for itself.

## 4. A verse split across two blocks, or two verses crammed into one

**What it looks like.** Verse 48 starts in one chunk and finishes in the next —
and that next chunk has already started verse 49. Or ten lines of quoted verse
sit inside a single chunk with prose around them.

**Why it happens.** The OCR carves the page up by layout, not by meaning. It has
no idea where a verse ends.

**Today.** **Nothing flags this.** It isn't counted, warned about, or visible
anywhere. You only find it by reading.

**Why it matters more than it looks.** Every verse in the corpus is joined to
its commentary and translation by a verse number. If the chunks don't line up
with the verses, none of that can be assigned. This is the single thing blocking
export to the corpus format — and the one problem on this page with no detection
at all.

**Open question.** Merging two chunks into one is designed but not built. There
are real cases waiting in the sample book.

## 5. A hyphenated word split across a page break

**What it looks like.** Page 1 ends `…produced the purāṇa-` and page 2 begins
`saṃhitā out of the materials…`.

**Why it happens.** Normal typesetting.

**Today.** Handled — the two halves are rejoined automatically when the text is
published. Working correctly.

⚠️ **One side effect worth knowing:** when a rejoin happens, any footnote
markers in the second half are dropped rather than risk pointing at the wrong
word. So the published page can have fewer markers than the tool showed you,
and nothing reports it.

## 6. Corrections that don't show up

**What it looks like.** You fix the text of a table, a heading, or an image
caption — and the published page still shows the original OCR text.

**Why it happens.** The display that shows OCR text alongside your correction
only handles ordinary paragraphs. Tables, headings, and images fall through it.

**Today.** Affects 15 blocks out of 261 in the sample book. Left alone
deliberately — "what does a side-by-side view of a corrected *table* even look
like" is a real design question nobody has answered.

## 7. A problem you've checked and can't fix

**What it looks like.** You've confirmed footnote 4 is genuinely not on the
page. There's nothing more to do. But the tool still counts it as outstanding
work, every time you open the book.

**Why it matters.** The sample book has 11 of these that can never be fixed —
the ink isn't on the paper. So the problem counter can never reach zero, which
means it stops being a to-do list you can work through and becomes background
noise you learn to ignore. That's the real cost: a counter that's permanently
non-zero is a counter you stop reading.

**Today.** There's no way to record "checked, genuinely lost." Three similar
markers exist but none of them mean this:

| Marker | What it actually means |
|---|---|
| `skip` | Not part of the text — a page header, a running title |
| `flagged` | Come back to this — the opposite of "done" |
| `reviewed` | I've been through this page — but it's per-page, and it doesn't clear the counts |

**Open question.** This is probably the highest-value small addition on this
page: one "accepted, unfixable" mark would let the count mean something again.

---

## 8. A footnote link you made by hand that has gone stale

**What it looks like.** You connected a marker to its footnote by hand. Later
the page is re-OCR'd, the footnote's text shifts, and the connection is now
pointing at something that may no longer be the right block.

**Why it happens.** Hand-made links are stored against a fingerprint of the
target's text. If that text changes, the fingerprint stops matching.

**Today.** Partly handled, and the important half is right: the link is marked
stale rather than deleted, so the judgment you made is never thrown away.

⚠️ **But a stale link is still counted as fixed.** It shows as an amber border
inside the editor and nowhere else — not in the header count, not in the problem
list. So a re-OCR could quietly break every hand-made link on a page and no
counter would move.

---

# What a reader currently sees

Worth stating plainly, because it's a consistent gap rather than a list of
separate ones. **Nearly every problem above is invisible on the published site.**

| Problem | What the reader gets |
|---|---|
| Dead footnote marker | ✅ `4°`, greyed, with a hover note — marked as unresolved |
| Uncited footnote | ✅ The same trailing `°` |
| Garbled text | The garbled words, unmarked |
| Verse split across blocks | Two paragraphs where there should be one |

**§1 and §2 are now marked** (2026-09-15, design:
[`reader-visible-footnote-gaps`](superpowers/specs/2026-09-15-reader-visible-footnote-gaps-design.md)).
The remaining two rows are still silent.

The decision behind this was deliberate and is the right one: **never guess.**
A footnote we can't resolve is left unlinked rather than attached to a plausible
neighbour, because a confidently wrong link is worse than an obviously missing
one.

But "don't guess" and "don't tell the reader" are two different choices, and
only the first was actually decided. For a scholarly text the honest move is
probably to mark uncertainty visibly — a dead marker shown as dead, damaged text
shown as damaged — rather than presenting a flawed reading as a clean one.

**Decided for footnotes (§1, §2) on 2026-09-15: tell the reader.** Both halves
of a broken footnote link now carry a trailing `°`, achromatic and
full-contrast, with one line under the book title stating the convention. A
book with no gaps renders exactly as before.

**Still open for §3 garbled text**, which is the harder case: a dead marker is
a fact about the apparatus, but "this word is probably wrong" is a claim about
the *reading*, and marking it wrong where the print is merely faded would
mislead in the other direction.

---

# Ranked by what to do next

1. **§7 accepted-unfixable** — small, and it's what makes the counters usable.
2. **§4 verse/block mismatch** — biggest correctness gap, zero detection today,
   and it blocks corpus export entirely.
3. **§8 stale links counted as fixed** — quiet data loss; the kind of thing
   found long after it matters. The `fnm-dead` hook added for §1 would serve
   it, but staleness is a different claim than absence and wants its own call.
4. **Raw `[^3]` leaking to the reader** — found 2026-09-15 while marking §1.
   `_with_markers()` bails out when a block's marker count doesn't match its
   ref count (`build_site.py:134`) and returns the text *unwrapped*, so the
   editing notation reaches the published page. One block today
   (`p1-003`: two refs, one surviving token — the `[^4]` was never
   transcribed). Small, and purely reader-facing.

~~The reader-visibility question~~ — decided for §1/§2 on 2026-09-15; still
open for §3 (see above).

---

<details>
<summary>Where this lives in the code</summary>

For whoever implements the above. Deliberately tucked away — the list above
should be readable without any of it.

- Footnote linking: `ocrapp/footnotes.py` (`link_page` matches a marker to a
  note **by number within a column**, never by order — one sample page has two
  independent `1..5` runs side by side)
- Counting: `ocrapp/summary.py` and the matching functions in
  `ocrapp/static/app.js`. **The rules are written twice, once per language, on
  purpose** — the server counts book-wide so a long book ships a small summary,
  the browser counts live so edits update instantly. Change one, change both.
- Manual links and staleness: `ocrapp/manual_links.py`
- Publishing: `ocrapp/build_site.py`
- Counts are of **blocks, not defects** — a block with four dead markers counts
  once.

</details>
