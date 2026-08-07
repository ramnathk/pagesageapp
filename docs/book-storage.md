# Where books live

**Decision (2026-08-07).** One code repo; book data lives outside it. Recorded
here because the alternative (a repo per book) is tempting and hard to reverse
once twenty books exist.

## The decision

| | Where | In git? |
|---|---|---|
| Code (`ocrapp/`), corpus, docs | `pagesageapp/` | ✅ this repo |
| The 13-page Kālikāpurāṇa fixture | `pagesageapp/` | ✅ this repo — keeps `pytest` runnable on a fresh clone |
| Full books (OCR input, PDFs, scans) | a separate books directory | ❌ not in this repo |
| `annotations.json` for full books | that same directory | ✅ **in its own small git repo** |

**Do not split into a repo per book.** The code is one application; forking it
per book means N drifting copies of `ocrapp/`, and the evaluation harness (B14)
is specified to run *across* books — a per-book split makes that impossible.

## Why not just commit everything here

Measured from the 13-page fixture:

| Artifact | Per page | Committed? |
|---|---|---|
| `pages/**` (OCR input) | ~27 KB | yes |
| `_scan/**` (rendered scans) | ~252 KB | no — gitignored, derived from the PDF |
| `blocks.json` | ~14 KB | no — gitignored, derived |

So committed cost is ~27 KB/page: **~8 MB** for a 300-page book, **~26 MB** for
1000 pages, and **~264 MB** for twenty 500-page books — before PDFs (~250 MB
more). Git keeps every revision forever, so each re-OCR of a large book adds its
full size again, permanently. `.git` is already 78 MB from the pre-pivot history.

Workable, but it makes cloning the *code* expensive for no benefit, and the bulk
is all regenerable.

## Layout

```
pagesageapp/                  ← this repo
  ocrapp/                     code
  corpus/                     hand-authored corpus files
  kalika few pgs.…/           the 13-page fixture (committed; tests need it)
  ocrapp/books.yaml           manifest — paths resolve against PAGESAGE_DATA_ROOT

~/pagesage-books/             ← separate location, its own git repo
  .gitignore                  ignores pages/**, _scan/, blocks.json, *.pdf
  books.yaml                  manifest for the real books
  kalikapurana-full/
    pages/**                  OCR input      (not committed — re-exportable)
    _scan/                    derived        (not committed)
    blocks.json               derived        (not committed)
    source.pdf                source         (not committed)
    annotations.json          ✅ COMMITTED — the irreplaceable artifact
```

**No code change is needed.** Phase 1 already reads `PAGESAGE_DATA_ROOT`
(default `.`) and `PAGESAGE_BOOKS` (default `ocrapp/books.yaml`):

```bash
PAGESAGE_DATA_ROOT=~/pagesage-books \
PAGESAGE_BOOKS=~/pagesage-books/books.yaml \
  uvicorn ocrapp.server:app --port 8137
```

## The risk this creates, and the mitigation

Moving books out of this repo takes `annotations.json` out of version control —
and that is **the one file in the whole system that cannot be regenerated**. OCR
output can be re-exported from the PDF; scans can be re-rendered; hours of human
labelling cannot be recovered.

**Mitigation: make the books directory its own git repo**, committing only
`annotations.json` and `books.yaml` and ignoring everything bulky. Annotations
are small — a 1000-page book is a couple of MB of JSON — so you get full history
and an offsite backup on exactly the data that needs it, and none of the weight.

`ocrapp/tests/test_gitignore.py` guards this invariant for the in-repo fixture;
apply the same rule in the books repo.

## Test books vs. real books

Not a directory split. `books.yaml` already carries `status: fixture |
published`, which is an attribute of a book, not a location:

- The 13-page extract stays **in this repo** because the test suite depends on
  it — a fresh clone must be able to run `pytest` with no external setup.
- A full book that isn't ready to publish is still `status: fixture`. Same flag,
  different location.

## When to revisit

- **A book exceeds ~2 GB of scans** — consider not keeping `_scan/` at all and
  rendering pages on demand.
- **Multiple people annotate the same book** — `annotations.json` is
  last-write-wins today, which is fine for one editor and wrong for two.
- **Books need to be shared publicly** — the built static site (`site/`) is the
  distribution channel; the books directory is not meant to be published.
