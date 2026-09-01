# Where books live

**Decision (2026-08-08, supersedes 2026-08-07).** Everything stays in this repo,
and **all books live in one directory under one manifest.** Test samples are
marked with a `test: true` flag, not separated by path.

The earlier draft of this file specified `fixtures/` + `books/` with two
manifests. That layout was never built — no `fixtures/`, no `books/`, no
`fixtures.yaml` ever existed — so this replaces a paper decision, not working
structure. See "Why not two directories" below for what changed and why.

**Built 2026-09-01.** `books/<slug>/` is the real layout: the Kālikāpurāṇa
fixture lives in `books/kalikapurana/`, and `config.py` derives `ocr_dir` and
`pdf` from the slug (both still overridable). The `test: true` flag below is
**still not implemented** — see "Keeping test runs off real books".

## Layout

```
pagesageapp/
├── ocrapp/                      code
├── corpus/                      hand-authored corpus files
├── docs/
│
├── books/                       ALL books — test samples and real alike
│   ├── kalikapurana/            the 13-page fixture extract
│   │   ├── source.pdf           ← git-lfs
│   │   ├── pages/               OCR input
│   │   ├── annotations.json     the labelling work
│   │   ├── _scan/               ← gitignored, regenerable from the PDF
│   │   └── blocks.json          ← gitignored, regenerable
│   │
│   ├── kalikapurana-noconf/     same scan OCR'd with confidence OFF;
│   │   └── pages/               kept as a null-confidence test case
│   │
│   └── <next-book>/             same shape
│
└── ocrapp/books.yaml            the one manifest
```

Every book has the same directory shape. Nothing about a book's path tells you
whether it's a test sample — the manifest does.

## Two independent flags

| Field | Values | Controls |
|---|---|---|
| `test` | `true` \| absent | Is this a test sample? Test runs use these and only these. |
| `status` | `fixture` \| `published` | Does this reach the public static site? Defaults to `fixture` — publication is opt-in. |

They are **orthogonal on purpose**. Collapsing them into one field would mean a
test sample could never be published, and B13's hand-labelled ground truth is
exactly the kind of book you might want publicly visible as a worked example.

```yaml
books:
  - slug: kalika-13pp
    test: true            # test suite reads this
    status: fixture       # not published

  - slug: kalikapurana
    status: published     # real book, public

  - slug: netra-tantra
    status: fixture       # real book, not ready to publish
```

A real book that isn't ready to publish is a real book with `status: fixture` —
it is *not* a test sample, and no test will touch it.

## Keeping test runs off real books

The old layout enforced this with a directory boundary and a second manifest.
With one manifest, the filter moves into the test fixtures — tests select
`test: true` books and never see the others:

```python
# ocrapp/conftest.py
books = [b for b in load_books(MANIFEST, root) if b.test]
```

⚠️ **Not implemented.** `Book` still has no `test` field, `load_books` doesn't
read one, and `conftest.py` has no such filter — tests resolve the fixture book
through `FIXTURE_DIR` in `ocrapp/tests/conftest.py`. With one book in the
manifest this costs nothing; it becomes real the first time a second book is
added. Either build it then, or drop this section.

**The safety property is weaker than the old design, and worth being honest
about.** A directory split made it *impossible* for a test to write a real
book's `annotations.json`; a flag makes it merely *unlikely*. The trade is
deliberate: one manifest and one layout, in exchange for a guarantee that rested
on a structure nobody had built. If a test ever does corrupt real annotations,
that judgement was wrong — revisit it then, with the incident as evidence.

```bash
uvicorn ocrapp.server:app --port 8137     # all books
python3 -m pytest ocrapp -v               # test-tagged books only
```

`PAGESAGE_BOOKS` still selects a manifest path, so a genuinely separate manifest
remains possible for one-off runs. It is no longer how test isolation works.

## Why not two directories

The `fixtures/` + `books/` split solved a real problem — test isolation — at a
cost that only became clear once there was a second book to place:

- **Every book needs the same shape anyway.** Two directories meant two copies of
  the same intake instructions, the same `.gitignore` rules, and the same LFS
  patterns, kept in sync by hand.
- **"Test sample" is a property of a book, not a place.** A 13-page extract of a
  real volume is the same kind of artifact as the full volume. Encoding that
  distinction in the path meant moving files to change your mind about it.
- **Two manifests drift.** Any field added to one has to be added to the other,
  and the loader has to keep both working.

One directory, one manifest, one flag. Path stops carrying meaning that metadata
already carries better.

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

`.gitattributes` already ends with a catch-all `*.pdf filter=lfs`, so every
book's PDF is covered wherever it sits — no per-book rule to add, and the
layout can change without touching LFS config. (The path-specific `corpus/…pdf`
lines above it predate that catch-all and are redundant.)

Small fixture PDFs would be fine in normal git, but a single rule that always
applies beats a rule with an exception to remember.

⚠️ **LFS may be blocked on corporate networks.** Fetching a tracked PDF from the
T-Mobile network returns an HTML policy page instead of the file
(`DEV_UPLOAD_DENIED`), which breaks pulls mid-checkout. Work around it with:

```bash
git config lfs.fetchexclude "*"        # pull commits, leave PDFs as pointers
git config --unset lfs.fetchexclude    # undo when off the corporate network
```

PDFs stay as pointer files until fetched from an unrestricted connection. This
also means a `git push` from that network may store pointers without their
objects — verify large pushes from elsewhere.

## `annotations.json` is the irreplaceable file

OCR output can be re-exported from the PDF. Scans can be re-rendered. Hours of
human labelling cannot be recovered. It must stay committed and must never be
added to `.gitignore` — it sits in the same directory as `_scan/` and
`blocks.json`, which *are* ignored, so the mistake is an easy one to make.
`ocrapp/tests/test_gitignore.py` guards this.

This matters more under one directory than it did under two: with test and real
books sharing a path, a careless `books/**` ignore rule reaches everything.

## When to revisit

- **A test run corrupts a real book's `annotations.json`** — the flag-based
  isolation above was too weak; restore a hard boundary.
- **Repo approaches ~1 GB of non-LFS content** — move `pages/**` to LFS too.
- **Two people annotate the same book** — `annotations.json` is last-write-wins
  today; fine for one editor, wrong for two.
- **A book's scans are wanted offline** — they are gitignored by design; re-render
  with `POST /api/books/<slug>/import`.
