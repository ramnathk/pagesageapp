# `scripts/ocr_pdf.py`: programmatic Mistral OCR

**Status:** built and committed (`feat/ocr-pdf-script`, commit `e54212c`).
Written after the fact to record decisions and gotchas that aren't visible
in the code alone — this was a bounded/architectural-ish task, done directly
rather than through a separate plan doc.

## Problem

`docs/ocr-run-settings.md` documents a manual, web-UI-driven OCR workflow.
The user wanted a script: point it at a PDF, get `books/<slug>/pages/...`
output in the shape `ocrapp` already reads, using the same settings —
without touching the web UI, and handling Mistral's 50MB upload limit for
large scans.

## Decisions

- **Location:** `scripts/ocr_pdf.py`, not inside `ocrapp/`. `ocrapp/` is
  documented as never calling the Mistral API; keeping this script outside
  it preserves that invariant for anyone reading `ocrapp/`'s code alone.
- **Splitting:** byte-size-aware, not fixed-page-count. Estimate
  `bytes_per_page` from the whole file, pack pages greedily to ~90% of the
  50MB cap, then re-split (halving) any chunk that still overshoots because
  of non-uniform page weight (e.g. a plate-heavy section). Avoids an O(n²)
  serialize-and-measure-per-page loop.
- **Batching:** sequential over chunks, not Mistral's async batch endpoint.
  One book is a handful of chunks at most — batch API is for scale this
  doesn't have.
- **API key:** `MISTRAL_API_KEY` env var.
- **Output root:** `books/<slug>/`, matching the current (2026-09-01)
  decision in `docs/book-storage.md` — one directory for all books, no
  `PAGESAGE_BOOKS`/`PAGESAGE_DATA_ROOT` split (that's an older, superseded
  design CLAUDE.md still describes).

## The gotcha that mattered: SDK field naming

`docs/ocr-run-settings.md` §3 documents the wire format as **camelCase**
(`topLeftX`, `confidenceScores.averageContentConfidenceScore`) — verified
directly against the committed fixture,
`books/kalikapurana/pages/page-1/page-metadata.json`.

The Python SDK (`mistralai` 2.10.0) is **snake_case with no camelCase
aliases declared** on the relevant pydantic models (`OCRTextBlock`,
`OCRPageObject`, `OCRBlockConfidenceScores`, etc. — confirmed by reading the
generated model source, not assumed). Concretely:

```python
response.model_dump(mode="json", by_alias=True)   # WRONG — silent no-op here
# every key comes back top_left_x, confidence_scores, average_content_confidence_score...
```

`by_alias=True` only re-keys fields that declare a `pydantic.Field(alias=...)`
— none of these do except the `type` discriminator (aliased to itself). Using
it would have produced `page-metadata.json` files `ocrapp` silently fails to
read anything from, and the bug would only surface after a paid, full-book
OCR run.

**Fix:** `to_camel()` in `ocr_pdf.py` — a generic recursive
`snake_case → camelCase` key transform applied to the plain (non-aliased)
`model_dump()`. Verified in `test_ocr_pdf.py` by constructing a real
`OCRTextBlock` instance (not hand-written test data) and asserting the
transformed keys match the fixture's key set exactly.

## Other things confirmed against the SDK/API rather than assumed

- `confidence_scores_granularity="block"` **is** a valid enum value
  (`Literal["word", "page", "block"]` in `ocrrequest.py`) — this resolves
  the "unsettled, third-party docs only mention word/page" open question in
  `docs/ocr-run-settings.md` §1.
- Mistral OCR's real limits: **50MB and 1000 pages** per uploaded document.
- Upload path is `client.files.upload(purpose="ocr")` →
  `client.files.get_signed_url(file_id=...)` → pass the signed URL as a
  `document_url` document, not inline base64.
- `include_image_base64`, `extract_header`, `extract_footer` are all real
  `OCRRequest` fields — the whole intended request shape was constructed
  and validated locally (`OCRRequest(...)`, no API call) before ever
  spending a request on it.
- `ocrapp`'s block-`type` handling (`layout.py`, `footnotes.py`,
  `annotations.py`) does plain string comparison, not an enum/whitelist —
  so the additional block types this SDK version can emit (`aside_text`,
  `caption`, `code`, `equation`, `footer`, `list`, `signature`, beyond the
  `title`/`text`/`references`/`table`/`image`/`header` `docs/ocr-run-settings.md`
  §3 says it has "seen so far") pass through safely.
- An image-only block legitimately has no content confidence score (no
  caption to score) — `verify()`'s pass criterion is "at least one block
  scored," matching `docs/ocr-run-settings.md` §4's actual intent ("if `with
  confidence` is 0, the setting didn't take"), not "every block scored,"
  which would false-fail on any page with a figure.

## What's still unverified

The script has never made a real API call end-to-end. What's checked:
request shape (validated against `OCRRequest` locally), response reshaping
(validated against a real SDK model instance and the fixture), chunking,
and page renumbering. Not checked: an actual OCR run against a real scan.
**Start with `--pages 0-2` on a real book**, inspect the output, before
running a full volume through it.

## Resumability / cost safety

Each chunk's raw API response is cached to `books/<slug>/_raw/chunk-N.json`
before reshaping, and re-running skips chunks whose cache file exists — this
is a paid API; a reshaping bug shouldn't mean re-billing a whole book.
`_raw/` is gitignored (it holds inline base64 images and is cache, not an
artifact anything reads) — added as `**/_raw/` alongside the existing
`**/_scan/` rule in `.gitignore`.
