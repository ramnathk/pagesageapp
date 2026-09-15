# Mistral OCR run settings (manual / web-UI workflow)

How to OCR a book **outside this repo** (Mistral web UI, Le Chat, or a one-off
API call) and drop the output in so `ocrapp` can read it. The app **never calls
the Mistral API** — it only reads files you provide. OCR happens once, by hand;
the app treats the result as immutable input.

Verified against the two runs already in this repo
(`books/kalikapurana-noconf/` = wrong settings, `books/kalikapurana/` = right
settings).

**Programmatic path:** `scripts/ocr_pdf.py` runs these exact settings through
the Mistral Python SDK instead of the web UI — splits PDFs over 50MB, batches
sequentially, writes `books/<slug>/` in this shape directly. It confirms
`confidence_scores_granularity="block"` is a real, SDK-validated enum value
(§1's note above), and its output is reshaped from the SDK's snake_case
response into the camelCase below. `ocrapp/` itself still never calls the API.

---

## 1. Required settings

| Setting | Value | Why it matters here |
|---|---|---|
| **Model** | `mistral-ocr-latest` (OCR 4 / `mistral-ocr-4-0` or newer) | Block extraction + per-block confidence need OCR 4. Older models return no `blocks` array at all. |
| **Blocks / layout** | **ON** (`include_blocks: true`) | **Non-negotiable.** This produces the per-block `type` + bounding boxes that the entire viewer is built on. Without it you get flat Markdown and nothing works. |
| **Confidence granularity** | **Block** (`confidence_scores_granularity`) | Populates `confidenceScores` per block. Drives low-confidence review flagging (threshold `< 0.85`). Our first run omitted this and every score came back `null`. |
| **Table format** | `markdown` | The frontend parses pipe tables. `html` would need a different renderer. |
| **Extract images** | **ON** (`include_image_base64: true`) | Writes `img-N.jpeg` beside each page (e.g. the plate on page 13). Without it, `image` blocks reference files that don't exist. |
| **Extract header / footer** | **ON** (`extract_header`, `extract_footer`) | Writes `header.md` per page — the running head (`Kālikāpurāṇa` / `ii`) and printed page number. That printed number is how you map OCR page N to the book's own pagination. Cheap and useful; keep it on. |
| **Pages** | all | Don't page-limit. |
| **Document annotation** | **OFF** — skip it | Evaluated and rejected as ground truth (spec §6a): it ignores geometry, mis-attributes columns to pages, returns body phrases instead of block ids, and is capped at 8 pages. Footnote linking is reconstructed from bounding boxes instead. Costs an extra LLM pass for something the app doesn't depend on. |

> **Note on `confidence_scores_granularity`:** third-party write-ups list only
> `word` and `page`. A **block** granularity does exist and is what we used —
> our own output carries per-block `confidenceScores` with an empty
> `wordConfidenceScores: []`. If the UI only offers word/page, pick the option
> that yields per-block scores; verify with the checklist in §4 before
> committing a large run.

### 1a. Upgrading to OCR 4 — check these before a large run

OCR 4 (June 2026) adds pixel-space bounding boxes, typed block labels, and
selectable confidence granularity. Two things to confirm rather than assume:

1. **Per-block confidence may not survive the upgrade.** The public API
   documents granularity as **word or page**; our per-block scores may be an
   aggregate that OCR 4 exposes differently. Run the §4 checklist on a single
   page first — if `with confidence` comes back 0, the low-confidence review
   mechanism is dead and the run is not worth continuing.
2. **No web UI is documented for OCR 4** (Studio API, SageMaker, Foundry,
   self-host container). Since this whole workflow is manual-run-by-hand,
   confirm the UI actually offers it before planning around it.

Also spot-check **avagraha (ऽ)** on a page you know contains it. No published
benchmark isolates it, so we have no prior either way.

### 1b. Errors to expect in Sanskrit output, regardless of settings

These are engine-independent — documented across three independent 2025–2026
papers (see [`docs/sanskrit-ocr-model-choice.md`](sanskrit-ocr-model-choice.md)).
Budget human review for them; no vendor setting fixes them.

- **Vedic accents (udātta/anudātta)** — roughly 1 in 3 accent marks wrong even
  from Sanskrit-fine-tuned models. If a book carries them, expect hand correction.
- **Footnote markers over Devanāgarī** — dropped, or misread as an ascending
  mātrā. This is why footnote linking is reconstructed from geometry (spec §6a)
  rather than trusted from OCR.
- **Anusvāra / visarga omission** — endemic across engines.
- **Character confusions to grep for during review:** ba↔va, gha↔dha, ma↔bha,
  da↔dha, ta↔Ta (भ/म, य/प, स/म, व/ब, घ/ध).

## 2. Where to put the output

Unpack the export into `books/<slug>/`, beside the source PDF:

```
books/<slug>/
  source.pdf                         # REQUIRED — the scan pane renders from this
  markdown.md                        # whole-document markdown (informational)
  pages/
    page-1/
      page-metadata.json             # REQUIRED — blocks + geometry + confidence
      markdown.md
      header.md                      # if extract_header was on
      img-0.jpeg                     # if the page has figures
    page-2/…
```

Page directories are `page-N`, **1-based, not zero-padded** (`page-1`, …,
`page-13`). Then register the book in `ocrapp/books.yaml` — the slug names the
directory, so no paths are needed:

```yaml
books:
  - slug: <your-slug>
    title: "…"
```

The source PDF must be present too — the app renders its own page scans from it
with `pdftoppm` (into `books/<slug>/_scan/`). Mistral's own page images are not
used for the scan pane.

## 3. What `page-metadata.json` must contain

The app reads exactly these fields. If your export's shape differs, the ingest
code needs adjusting rather than the OCR re-run.

```json
{
  "index": 0,
  "dimensions": { "dpi": 121, "height": 1019, "width": 788 },
  "confidenceScores": {
    "wordConfidenceScores": [],
    "averagePageConfidenceScore": 0.9606,
    "minimumPageConfidenceScore": 0.1642
  },
  "blocks": [
    {
      "topLeftX": 170, "topLeftY": 120,
      "bottomRightX": 271, "bottomRightY": 143,
      "content": "# INTRODUCTION",
      "type": "title",
      "confidenceScores": {
        "averageContentConfidenceScore": 0.9962,
        "minimumContentConfidenceScore": 0.9924,
        "blockTypeConfidenceScore": 0.9972
      }
    }
  ]
}
```

Load-bearing keys: `dimensions.width` / `dimensions.height` (bounding boxes are
in this pixel space, so overlay geometry breaks without them), the four
`topLeft*`/`bottomRight*` corners, `content`, `type`, and
`confidenceScores.averageContentConfidenceScore`.

Block `type` values seen so far: `title`, `text`, `references`, `table`,
`image`, `header`. The viewer colour-codes these; an unknown type still renders,
just in a default colour.

## 4. Verify a fresh run before trusting it

```bash
python3 -c "
import json,statistics,sys
p='books/<slug>/pages/page-1/page-metadata.json'
d=json.load(open(p))
b=d['blocks']
scored=[x for x in b if (x.get('confidenceScores') or {}).get('averageContentConfidenceScore') is not None]
print('blocks:', len(b))
print('with confidence:', len(scored), '<-- must equal blocks, not 0')
print('dimensions:', d['dimensions'])
print('types:', sorted({x['type'] for x in b}))
v=[x['confidenceScores']['averageContentConfidenceScore'] for x in scored]
if v: print('median %.4f  min %.4f' % (statistics.median(v), min(v)))
"
```

Expect a non-empty `blocks`, `with confidence` equal to `blocks`, real
`dimensions`, and a median around 0.98. **If `with confidence` is 0, the
confidence setting didn't take — fix it and re-run before annotating**, since
low-confidence flagging is the whole review mechanism.

Also sanity-check that page count matches the PDF, and that a page you know has
a figure actually got an `img-*.jpeg`.

## 5. Known-good reference

`books/kalikapurana/` is the reference output: 13
pages, per-block confidence populated throughout, `header.md` per page, page-13
figure extracted. Page 1's garbled `vedodharma-nūlam` footnote scores `0.83` —
a deliberate low-confidence test case. Note that run also contains
`document-annotation.json`, which per §1 is **not** needed going forward.

`books/kalikapurana-noconf/` is the counter-example: same blocks and
geometry, but `confidenceScores: null` everywhere because block confidence was
off. Useful for testing the null-confidence path; not usable for review.
