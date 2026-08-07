# Where books live

**Decision (2026-08-07).** Everything stays in this repo. Real books and test
samples live in separate directories with separate manifests.

## Layout

```
pagesageapp/
├── ocrapp/                      code
├── corpus/                      hand-authored corpus files
├── docs/
│
├── fixtures/                    TEST SAMPLES — small, always committed
│   └── kalika-13pp/
│       ├── source.pdf
│       ├── pages/               OCR input
│       └── annotations.json     hand-labelled ground truth (B13)
│
├── books/                       REAL BOOKS
│   ├── kalikapurana/
│   │   ├── source.pdf           ← git-lfs
│   │   ├── pages/               OCR input
│   │   ├── annotations.json     the labelling work
│   │   ├── _scan/               ← gitignored, regenerable from the PDF
│   │   └── blocks.json          ← gitignored, regenerable
│   └── <next-book>/             same shape
│
├── fixtures.yaml                manifest — test samples only
└── ocrapp/books.yaml            manifest — real books only
```

## Two manifests, not one

This is the separation. Tests read `fixtures.yaml`; the editor and the batch
classifier read `books.yaml`. A test run therefore *cannot* touch a real book's
`annotations.json`, and a stray classifier run cannot corrupt ground truth.

Verified: both manifests load and resolve, with no slug overlap between them.
No code change is needed — `load_books(manifest, data_root)` already takes the
manifest path as an argument, and `PAGESAGE_BOOKS` selects it at runtime.

```bash
uvicorn ocrapp.server:app --port 8137                      # real books (default)
PAGESAGE_BOOKS=fixtures.yaml uvicorn ocrapp.server:app     # test samples
```

## What is committed

| Artifact | Committed | Size per 1000-page book |
|---|---|---|
| `source.pdf` | ✅ **git-lfs** | ~25 MB, written once |
| `pages/**` (OCR input) | ✅ normal git | **~19 MB** (~13 MB if `.md` files are dropped) |
| `annotations.json` | ✅ normal git | ~2 MB |
| `_scan/**` | ❌ gitignored | (~250 MB, regenerable) |
| `blocks.json` | ❌ gitignored | (~14 MB, regenerable) |

**`pages/` is text, not images.** Per page on the 13-page fixture, measured in
real bytes:

| File | Per page | Read by the app? |
|---|---|---|
| `page-metadata.json` | 13.3 KB | ✅ the only file Phase 1 parses |
| `markdown.md` | ~5.5 KB | ❌ never read |
| `header.md` | ~0.4 KB | ❌ never read |
| `img-0.jpeg` | — | extracted figures only; 1 across all 13 pages, 4.6 KB |

Total **19.4 KB/page**. There are no page images here — the 252 KB/page scans
live in `_scan/`, which is gitignored and re-rendered from the PDF by
`POST /api/books/<slug>/import`.

⚠️ Earlier drafts of this file said ~27 KB/page, taken from `du`. That rounds
every file up to a 4 KB block, and with three small files per page it overstates
the total by ~40%. Use real byte counts when sizing this.

**Worth considering: don't commit `markdown.md` / `header.md`.** They are
Mistral's own rendering of the same content Phase 1 reads out of
`page-metadata.json`, and no code path touches them — dropping them cuts
`pages/` by ~30%. They are trivially re-exportable from the OCR run. Keep them
only if you want the raw provider output preserved verbatim.

**A PDF is a fixed cost — OCR output is not.** The PDF is written once and never
revised. But git keeps every version of everything forever, so **re-OCRing a
book stores the new `pages/**` alongside the old copy, permanently** (~19 MB per
re-run of a 1000-page book). That is the cost to watch. Re-OCR runs should be
occasional and deliberate.

Also: `.DS_Store` files turn up inside `pages/` (macOS writes them on directory
browse) and are 8 KB each. `.gitignore` already covers them — confirm they never
get force-added.

## Why git-lfs for the PDFs

GitHub **rejects any single file over 100 MB** and warns above 1 GB per repo. A
large scanned volume can exceed 100 MB on its own. LFS keeps the bytes out of
git history, so cloning the code doesn't pull down every book's PDF.

```bash
git lfs install
git lfs track "books/**/*.pdf"
git add .gitattributes
```

Track PDFs under `books/` only — fixture PDFs are small and fine in normal git.

## `annotations.json` is the irreplaceable file

OCR output can be re-exported from the PDF. Scans can be re-rendered. Hours of
human labelling cannot be recovered. It must stay committed and must never be
added to `.gitignore` — it sits in the same directory as `_scan/` and
`blocks.json`, which *are* ignored, so the mistake is an easy one to make.
`ocrapp/tests/test_gitignore.py` guards this.

## Test samples vs. real books

Directory *and* manifest, so the two never mix. `status: fixture | published` in
`books.yaml` remains a separate axis — it controls **publication to the static
site**, not test-vs-real. A real book that isn't ready to publish is a real book
with `status: fixture`.

## When to revisit

- **Repo approaches ~1 GB of non-LFS content** — move `pages/**` to LFS too.
- **Two people annotate the same book** — `annotations.json` is last-write-wins
  today; fine for one editor, wrong for two.
- **A book's scans are wanted offline** — they are gitignored by design; re-render
  with `POST /api/books/<slug>/import`.
