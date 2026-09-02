# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Primary — the annotator (one person, the repo owner).** Reads ancient
Sanskrit/Hindi tantric texts (Tantrāloka, Mahānirvāṇa, Kālikāpurāṇa, Netra
Tantra) across multiple printed editions, and is the sole operator of the
private editor. Works in **short-to-medium sessions rather than marathon
grinds** — 15–90 minutes, picked up whenever there's time — so *resumption* and
a visible answer to "what's left" matter as much as per-block throughput. The
job is shifting: today it is labelling blocks from scratch; once batched LLM
classification lands (ROADMAP B12), it becomes **fast review of machine
guesses** — accept/reject at speed, with human edits always distinguishable
from guesses.

**Secondary — the reader of the public site.** Anyone looking for these texts:
scholars, students, practitioners. They arrive from search, not from a shared
link.

## Product Purpose

PageSage turns scanned printed editions of ancient Indic texts into a
**collated reading corpus** — original verses, commentaries, and translations
from several editions, joined on a hand-assigned `canonical_id` so the layers of
one verse sit together.

Two surfaces serve that:

- **The editor** (`ocrapp/`, local FastAPI + vanilla JS): renders a book's
  Mistral OCR output beside the original scan and lets the annotator correct
  text and label each block (`unit_type`, `language`, `script`, `skip`).
- **The public site** (`build_site` → `site/`): a **discoverable scholarly
  resource**. Success is that a person searching for a passage in these texts
  finds this site, can read it correctly, and can cite it — which makes
  permanent URLs, correct attribution, and visible provenance real
  requirements, not nice-to-haves.

Success for the editor is different: a book gets fully and *accurately*
annotated, and the annotator can tell at a glance what still needs a human eye.

## Positioning

The collation itself is the product, and it cannot be scraped from anywhere
else: **`canonical_id` is a human judgment** aligning editions that number their
verses differently, against one declared reference edition per work. A
neighbouring OCR tool can transcribe a scan; it cannot decide that verse 1.21 in
Sharma 1987 is the same verse as Jayaratha's commentary target and Gnoli's
English rendering.

Second: the pipeline **never trusts OCR output for things OCR gets wrong**.
Footnote marker→text links are reconstructed from geometry, not read from the
model. Block confidence drives a human worklist. Language is never
auto-detected without being marked as a guess. Machine inference is always
visibly separable from human judgment.

## Operating Context

- **OCR runs by hand, outside the app** (Mistral web UI); the export is dropped
  into `books/<slug>/pages/page-N/page-metadata.json`. The app never calls the
  Mistral API. Required run settings: `docs/ocr-run-settings.md`.
- **Full books live outside the repo.** Only a 13-page Kālikāpurāṇa fixture is
  committed, plus a confidence-off counter-example (`kalikapurana-noconf`).
  Real books are pointed at via `PAGESAGE_DATA_ROOT` / `PAGESAGE_BOOKS`.
- **Four strictly separated layers:** immutable OCR input → app-owned block
  registry (`blocks.json`, ids `<book>-p<page>-<seq>`) → annotation layer
  (`annotations.json`) → derived output (`site/`, corpus export).
- **Scale reality:** a real volume is ~868–1000 pages and ~18,000 blocks. Any
  affordance that renders one element per page (the old page nav did) is a
  design bug at book scale.
- **Publication is opt-in:** `status: published` in `ocrapp/books.yaml`;
  default `fixture` excludes a book. The site builder emits a **field
  allowlist**, so a new annotation field cannot leak.
- Keyboard-driven annotation is the working mode: `j`/`k` navigate, `1`–`5` set
  `unit_type`, `s` skips, `n`/`N` jump between blocks needing attention.

## Capabilities and Constraints

**Shipped:** scan + bounding-box overlay with two-way hover linking;
low-confidence flagging (per-book cutoffs, defaults 0.85 avg / 0.60 min);
per-block text correction with autosave; `unit_type` ·  `language` · `script` ·
`skip` · private `notes`; script detection from Unicode ranges; footnote
marker→note linking scoped per column; attention-based navigation; multi-book
picker; resizable panes; on-demand `/preview/{slug}/` reading view; static site
build.

**Binding technical constraints (user-confirmed):**
1. **Devanagari and IAST rendering is non-negotiable.** Noto Serif Devanagari,
   self-hosted under `ocrapp/static/fonts/` (SIL OFL), verified to carry every
   Devanagari *and* IAST Latin character plus the shaping tables conjuncts
   need. No CDN — a webfont CDN would also leak reader IPs.
2. **No frontend build step.** Vanilla JS and CSS, no bundler, no npm. Icons
   are Lucide SVGs inlined as CSS custom-property data-URI masks precisely to
   keep this true.
3. **Cloudflare Pages is the hosting target** for the public site — static
   assets with a Worker serving ~10 KB page slices. There is no Python server
   in production, so anything the public site needs must be precomputed at
   build time or reachable from a Worker.

**Explicitly not a constraint:** offline capability was considered and *not*
made binding. The editor happens to run locally, but future work need not
preserve offline operation for its own sake.

**Terminology that must stay consistent** (it is corpus-compatible, matching
`README.md` frontmatter): `unit_type` ∈ `mula` · `commentary` · `translation` ·
`transcription` · `reference`; `language` ∈ `sa` · `hi` · `en`; `script` ∈
`devanagari` · `iast-latin`; `canonical_id` as `chapter.verse` with optional
letter suffix.

**Undecided product facts:**
- Whether five `unit_type` values are the right vocabulary (ROADMAP B4).
- Whether the site should stay one scrolling page per book or split per page —
  unresolved until a full-length volume exists.
- Corpus export (Phase 3) shape: block merge/split, verse↔translation links,
  `canonical_id` assignment UI.

## Brand Commitments

Name: **PageSage**. Typeface: Noto Serif Devanagari (self-hosted). No logo, no
established brand voice — undecided rather than constrained.

## Evidence on Hand

- **Real OCR data:** `books/kalikapurana/` — 13-page extract (Introduction
  i–vi, Chapter 88 pp. 684–686, Śloka Index pp. 735–760), 261 blocks, real
  confidence scores (median ~0.986, avg p5 0.863). Plus
  `books/kalikapurana-noconf/` — the identical extract OCR'd without
  confidence, kept as the side-by-side that shows what the scores buy.
- **Measured findings** (all in `docs/ROADMAP.md`, not to be re-derived): width
  heuristic for verse detection tops out at 80% precision; footnote linking
  yields 20 linked / 4 orphan markers / 7 uncited notes on the fixture;
  footnote numbering resets per *column*, not per page; batched LLM
  classification costs ~$3 for a 1000-page book.
- **Corpus samples:** `corpus/tantraloka/` — real `_work.md`, `mula`,
  `commentary`, and `translation` files showing the target export format.
- **`docs/sanskrit-ocr-model-choice.md`** — chrF++ scores for Mistral / Claude /
  Gemini on printed Sanskrit scans.

**Absences future work must not fabricate:** there is **no hand-labelled ground
truth set** yet (ROADMAP B13), so no accuracy claim about classification is
available. The Sanskrit-vs-Hindi distinction is **not exercised by any committed
data** — the fixture has 88 Devanagari blocks and zero Hindi. There are no
users besides the owner, no testimonials, no traffic, and the site is not yet
deployed anywhere.

## Product Principles

1. **A guess must never look like a judgment.** Machine-inferred values —
   pre-fills, heuristics, LLM labels — are marked as such and can never
   overwrite a human edit. This is the reason the whole provenance layer exists.
2. **`annotations.json` is the only irreplaceable artifact.** It is hand-made
   and committed. `blocks.json`, `_scan/`, and `site/` are derived, gitignored,
   and disposable. Never blur that line.
3. **OCR input is immutable.** Corrections live in the annotation layer, never
   back in `pages/**`.
4. **Design for a 1000-page book, not the 13-page fixture.** Anything that
   scales with page count linearly in the UI is broken.
5. **Publication is opt-in and allowlisted.** A new field cannot reach the
   public site by being forgotten about.

## Accessibility & Inclusion

Colour is never the only carrier of meaning: block `type` is colour-coded *and*
labelled, and low-confidence blocks get a dashed border alongside the amber
tint. Contrast is checked against WCAG AA (the teal-700 `#0f766e`
inference marker was chosen on that basis). Correct rendering of Devanagari
conjuncts and IAST diacritics is itself an accessibility requirement here — a
mis-shaped conjunct makes the text unreadable to the people this is for.
