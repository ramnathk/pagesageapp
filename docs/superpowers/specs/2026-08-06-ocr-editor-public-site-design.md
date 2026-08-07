# OCR Editor + Public Reading Site (Phase 2) — Design

**Status:** ✅ implemented (2026-08-07). Plan:
[`../plans/2026-08-06-ocr-editor-phase2.md`](../plans/2026-08-06-ocr-editor-phase2.md).
Sections corrected against real data during implementation are marked inline —
see §6 (hyphen rejoining) and §10.
**Supersedes for Phase 2:** §7 of `2026-08-06-ocr-annotation-webapp-design.md`
(that section assumed corpus export as the Phase 2 goal; this narrows it)
**Builds on:** Phase 1, shipped — `docs/superpowers/plans/2026-08-06-ocr-viewer-phase1.md`

## 1. Goal

Two capabilities, one data set:

1. **A private editor** (localhost) where the OCR text can be corrected and each
   block labelled with `unit_type`, `language`, and `script`.
2. **A public reading site** (static HTML on a custom domain) rendering that
   corrected text as continuous, reflowed prose for anyone to read.

**Explicit non-goal: corpus export.** Phase 2 produces readable web text, not
`corpus/**/*.md`. The semantic layer that corpus files need — `canonical_id`,
verse↔translation links, block merge/split — is deferred (§7).

**Explicit non-goal: collaboration.** One editor (the repo owner), no accounts,
no multi-user anything.

## 2. Why static publishing

The public reads HTML files; the editor never faces the internet.

```
PRIVATE (localhost)                        PUBLIC (static host)
───────────────────                        ────────────────────
OCR input (immutable)
  pages/**/page-metadata.json
        │
        ▼
  blocks.json          (derived, Phase 1)
        │
        ▼
  annotations.json  ◄── you edit          site/
        │              (uvicorn)            index.html
        │                                   kalikapurana/index.html
        └──────► build_site ──────────────►  img-*.jpeg
                                             style.css
                                                  ▲
                                         git push / upload
```

This was chosen over deploying the FastAPI app with login-gated editing. The
decisive reason: **there is no auth to build.** The editor is unreachable from
outside, so authentication, HTTPS, server hardening, and hosting a copy of the
scans all cease to be problems rather than becoming tasks. The site is free to
host and has no attack surface.

**Accepted tradeoff:** published text updates when `build_site` runs, not the
instant an edit is saved. Publishing is deliberate, so half-corrected text
cannot leak.

## 3. Layers

Phase 1's discipline continues — four layers, each with one owner:

| Layer | File | Owner | Regenerable? |
|---|---|---|---|
| OCR input | `pages/**/page-metadata.json` | Mistral | never edited |
| Block registry | `blocks.json` | app (Phase 1) | yes, from OCR |
| **Annotations** | **`annotations.json`** | **human** | **NO — commit to git** |
| Public site | `site/**` | `build_site` | yes, from the above |

`annotations.json` is the only irreplaceable artifact. It is versioned in git;
everything else can be rebuilt.

## 4. Annotation record

Keyed by Phase 1 block id. Every field optional — an unannotated block renders
exactly as OCR produced it, so the site is readable before any labelling work.

```json
{
  "kalikapurana-p7-002": {
    "text": "पठन्ति स्यात् स हीनायुः…",  // corrected text; null = use OCR content as-is
    "unit_type": "mula",                 // mula|commentary|translation|transcription|reference|null
    "language": "sa",                    // sa|hi|en|null — human-assigned, NEVER auto-detected
    "script": "devanagari",              // pre-filled from Phase 1 detection, editable
    "skip": false,                       // exclude from the public site
    "notes": ""                          // private, never published
  }
}
```

**Vocabulary is deliberately corpus-compatible.** `unit_type` values and
ISO-639 `language` codes match `README.md`'s frontmatter spec exactly, so these
labels carry forward unchanged when the semantic layer is built. Nothing here
needs renaming later.

**Deliberately absent** (all serve corpus export, deferred to §7):
`canonical_id`, `comments_on`, `translated_from`, `translation_status`,
`verse_number_in_book`, `chapter`, `source_page`, `commentator`. Adding them is
purely additive since every field is optional.

**Why `language` is never inferred:** Sanskrit and Hindi share the Devanagari
script, so script detection cannot distinguish them. `script` is detected;
`language` is a human judgment.

### Defaults that eliminate busywork

- **`skip` defaults true for `header` blocks.** Verified against all 13 sample
  pages: every `header` block is a running head or page number (`684`,
  `Kālikāpurāṇa`, `Śloka Index`, `ii`). That is 26 blocks the human never has to
  touch.
- **`script` pre-fills** from Phase 1 detection.
- **`unit_type` pre-fills** from Mistral's block `type` where they correspond
  (`references` → `reference`); otherwise null.

## 5. Editor

The Phase 1 viewer gains a third pane. Selecting a block (in either existing
pane) opens it for editing.

```
┌─ scan + boxes ─┬─ blocks ────────┬─ EDITOR ──────────┐
│                │  [text] p7-002  │ ┌───────────────┐ │
│   ▓▓ ◄─────────┼─ पठन्ति स्यात्…   │ │ पठन्ति स्यात्   │ │ ← editable text
│                │                 │ │ स हीनायुः…     │ │
│   ▓▓           │  [text] p7-003  │ └───────────────┘ │
│                │  मोहाद् वा…      │ type  [mula  ▾]   │
│                │                 │ lang  [sa    ▾]   │
│                │                 │ scrpt [devan.▾]   │
│                │                 │ ☐ skip            │
└────────────────┴─────────────────┴───────────────────┘
```

- **Autosave** on change/blur via `PUT /api/books/{slug}/blocks/{id}`. No save
  button, no unsaved state to lose.
- **Keyboard-first**, since the work is hundreds of blocks: `j`/`k` move between
  blocks, `1`–`5` set `unit_type`, `s` toggles skip, `Enter` focuses the text
  area, `Esc` returns to navigation.
- **Edited blocks are marked**, so raw OCR is visually distinguishable from
  corrected text.
- **Phase 1's low-confidence filter becomes the worklist** — blocks scoring
  `< 0.85` are where OCR errors concentrate, so they get proofread first.

## 6. Public build

`python3 -m ocrapp.build_site` writes a `site/` tree:

```
site/
  index.html            # book list — published books only
  <slug>/
    index.html          # reflowed continuous text
    img-*.jpeg          # extracted figures, copied
  style.css
```

### Reflow rules

- Blocks in Phase 1's `reading_order` (already handles the two-column pages),
  with `skip`ped blocks dropped.
- **Hyphen rejoining across page boundaries.** Verified real: page 1 has
  `"…produced the purāṇa-"` and page 2 has `"saṃhitā out of the materials…"`.
  A trailing hyphen joins to the continuation with the hyphen removed.

  **Corrected during implementation (2026-08-07).** This rule originally read
  "the last block of a page joins to the first block of the next". That is wrong
  on the real data and produces *no join at all*:

  - Page 1's last **three** blocks are `references` — footnotes print below the
    body, so the hyphenated block is not last.
  - Page 2's first **two** blocks are `header`s (`Kālikāpurāṇa`, `ii`), so the
    continuation is not first. `reading_order` also places headers *first*
    within a page, not last.

  The correct rule is: **the last non-skipped `text` unit joins to the next
  non-skipped `text` unit**, evaluated after skip-dropping and reading-order
  sorting. Both sides must be prose — never join across `references`, `table`,
  `title`, or `image` — and the halves must sit on different pages, since within
  a page a line break is already inside one block.

  Header auto-skip (§4) is therefore a **prerequisite** of reflow, not an
  independent convenience: without it a running head sits between the two halves
  of the word.
- `unit_type` → CSS class. `mula` preserves line breaks and gets verse styling;
  `reference` renders small and indented; `translation` gets its own treatment.
- **`table` blocks render as HTML tables**, not raw Markdown pipes. The Śloka
  Index pages are almost entirely tables, so leaving the pipe source in place
  makes roughly a quarter of the fixture unreadable.
- `language` + `script` → `lang="…"` attribute and font selection, so Devanagari
  renders correctly and assistive tech behaves.
- Page-number anchors (`#p684`) permit linking to a printed page.

### What is and is not published

| Published | Not published |
|---|---|
| Corrected text | **The source PDF** |
| **Extracted figures** (`img-*.jpeg`) | **Page scans** (`_scan/*.jpg`) |
| `unit_type`, `language`, `script` | `page-metadata.json`, `blocks.json` |
| `title`, `source_url`, `source_note` | Bounding boxes, confidence scores |
| Page-number anchors | `notes` (private by definition) |

The line is **figures yes, full-page scans no**: figures are small (~4.5 KB) and
are content; scans are 270 KB/page reproductions of the printed page — the
copyright-sensitive part and the bulk of the bandwidth. The PDF is never served;
readers are pointed at the hosted original via `source_url`.

**The builder emits an allowlist** of named fields, so adding a field to the
annotation record cannot leak it to the public site by accident.

### Book metadata (`books.yaml`)

Per-book, not per-block. Phase 1's loader ignores unknown keys, so these were
added without any code change:

```yaml
books:
  - slug: kalikapurana
    ocr_dir: "…withannotations"     # local
    pdf: "sample files/…pdf"        # local only, never published
    title: "Kālikāpurāṇa"           # published
    source_url: "https://archive.org/details/QCML_the-kalika-puran-…publishers-"
    source_note: "Tr. B.N. Śāstrī, ed. Surendra Pratap · Nag Publishers, Delhi"
    status: fixture                 # fixture | published
```

`status: fixture` excludes a book from the public build. The Kālikāpurāṇa sample
is a 13-page extract (Introduction i–vi, Chapter 88 684–686, Śloka Index
735–760) used as a development fixture, so publishing it requires deliberately
flipping to `published`.

Metadata was derived from the PDF itself (`pdfinfo`) and the OCR running heads,
and `source_url` was confirmed to resolve — its trailing `-` is part of the real
archive.org identifier, not a truncation.

## 7. Deferred: the semantic layer

Recorded so it is not rediscovered later. **None of this is Phase 2 work.**

### 7a. Block ≠ unit (the largest deferred item)

OCR blocks do not correspond 1:1 to verses, so corpus export cannot work without
structural editing. Verified on real data:

- **One verse spans several blocks.** Page 7: verse 48's two half-lines are
  blocks 2 and 3, and block 3 also contains the opening of the next verse. The
  printed marker `॥४८॥` sits mid-block.
- **One block contains several verses.** Page 5 block 4 is ten lines of quoted
  verse that should become multiple units.

Resolving this needs **merge and split** (multi-select blocks → one unit; split a
block at a cursor) plus a persistence model for structural edits. Phase 2 keeps
blocks exactly as OCR produced them, which is sufficient for reflowed reading and
insufficient for corpus export.

### 7b. Verse ↔ translation linking

Page 7 is a facing-translation edition: each Sanskrit block is followed by its
English rendering. Recording that relationship (`translated_from`) is deferred.

### 7c. Corpus export

`canonical_id` assignment, `comments_on`, `verse_number_in_book` extraction from
printed markers like `॥४८॥`, and `POST /export` writing README-format
`corpus/**/*.md`. See §8 of the Phase 1 design doc for the intended file format.

### 7d. Footnote marker ↔ text linking

Per-column footnote matching, as analysed in §6a of the Phase 1 design doc
(numbering resets per column, not per page).

### 7e. Re-import id reconciliation

Matching block ids by IoU when a book is re-OCR'd, so annotations survive. Only
matters once annotations exist and are expensive to recreate — which is true from
Phase 2 onward, so this becomes relevant the first time a book is re-OCR'd.

## 8. Server API additions

```
PUT  /api/books/{slug}/blocks/{id}    save annotation (autosave)
GET  /api/books/{slug}/annotations    all annotations for a book
```

Existing Phase 1 routes are unchanged. `GET /pages/{n}` merges annotations into
its response so the editor renders current state in one request.

## 9. Testing

- **Annotation round-trip:** write via `PUT`, read back, confirm persisted to
  `annotations.json` with UTF-8 diacritics intact.
- **Header auto-skip:** all `header` blocks in the sample default to skipped.
- **Hyphen rejoining:** the real page 1→2 `purāṇa-` + `saṃhitā` case joins
  correctly; a non-hyphenated boundary does not.

  **Run this against the real registry, not a hand-built two-block stub.** A
  stub places the two halves adjacent and passes even when the rule is wrong —
  which is exactly how the original "last block → first block" wording survived
  review. On the real page the halves are separated by three `references` blocks
  and two `header`s. Also assert the negative cases: a `references` block ending
  in a hyphen is never joined (citations are full of internal hyphens, e.g.
  `Brahmāṇḍa-P.`), and a skipped block between the halves does not prevent the
  join.
- **Publish allowlist:** built HTML contains no confidence scores, no bounding
  boxes, no `notes`, and no scan references.
- **`status: fixture` exclusion:** a fixture book produces no public page.
- **Reflow order:** two-column page 1 reflows in Phase 1's reading order.

## 10. Open questions

Both resolved during implementation; kept here with their reasoning rather than
deleted, since each was a real fork.

1. **One long page per book vs. one page per printed page.** **Built as one
   scrolling page per book** with `#p<n>` anchors, as leaned toward here. Still
   open for a full-length book (hundreds of pages) rather than a 13-page
   extract; tracked in `docs/ROADMAP.md`.
2. ~~**Typography.** A serif with proper Devanagari coverage; no CDN fonts, since
   the offline-capable, no-external-assets constraint from Phase 1 still holds.~~
   **Resolved (2026-08-07): Noto Serif Devanagari, self-hosted.** A system font
   stack was considered first and rejected — it is a guess about the reader's
   machine, and the installed Devanagari families vary. The font is bundled as
   woff2 under `ocrapp/static/fonts/` and copied into `site/fonts/` by the
   builder; it is *not* linked from the Google Fonts CDN, which would break the
   offline rule and route every reader's IP to a third party.

   Coverage was verified against the corpus rather than assumed: **all 65
   Devanagari and all 58 IAST Latin characters** used in the sample are present,
   zero missing — so one family covers both scripts. Its GSUB carries the full
   shaping set (`akhn`, `half`, `cjct`, `rkrf`, `rphf`, `nukt`, `blwf`), and a
   browser probe confirmed conjuncts (क्ष्म्र्य, ऋद्धिः), reph/rakar, nukta and
   halant all form correctly with no tofu. 202 KB for two weights; SIL OFL, with
   `OFL.txt` shipped alongside as the licence requires.
