# PageSage OCR Viewer (Phase 1: render-only)

Local web app that renders a book's Mistral OCR output side-by-side with the
original scan: scan + bounding-box overlay on the left, OCR blocks in reading
order on the right, with two-way hover-linking, copyable block ids, and
low-confidence flagging.

**Phase 1 is read-only** — no annotation or corpus export yet. The app never
calls the Mistral API; OCR is run by hand and the output dropped into the repo.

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

Unpack the export anywhere in the repo (the folder name is arbitrary — the app
locates pages by structure, not by name):

```
<any-folder-name>/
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

Paths are relative to the data root (the repo root by default):

```yaml
books:
  - slug: kalikapurana                                        # url-safe; used in block ids
    ocr_dir: "kalika few pgs.pdf.misrtalocr.withannotations"
    pdf: "sample files/kalika few pgs.pdf"
```

The `slug` is baked into every block id (`kalikapurana-p1-000`), so changing it
later renames every id. Pick it once.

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

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/books` | List manifest slugs |
| `POST /api/books/{slug}/import` | Render scans + build `blocks.json` (idempotent) |
| `GET /api/books/{slug}/pages/{n}` | Page JSON — geometry + blocks (`409` if not imported) |
| `GET /api/books/{slug}/scan/{n}` | Rendered page scan (JPEG) |
| `GET /api/books/{slug}/img/{n}/{name}` | An OCR-extracted figure |

## Test

```bash
python3 -m pytest ocrapp -v
```

Tests run against the real `kalika few pgs` sample, so that book and its PDF
must be present.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `409 not imported` | `POST /import` first, or let the frontend do it on load |
| Scan pane blank, boxes fine | `pdftoppm` missing, or the PDF path in `books.yaml` is wrong |
| No amber flags anywhere | OCR ran without block confidence — check `page-metadata.json` for `confidenceScores: null`, then re-OCR (see §1 of the settings doc) |
| Boxes misaligned with the scan | OCR run and PDF are different page ranges, or `dimensions` is missing/wrong |
| Figures show as broken images | `include_image_base64` was off, so no `img-*.jpeg` was exported |
