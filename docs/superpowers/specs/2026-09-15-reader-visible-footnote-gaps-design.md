# Reader-visible footnote gaps

**Date:** 2026-09-15
**Status:** specified, not yet implemented.
**Addresses:** §1 and §2 of [`docs/issue-types.md`](../../issue-types.md), and
the "What a reader currently sees" question that document names as *"the biggest
open question on this page"*.
**Scope:** the published site only. No editor change, no annotation-field
change, no change to how links are computed.

## 1. The problem

Footnote linking is reconstructed from geometry
([`ocrapp/footnotes.py`](../../../ocrapp/footnotes.py)) and leaves two residues
in the Kālikāpurāṇa fixture — two halves of one broken link:

| | `issue-types.md` | measured in fixture |
|---|---|---|
| marker with no note ("orphan") | §1 | **4 markers**, in 4 blocks |
| note with no marker ("uncited") | §2 | **7 notes**, of 24 |

Both are **already detected** and already surfaced in the editor
(`summary.fn_counts()`, the issue rail, the header counters). Neither is
visible to a **reader** of the published site:

- An orphan marker renders `<sup class="fnm">4</sup>`; a working one renders
  `<sup class="fnm"><a href="#id">4</a></sup>`. No CSS distinguishes them — the
  current rule set is `sup.fnm` and `sup.fnm a`
  ([`site.css:97-101`](../../../ocrapp/static/site.css)). The two are visually
  identical, so **the reader discovers the marker is dead by clicking it and
  having nothing happen.**
- An uncited note renders as an ordinary `references` paragraph. Nothing
  indicates that a pointer to it was lost.

Verified counts, from `books/kalikapurana/blocks.json`:

```
live markers 20   dead markers 4   in blocks 4
note blocks 24    uncited 7
```

These match the three numbers `test_footnotes.py` already locks in and
`ROADMAP.md:729-731` records.

## 2. The decision this makes, and the one it does not

The existing rule — **never guess a link** — stands and is not revisited here.
A marker whose note cannot be found stays unlinked; nothing is attached to a
plausible neighbour. Spec §6a rejected the LLM pass for exactly the
confidently-wrong failure mode, and a sequence-order fallback was rejected for
the same reason.

What this spec decides is the *separate* question `issue-types.md` isolates:

> "don't guess" and "don't tell the reader" are two different choices, and only
> the first was actually decided.

**Decision: tell the reader.** For a scholarly text, presenting a reading with
a silently broken apparatus as though it were clean is the worse failure. A
reader who can see that a reference did not survive the scan can go to the
source scan; a reader who cannot see it is misled about what the edition
contains.

## 3. Requirements

1. **R1.** An orphan marker must be visually distinguishable from a working
   marker *without interaction*.
2. **R2.** An uncited note must be marked as such.
3. **R3.** The marking must be **one convention covering both**, not two — a
   reader should learn a single thing.
4. **R4.** The signal must not be carried by colour alone (greyscale, print,
   colour-blindness).
5. **R5.** Marked text keeps **full contrast and legibility**. No background
   fill, no `opacity`, no strikethrough, no restyling of the body text. Inherited
   from `test_css_cascade.py::test_lowconf_is_a_second_red_bar_and_nothing_else`,
   which encodes this position for the editor.
6. **R6.** No dashed or dotted rules — that test's docstring records them as
   *"rejected as visually noisy"*.
7. **R7.** Achromatic. Amber was rejected specifically against `references`
   blocks (whose type colour is already orange), and footnotes *are*
   `k-references`. The reader palette has five tokens and no warning hue; this
   adds none.
8. **R8.** The convention must be **documented on the page itself**, or the
   glyph reads as a typo.
9. **R9.** No new annotation field, no new published field beyond what is needed,
   no JS (the reader site ships zero JavaScript), no new dependency.
10. **R10.** A book with no such gaps must look exactly as it does today —
    including no editorial note.

## 4. Design

### 4a. One convention: a trailing `°`

Both halves get a trailing degree sign. Orphan markers additionally recede to
`--muted` and carry a `title`.

| case | rendered |
|---|---|
| working marker | `<sup class="fnm"><a href="#id">1</a></sup>` — unchanged |
| orphan marker | `<sup class="fnm fnm-dead" title="Footnote 4 is missing from the scanned page">4°</sup>` |
| uncited note | `<p class="u t-reference k-references u-uncited" …>` + `::after { content: " °" }` |

`°` satisfies R3/R4 (a glyph, not a colour), R7 (achromatic), and is unused
elsewhere in the reader's output. The marker keeps its printed digit, so
fidelity to the page is preserved (R5).

CSS added to [`site.css`](../../../ocrapp/static/site.css):

```css
sup.fnm-dead { color: var(--muted); cursor: help; }
p.u-uncited::after { content: " °"; color: var(--muted); }
```

`--muted` is already redefined under `prefers-color-scheme: dark`, so both adapt
with no extra rule.

### 4b. Where each is computed

**Orphan (§1)** — already available at the render seam. `_with_markers()`
(`build_site.py:123`) branches on `ref.get("target")`; the `else` at :163 *is*
the orphan branch. Only its markup changes.

**Uncited (§2)** — needs two things:

1. `reflow()` must carry `footnote_markers` into the unit. It currently copies
   `footnote_refs` and `footnote_n` only (`build_site.py:56-57`), even though
   ingest writes `footnote_markers` into `blocks.json` (`blocks.py:76`) and
   `apply_links()` maintains it (`manual_links.py:47`). The data exists; the
   projection drops it.
2. The predicate must be resolved **book-wide**, not per block. See §5.

Reuse `summary.fn_counts()` (`summary.py:25`) rather than re-deriving: it is the
locked-together counterpart of `fnCounts()` in `app.js:159-162`, and
`test_summary.py` pins the pair. It takes a plain dict, so a unit passes
straight in.

### 4c. Editorial note

In `render_book()`, beside the existing `.src` line, emitted **only** when the
book has at least one orphan or reader-uncited unit (R10):

> Some footnote references could not be recovered from the scan and are marked °.

This is what converts a stray glyph into a stated editorial convention (R8), and
is the highest-value part of the change for a scholarly reader.

## 5. The cross-page trap

**A note whose only marker is a cross-page manual link must NOT be marked
uncited.**

`apply_links()` writes the forward ref but no backlink when the target is on
another page — that is normal, not an error, and is the case manual linking
exists for (`manual_links.py:21-23,46`):

> "A target that is not in `blocks` is normal, not an error -- the note often
> sits on another page. The forward ref is still written; only the backlink has
> nowhere to go."

So `footnote_markers == []` does **not** imply uncited once manual links exist.
`fn_counts()` is still right for the editor, where such a note genuinely wants a
human look. On the reader site the note *is* correctly linked, from another
page, and marking it would print a **false claim to a reader** — the exact
failure this spec exists to avoid.

**Resolution.** `render_book()` collects every `ref["target"]` across all units
into a `cited` set first. A unit is reader-uncited iff:

```
fn_counts(unit)[1] == 1  and  unit["id"] not in cited
```

This is the one piece of new logic in the change, and the regression test in §7
exists for it specifically.

## 6. Accepted imprecision: `p8-042`

`kalikapurana-p8-042` reads `1. "सम्भवम् M. 2. एकवर्तितयः V.` — two inline notes
registered as note 1 only, the known ceiling recorded at `footnotes.py:118` and
in `ROADMAP.md`'s footnote-linking entry. It has no marker and will receive a `°`.

**It is marked like the rest; not special-cased.** Detecting multi-note blocks
is real work for one fixture occurrence, and the claim the `°` makes — a
footnote reference could not be recovered from the scan — is still true of it.
Revisit if a real volume makes these common.

## 7. Test plan

Added to `ocrapp/tests/test_build_site.py`.

| test | asserts |
|---|---|
| orphan marker is marked dead | `class="fnm fnm-dead"` and a `°` on the unlinked `<sup>`; fixture yields exactly **4** |
| working marker is untouched | the existing anchored form has no `fnm-dead` and no `°` |
| uncited note is marked | fixture yields exactly **7** `u-uncited` paragraphs |
| a cited note is not marked | a note with a backlink has no `u-uncited` |
| **cross-page manual link does not read as uncited** | §5 regression: note whose only marker is a manual link from another page gets **no** `u-uncited` |
| editorial note appears | present for the fixture book |
| editorial note is omitted when clean | a book with no gaps has no note (R10) |

**Updated** (they pin the current markup, and changing it is the point):

- `test_unmatched_marker_renders_without_a_link` (:334) — regex
  `r'<sup class="fnm">([^<])</sup>'` and `== 4`; must move to the new form.
- `test_unlinked_bracket_marker_renders_without_a_link` (:413) — asserts
  `'<sup class="fnm">9</sup>'`.

**Must keep passing unchanged**, as the guard on R9:

- `test_publish_allowlist_leaks_nothing` (:192) — note it asserts
  `"confidence" not in html.lower()`, so no class, `title`, or prose may use
  that word.
- `test_footnote_markers_are_anchored_in_the_built_page` (:317) — the working
  form is byte-pinned, including per-column scoping.

## 8. Out of scope

- §3 garbled text and §4 verse splits. Different issues; §4 has no detection at
  all yet and is the larger correctness gap.
- §8 stale manual links (`entry["stale"]`, `manual_links.py:44`) currently
  render as working links. The `fnm-dead` hook would serve them, but staleness
  is a different claim than absence and wants its own decision.
- The hyphen-rejoin marker loss (`_join_into`, `build_site.py:88`) — a
  data-fidelity ceiling, not a rendering one. No CSS can surface a marker that
  was deleted.
- Any legend, toggle, per-issue count, or JS on the reader site.
