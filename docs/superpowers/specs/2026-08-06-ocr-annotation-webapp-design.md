# OCR Annotation Web App — Design Spec

**Date:** 2026-08-06
**Status:** Draft for review
**Topic:** Render Mistral OCR output to HTML and build a human-in-the-loop web
app to annotate blocks (original / commentary / translation, language, etc.)
and export them into the PageSage corpus.

---

## 1. Goal & context

We run scanned Sanskrit/Hindi/English books through **Mistral OCR**, which
emits, per page, a `page-metadata.json` of **blocks** — each with a bounding
box, a semantic `type`, and Markdown `content` — plus extracted images.

We want two things from that output:

1. **See it well** — render the OCR as clean, readable HTML *side-by-side with
   the original scan*, so we can judge OCR quality and reading order.
2. **Turn it into corpus** — visually label each block with the metadata the
   PageSage corpus needs (`unit_type`, `language`, `script`, `canonical_id`,
   `comments_on`…) against the scan, then **export** `corpus/**/*.md` files in
   the format defined by the repo README — instead of hand-authoring Markdown.

The tool is **reusable across books** (Kālikāpurāṇa, Mahānirvāṇa, Tantrāloka…);
the 13-page Kālikāpurāṇa OCR sample is the first test case.

### Non-goals (YAGNI)
- **No automatic language classification** (Hindi vs Sanskrit). Both are
  Devanagari; distinguishing them is an unreliable NLP problem and not needed to
  render a page. Language is a value the **human assigns** during annotation.
- **No editing of the OCR input.** Mistral output is immutable; corrections and
  labels live in a separate layer.
- **No re-implementation of OCR**, no cloud hosting, no multi-user auth. This is
  local, single-user, personal tooling.
- **No pixel-faithful facsimile renderer.** The OCR-text pane is a *semantic
  reflow* view; fidelity to page geometry is provided by showing the actual scan
  next to it, with a bounding-box overlay.

---

## 2. Architecture — three clean layers

```
┌─────────────────┐    ┌──────────────────────┐    ┌────────────────────┐
│ 1. OCR INPUT    │    │ 2. ANNOTATION LAYER  │    │ 3. CORPUS (derived)│
│ (immutable)     │──▶ │ (app-owned)          │──▶ │ corpus/**/*.md     │
│ page-*.json     │    │ blocks.json          │    │ (README format)    │
│ _scan/*.jpg     │    │ annotations.json     │    │ regenerated        │
│ img-*.jpeg      │    │ book-profile.yaml    │    │ on export          │
└─────────────────┘    └──────────────────────┘    └────────────────────┘
```

The separation is the core design decision: **OCR stays pristine, labels are
their own layer, corpus is regenerated.** Re-running OCR or correcting text
never clobbers annotation work — the app reconciles by geometry (§4).

Delivery is **local server + files**: a small Python (FastAPI) server on
`localhost` serves a no-build vanilla-JS frontend, reads OCR folders, and reads
/ writes the annotation-layer files, all inside the git repo.

---

## 3. File layout

Per book, everything lives beside the existing OCR folder:

```
<book>.mistralOCR/
  pages/page-N/page-metadata.json      # OCR input (immutable)
  pages/page-N/img-*.jpeg              # OCR-extracted figures (immutable)
  _scan/page-NN.jpg                    # page raster (generated at import, pdftoppm)
  book-profile.yaml                    # per-book config (§6)
  blocks.json                          # app-owned block registry (§4)
  annotations.json                     # human labels, keyed by block id (§7)
```

Corpus output goes to the existing `corpus/<work>/…` tree in README format (§8).

### `book-profile.yaml`
Thin, hand-tunable overrides for what inference can't know:
```yaml
book: kalikapurana                 # slug; namespaces block ids
work: kalikapurana                 # corpus work slug
book_version: kalikapurana-<ed>    # corpus book_version
title: Kālikāpurāṇa
source_pdf: "sample files/kalika few pgs.pdf"
columns: auto                      # auto | 1 | 2  (per-page auto-detect default)
footnotes:
  markers: superscript             # body markers are ¹²³⁴⁵ …
  resets_per: column               # numbering restarts per COLUMN, not per page
                                   # (§6 — physical page 1 has two 1..5 runs)
suppress_running_head: true        # 'header' blocks are chrome, not content
```

---

## 4. Block identity & reconciliation

**Problem:** Mistral assigns **no block id** (only `imageId` on image blocks;
`tableId` is always null in our sample). The only handle is array position,
which is fragile — re-OCR can reorder it.

**Scheme: app-owned ids minted on import.**
- On first import, each block gets a stable id: **`<book>-p<page>-<seq>`**
  (e.g. `kalikapurana-p3-007`), where `seq` is a zero-padded per-page counter.
- The id, its **source geometry**, a **content hash**, and page/original-index
  are recorded in `blocks.json`. Annotations reference the id, never the array
  index.
- **Re-import reconciliation:** when OCR is re-run, match new blocks to existing
  ids by **bounding-box overlap (IoU) on the same page**, tie-broken by content
  similarity. Matched → keep id; unmatched new block → mint new id; unmatched
  old id → mark `orphaned` (its annotation is preserved but flagged for review).

`blocks.json` record shape:
```json
{
  "id": "kalikapurana-p3-007",
  "page": 3, "source_index": 7,
  "type": "references",
  "box": [63, 812, 375, 834],
  "content_hash": "sha1:…",
  "reading_order": 12,
  "script": "iast-latin",
  "confidence": 0.821          // averageContentConfidenceScore from OCR, when enabled
}
```

**Enable block confidence on every OCR run.** Mistral returns per-block
`confidenceScores` only when requested (our first run had them `null`; the
annotation run, with confidence set to `Block`, populated them — median block
confidence 0.986). Low scores are a reliable "needs review" signal (see §5, §7).

---

## 5. Rendering & the side-by-side viewer

The viewer is the app's primary screen and the formalized version of the
throwaway QC tool already built.

**Layout:** page-congruent split — **scan left, OCR-text right**, page N ↔ page
N, with a page navigator. Scan pane is sticky while the text scrolls.

**Left (scan) pane:**
- The rendered page image with an **absolute-positioned bounding-box overlay**,
  boxes placed as **% of the JSON coordinate space** (resolution-independent),
  color-coded by block type.
- Each box shows its **unique id** (label toggle) and links to its text block.
- Toggles: boxes on/off, id labels on/off.

**Right (OCR-text) pane — semantic reading view:**
- Blocks in **reconstructed reading order** (§6), each rendered by type:
  - `title` → heading; `text` → paragraph (preserve line breaks);
  - `references` → **demarcated footnote block** (rule above, smaller, indented),
    with body superscript markers (¹²³…) **linked** to their note (§6);
  - `table` → HTML table parsed from the Markdown pipe table;
  - `image` → the extracted `img-*.jpeg`;
  - `header` → rendered as running-head chrome (suppressible via profile).
- Each block shows its type tag + **unique id chip** (click to copy).

**Two-way linking:** hovering a box highlights its text block and vice-versa;
clicking scrolls the counterpart into view.

**Confidence surfacing:** blocks carrying a low OCR `confidence` (< ~0.85) are
visually flagged (e.g. a warning tint / badge) on both panes, and can be
filtered to "low-confidence only" — so proofreading attention goes where the OCR
was least sure (§4).

**Fonts/scripts:** per-block `lang`/font from detected script (§6); a Devanagari
+ IAST-diacritic-capable serif stack.

---

## 6. Layout inference (per page, from geometry)

- **Column detection:** cluster block `topLeftX` values per page; 2 clear
  clusters ⇒ two columns, else single. Full-width blocks (width > ~55% page)
  stay in the single flow. `book-profile.columns` overrides when ambiguous.
  *(This book proves per-page detection is required: intro pages are 2-column
  prose; index pages are 1-column tables.)*
- **Reading order:** column-major (left column top→bottom, then right), headers
  first. Stored as `reading_order` in `blocks.json`; **manually overridable** in
  the app (Phase 2) for the cases inference gets wrong.
- **Script detection (per block):** Devanagari Unicode range (U+0900–097F)
  present ⇒ `devanagari`; else Latin + combining diacritics ⇒ `iast-latin`.
  Sets font/`lang` and pre-fills the annotation `script` field (human can
  override). **Script only — never language.**
- **Footnote linking:** match body superscript markers (U+00B9/B2/B3 and
  U+2074–2079) to `references` blocks whose content starts `1.`, `2.`… A single
  block may carry several markers (e.g. `p1b16` has ²,⁴,⁵) ⇒ the mapping is
  **many-to-many** and must emit one anchor per in-text marker.
  - **Numbering resets per footnote-sequence, which on multi-column pages is
    per *column*, not per page.** Physical page 1 of this book has two
    independent `1..5` footnote runs — one per column. So linking must be
    **scoped by column** (via geometry): markers in a column bind only to
    `references` blocks in that same column. This is why the reset is keyed to
    the detected column region, not the page.
  - **Degrade gracefully:** if a column's marker/reference counts don't
    reconcile (OCR drops or mangles markers — several are missing across these
    pages), render footnotes demarcated but leave the unmatched ones **unlinked**
    rather than guessing.

### 6a. Footnote linkage: reconstructed in-pipeline (verdict, evaluated 2026-08-06)

Base OCR provides **no** marker↔footnote linkage (§4). We evaluated Mistral's
`document_annotation` (a custom-schema LLM pass) as an alternative on pages 1–3:

- **Where it worked:** distinctive *semantic* matches — `Viṣṇu-P`, `Vāyu-P`,
  `Brahmāṇḍa-P` footnotes correctly bound to "The Viṣṇu-P.² … Vāyu-P.⁴ …
  Brahmāṇḍa-P.⁵", and "five characteristics … mentioned³".
- **Where it failed (disqualifying as ground truth):** confused a footnote's own
  text for the body reference; self-referential links; wrong-marker links
  (footnote ⁴ bound to a ² sentence); duplicate/hallucinated entries; running-head
  text bled into a footnote.
- **Two structural blockers:** (1) it **ignores geometry**, so it mis-attributes
  pages — it split physical page 1's two columns into "page 1" and "page 2",
  breaking any per-page/per-column reset. (2) It returns body **phrases, not
  block ids**, so results still need a lossy phrase→block back-match.

**Decision:** linkage is **reconstructed in-pipeline** from geometry + content
(regex marker matching scoped per column, §6), which is *better* positioned than
the annotation LLM for this two-column, footnote-per-column layout precisely
because it uses the bounding boxes the LLM ignores. `document_annotation` is at
most an **optional weak second signal** (agreement raises a link's confidence,
disagreement flags it for review) — never a dependency, also because of its
8-page cap and the id-join problem. Annotation does **not** improve the
underlying OCR text (identical transcription, same garbles).

---

## 7. Annotation model

> **Superseded for Phase 2.** Phase 2 narrowed to text correction + typing for a
> public reading site, dropping the corpus fields below (`canonical_id`,
> `comments_on`, `translated_from`, …) to Phase 3. See
> [`2026-08-06-ocr-editor-public-site-design.md`](2026-08-06-ocr-editor-public-site-design.md).
> The model below remains the target for Phase 3.

The human labels blocks (primarily `text`, but any type) toward corpus export.
Stored in `annotations.json`, keyed by block id:

```json
{
  "kalikapurana-p3-007": {
    "unit_type": "mula",            // mula | commentary | translation | reference | skip
    "language": "sa",               // sa | hi | en  (human-assigned)
    "script": "devanagari",         // pre-filled from detection, editable
    "canonical_id": "1.21",         // corpus join key
    "verse_number_in_book": 21,
    "commentator": null,
    "comments_on": null,            // list, for commentary units
    "translation_status": "original",
    "translated_from": null,
    "notes": "",
    "corrected_text": null          // optional human OCR correction (overrides content on export)
  }
}
```

**Interaction:** select a block (scan box or text) → an annotation panel; fast
dropdowns + keyboard shortcuts; **autosave** each change via the API. `unit_type`
`skip` excludes a block (running heads, page numbers, garbage) from export.
Blocks can be **merged/split** (a verse split across two boxes, or two verses in
one box) — structural edits recorded in `blocks.json`.

**Confidence-driven review:** blocks are sortable/filterable by OCR `confidence`
(§4); low-confidence blocks surface first for proofreading, and `corrected_text`
captures the fix without touching the immutable OCR input.

**Open question:** how footnotes/`references` map to corpus units — likely a
`reference` unit type or attached as notes to the block they annotate. Resolve
in Phase 2 against real data.

---

## 8. Corpus export

`POST /export` generates `corpus/<work>/…` Markdown from OCR content (or
`corrected_text`) + annotations, matching the README format exactly:

- **Filename:** `<canonical_id>--<unit_type>--<book_version>.md`
  (commentary with null `canonical_id` → `<comments_on[0]>--commentary--…`).
- **Frontmatter:** `work`, `canonical_id`, `book_version`, `unit_type`,
  `language`, `script`, `chapter`, `verse_number_in_book`, `source_page`,
  `translation_status`, `translated_from`, `commentator`, `comments_on` — sourced
  from the annotation record + profile, `null` where inapplicable.
- **Body:** the block's text; machine translations later added as flagged
  blockquotes (README convention).
- Export is **idempotent and re-runnable**; a dry-run diff before writing.

---

## 9. Server API (FastAPI)

```
GET  /books                              list OCR books (folders + profiles)
POST /books/{book}/import                render scans, mint/reconcile ids → blocks.json
GET  /books/{book}/pages/{n}             blocks + geometry + scan url + annotations
GET  /scan/{book}/page-NN.jpg            serve page raster
GET  /img/{book}/{page}/{name}           serve extracted figure
PUT  /books/{book}/blocks/{id}           save annotation (autosave)
POST /books/{book}/blocks/merge|split    structural edits
PUT  /books/{book}/blocks/{id}/order     reading-order override
POST /books/{book}/export                dry-run + write corpus/**/*.md
```

Frontend: static HTML/CSS/vanilla JS (no build step), served by the same server.

---

## 10. Delivery phases

> **Re-scoped 2026-08-06.** Phase 2 became *text correction + typing for a public
> reading site*; merge/split and corpus export moved to Phase 3. Live status and
> the deferred-work list: [`docs/ROADMAP.md`](../../ROADMAP.md).

- **Phase 1 — Viewer & identity.** ✅ Shipped. Import pipeline (scan render via
  `pdftoppm`, id minting, `blocks.json`), side-by-side viewer with overlay +
  hover-linking + visible ids, column/reading-order/script inference.
- **Phase 2 — Editor & public site.** Text correction, `unit_type`/`language`/
  `script` labelling, autosave `annotations.json`, static reflowed HTML on a
  public domain. Design:
  [`2026-08-06-ocr-editor-public-site-design.md`](2026-08-06-ocr-editor-public-site-design.md).
- **Phase 3 — Semantic layer & corpus export.** Block merge/split,
  verse↔translation links, `canonical_id`, footnote linking, re-import
  reconciliation, `POST /export`.

Each phase is independently useful and testable.

---

## 11. Testing approach

- **Layout inference:** unit tests on the Kālikāpurāṇa pages — assert 2-column
  detection on intro pages, 1-column on index pages, correct reading order, and
  **per-column** footnote-marker↔reference matching (page 1 has two independent
  `1..5` runs, one per column — the key regression case).
- **Reconciliation:** re-import a perturbed copy (shuffled block order, nudged
  boxes) and assert ids are preserved by IoU matching.
- **Export:** golden-file test — annotate a known verse and assert the generated
  `.md` matches the README format byte-for-byte on frontmatter keys.
- **Viewer:** manual QC against the scan (the tool is itself the QC surface).

---

## 12. Open questions

1. Footnote/`references` → corpus unit mapping (§7).
2. `book_version` slug convention for editions lacking a clean citation.
3. Whether `corrected_text` OCR fixes should also be surfaced back into a
   separate corrected-OCR export (not just corpus).
4. Multi-book index/navigation screen (probably Phase 2+).
5. Whether to actually wire `document_annotation` in as the optional weak
   linkage signal (§6a), or skip it entirely for Phase 1 — its ~50% accuracy,
   8-page cap, and phrase→block back-match cost may not beat pure geometry.

## Resolved (was open)

- **Footnote linkage source of truth** → reconstructed in-pipeline from
  geometry + content, scoped per column; `document_annotation` demoted to
  optional hint (§6a). *(2026-08-06)*
- **Block confidence** → enable on every OCR run; drives review flagging in
  §5/§7; stored in `blocks.json` (§4). *(2026-08-06)*
