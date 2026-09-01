# PageSage OCR Viewer + Editor

Local web app that renders a book's Mistral OCR output side-by-side with the
original scan: scan + bounding-box overlay on the left, OCR blocks in reading
order on the right, with two-way hover-linking, copyable block ids, and
low-confidence flagging. A third pane lets you **correct the text and label
each block**, and `build_site` turns the result into a **public static reading
site**.

The app never calls the Mistral API; OCR is run by hand and the output dropped
into the repo. Corpus export (`canonical_id`, verse↔translation links, block
merge/split) is Phase 3 — see [`docs/ROADMAP.md`](../docs/ROADMAP.md).

## Setup

```bash
python3 -m pip install -r ocrapp/requirements.txt
```

Also needs `pdftoppm` (poppler) on `PATH` — `brew install poppler` on macOS.

## Feeding it a book

Three things have to line up: the **source PDF**, the **OCR output folder**, and
an entry in **`books.yaml`** tying them together.

### 1. OCR the PDF (manually, outside this repo)

Run the PDF through Mistral OCR (web UI / Le Chat / a one-off API call). The
settings are not optional — block extraction and **block-granularity
confidence** must both be on, or the viewer has nothing to draw and nothing to
flag.

**→ Full settings table, required JSON fields, and a verification snippet:
[`docs/ocr-run-settings.md`](../docs/ocr-run-settings.md).** Read it before a
large run; a run with confidence off has to be redone.

### 2. Drop the output in

Unpack the export into `books/<slug>/`, beside the source PDF:

```
books/<slug>/
  source.pdf                  # the scan pane is rendered from this
  pages/
    page-1/
      page-metadata.json      # REQUIRED — blocks, geometry, confidence
      img-0.jpeg              # only if the page has figures
    page-2/
    …
```

- Page directories are **`page-N`, 1-based and not zero-padded** (`page-1` …
  `page-13`).
- **`page-metadata.json` is the only file the viewer reads.** `markdown.md`,
  `header.md`, and `document-annotation.json` may be present; Phase 1 ignores
  them. A page missing `header.md` is fine.
- Figures are served straight from the page directory, so keep `img-*.jpeg`
  beside their `page-metadata.json`.

Required keys inside `page-metadata.json`: `dimensions.width` /
`dimensions.height` (the pixel space the boxes live in), and per block
`topLeftX`/`topLeftY`/`bottomRightX`/`bottomRightY`, `content`, `type`, and
`confidenceScores.averageContentConfidenceScore`. Blocks with a null confidence
still render — they just never get flagged for review.

### 3. Keep the source PDF

The scan pane is rendered from the PDF with `pdftoppm`, **not** from Mistral's
page images. Page 1 of the PDF must be page 1 of the OCR run, or the two panes
drift out of register — OCR the whole file, don't page-limit it.

### 4. Register it in `books.yaml`

The slug names the directory, so the manifest carries metadata, not paths:

```yaml
books:
  - slug: kalikapurana                     # url-safe; names books/<slug>/
    title: "Kālikāpurāṇa"                  # published
    source_url: "https://archive.org/…"    # published as attribution
    source_note: "Tr. B.N. Śāstrī · Nag Publishers"   # published
    status: fixture                        # fixture | published
```

`ocr_dir` and `pdf` default to `books/<slug>/` and `books/<slug>/source.pdf`.
Both remain settable for a book that has to live somewhere else; paths are
relative to the data root (the repo root by default).

The `slug` is baked into every block id (`kalikapurana-p1-000`), so changing it
later renames every id *and* means moving the directory. Pick it once.

`status` defaults to **`fixture`**, which excludes the book from the public
build — publication is opt-in, so a half-corrected book can't leak by
forgetting a field.

## Run

```bash
uvicorn ocrapp.server:app --reload --port 8000
```

Open <http://localhost:8000>. The app auto-imports the **first** book in the
manifest and renders it. Import is idempotent and safe to re-run.

Override paths with `PAGESAGE_DATA_ROOT` (default `.`) and `PAGESAGE_BOOKS`
(default `ocrapp/books.yaml`).

### What import writes

Both are **derived artifacts**, written inside the OCR folder and gitignored;
delete them any time and re-import to rebuild:

| Path | Contents |
|---|---|
| `<ocr_dir>/_scan/page-NN.jpg` | Page scans rendered from the PDF at 150 dpi |
| `<ocr_dir>/blocks.json` | Block registry — ids, boxes, reading order, script, confidence |

The OCR input under `pages/**` is **never modified.** If you re-OCR a book,
delete `blocks.json` so ids are re-minted from the new output.

## Reading the UI

- **Colour** encodes block `type` (see the legend in the toolbar).
- **Hover** a box or a text block to highlight its counterpart; **click** to
  scroll to it. Click the monospace id chip to copy the block id.
- **Amber / dashed** marks low confidence (`< 0.85`) — likely print degradation
  worth a human look. "low-confidence only" dims everything else.
- Block ids are `<slug>-p<page>-<seq>`, where `seq` is the block's index in that
  page's `page-metadata.json`. Stable as long as the OCR output is.

## Editing

Click any block (in either pane) to open the editor. Changes **autosave** — no
save button.

| Field | Notes |
|---|---|
| `text` | Corrected text. Empty = use the OCR content as-is. |
| `unit_type` | `mula` · `commentary` · `translation` · `transcription` · `reference` |
| `language` | `sa` · `hi` · `en` — **never auto-detected** (Devanagari carries both Sanskrit and Hindi) |
| `script` | Pre-filled from detection; editable |
| `skip` | Exclude from the public site |
| `notes` | Private — never published |

Keyboard: `j`/`k` move · `1`–`5` set `unit_type` · `s` toggles skip · `Enter`
focuses the text area · `Esc` steps back out.

`header` blocks **auto-skip** — every one in the sample is a running head or
page number. The "low-confidence only" filter doubles as a proofreading
worklist.

### `annotations.json` is the one file you cannot regenerate

It lives beside `blocks.json` in the OCR dir, and unlike `blocks.json` and
`_scan/` it is **committed to git**. Everything else is derived and disposable.
Never add it to `.gitignore` (there's a test guarding exactly this).

## Publishing

```bash
python3 -m ocrapp.build_site        # writes site/
```

`site/` is generated and gitignored. Only books with `status: published` get a
page, so the bundled fixture produces an empty index until you opt it in.

| Published | Not published |
|---|---|
| Corrected text, `unit_type`, `language`, `script` | The source PDF, page scans |
| Extracted figures | `page-metadata.json`, `blocks.json` |
| `title`, `source_url`, `source_note` | Bounding boxes, confidence scores, `notes` |

The builder emits a **field allowlist**, so adding a field to the annotation
record cannot leak it to the public site by accident.

Typography is **Noto Serif Devanagari**, self-hosted under `static/fonts/`
(SIL OFL, licence ships with it). It's verified against the corpus — every
Devanagari *and* IAST Latin character present, with the shaping tables
conjuncts need. No CDN: the site works offline and doesn't leak reader IPs.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/books` | List manifest slugs |
| `POST /api/books/{slug}/import` | Render scans + build `blocks.json` (idempotent) |
| `GET /api/books/{slug}/pages/{n}` | Page JSON — geometry + blocks (`409` if not imported) |
| `GET /api/books/{slug}/scan/{n}` | Rendered page scan (JPEG) |
| `GET /api/books/{slug}/img/{n}/{name}` | An OCR-extracted figure |
| `GET /api/books/{slug}/annotations` | All annotations for a book |
| `PUT /api/books/{slug}/blocks/{id}` | Save one annotation (autosave; merges) |

## Test

```bash
python3 -m pytest ocrapp -v
```

Tests run against the real `books/kalikapurana/` sample, so that book and its PDF
must be present.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `409 not imported` | `POST /import` first, or let the frontend do it on load |
| Scan pane blank, boxes fine | `pdftoppm` missing, or the PDF path in `books.yaml` is wrong |
| No amber flags anywhere | OCR ran without block confidence — check `page-metadata.json` for `confidenceScores: null`, then re-OCR (see §1 of the settings doc) |
| Boxes misaligned with the scan | OCR run and PDF are different page ranges, or `dimensions` is missing/wrong |
| Figures show as broken images | `include_image_base64` was off, so no `img-*.jpeg` was exported |
| Edits don't stick | Check the browser console for a failed `PUT`; confirm the OCR dir is writable |
| `build_site` reports "0 book(s)" | Every book is `status: fixture` — that's the default |
