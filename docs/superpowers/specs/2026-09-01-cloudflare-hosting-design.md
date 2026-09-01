# Hosting: Cloudflare Pages + Worker, editing from anywhere

**Status:** proposed
**Date:** 2026-09-01
**Affects:** `.gitignore`, `ocrapp/tests/test_gitignore.py`, a new Astro site,
a new Worker. `ocrapp/build_site.py` gains a JS twin.
**Supersedes:** the "ignored: blocks.json" decision in `.gitignore:78`

## Goal

Read and annotate books from any machine, publish the HTML book, and stay
inside Cloudflare's free tier. Today both editing and publishing require the
local uvicorn server.

## The constraint that shapes everything

Cloudflare has **two** execution contexts with wildly different limits:

| Context | CPU limit | Fits whole-book `reflow()` (~1.2s at 868pp)? |
|---|---|---|
| Worker, per request | **10 ms** | no — off by two orders of magnitude |
| Pages **build** | **20 min** | yes, easily |

Nearly every difficulty in this design comes from conflating the two. Once the
book build is understood as a *build-time* job rather than a request-time one,
the chunking problem disappears entirely.

## Rejected: chunking the book build

Two chunking strategies were considered and dropped.

**Fixed-size chunks with carry-over state.** `reflow()` folds each unit into
*the last prose unit* (`_join_into`), so a hyphenated word spanning a page
boundary needs the running accumulator. Chunking means passing the trailing
dangling unit between chunks — and a dropped hand-off silently un-joins a word,
which is the exact bug the join exists to fix. Verified: building pages in
isolation leaves page 1 ending in a dangling `"purāṇa-"` that never reaches
page 2's `"saṃhitā"`.

**Chunking on chapter boundaries.** Semantically appealing — no word spans a
chapter — but **the data does not mark chapters.** Mistral's `title` type
conflates real chapters with front matter and with speaker attributions inside
verses. In the 13-page fixture, 7 `title` blocks break down as:

```
# CHAPTER EIGHTY NINE        <- a real chapter
# I. PURĀṆA AND UPAPURĀṆA    <- front-matter section
# 2. KĀLIKĀ-PURĀṄA           <- front-matter section
# मार्कण्डेय उवाच—              <- speaker attribution, mid-verse (p9)
# नन्द्युवाच—                   <- speaker attribution, mid-verse (p9)
```

Chunking on `title` would split mid-verse at "Mārkaṇḍeya said—". A reliable
boundary would need a human-annotated chapter field, which does not exist. And
empirically only **one** join fires across the whole fixture (p1→p2), so this
is a rare event to build an annotation layer for.

Both are moot: at build time there is no CPU limit to chunk around.

## Requirements

**R1 — `blocks.json` becomes a committed artifact.** It is fetched, never built
at request time. This reverses `.gitignore:78` and inverts the assertion at
`test_gitignore.py:45`.

*Why the reversal is sound:* since prefills were persisted into it
(`2026-09-01-persisted-prefills-design.md`), `blocks.json` is no longer purely a
function of the OCR input — it is a function of the input **plus the heuristics
at ingest time**. Committing it makes it a versioned record of what the machine
suggested, which is what the `confirmed` entries in `annotations.json` implicitly
refer back to. It moves from "derived, disposable" to "derived, but pinned".

*Cost, stated plainly:* ~5 MB for a 300-page book, ~15 MB for 868 pages, of
tracked data that duplicates text already in `page-metadata.json`.

**R2 — Ingest stays in Python, local, once per book.** OCR is already run
manually and dropped in; `build_registry()` runs in the same pass (1.2s for 868
pages). Nothing about ingest is ported.

*Rejected:* driving ingest as ~868 chunked Worker calls. It works — the work is
per-page pure, `link_page()` is explicitly per-page and footnote numbering
resets per column *within* a page — but it would mean a second implementation of
the footnote/layout geometry, and a half-finished run leaves a partial registry.

**R3 — The Worker does I/O only, never compute.** Two jobs: serve a committed
page slice (~10 KB), and commit `annotations.json` via the GitHub API. Both are
I/O-bound, comfortably inside 10ms CPU. At 100k requests/day the budget is
irrelevant for a single annotator.

**R4 — The book build runs at Pages build time.** Push `blocks.json` +
`annotations.json`; CF Pages builds and deploys. Whole-book sequential
`reflow()`, unchunked, inside the 20-minute window.

**R5 — Only the reflow layer is ported to JS.** Measured surface:

| Ported (~121 lines) | Stays Python (~259 lines) |
|---|---|
| `reflow`, `_join_into`, `render_book`, `build` | `blocks.py`, `footnotes.py`, `layout.py`, `script_detect.py` |

The geometry — footnote column-matching, reading order, script detection — never
crosses over, so there is nothing to drift. The ported half is text
manipulation over an already-built registry.

**R6 — The two reflow implementations must not diverge.** The Python and JS
versions must produce identical unit lists for the fixture. Enforce with a
golden-output test: Python writes `reflow()` output to a fixture JSON, the JS
build asserts byte-equality against it in CI.

**R7 — Builds are deliberate, not per-save.** 500 builds/month (~16/day) is
ample for publishing but would be exhausted by building on every annotation.
Saves go to `annotations.json` via the Worker; publishing is a separate act.

**R8 — No credential in the browser.** The GitHub token lives as a Worker
secret. The Worker needs its own gate (CF Access or a shared-secret header), or
anyone reaching its URL can write to the repo.

## Resulting architecture

```
LOCAL (Python, unchanged)
  mistral OCR output
    └→ build_registry()  ──→ blocks.json   [now committed]

BROWSER + WORKER (I/O only)
  edit page  →  fetch page slice from blocks.json   (~10 KB)
  save       →  Worker → GitHub API → annotations.json commit

CF PAGES BUILD (Astro, 20 min budget)
  blocks.json + annotations.json
    └→ reflow() [JS] → static HTML book → deploy
```

## The local app keeps working — and stays required

Nothing here replaces the local setup. `server.py` makes **no network calls**;
it reads `blocks.json` and `annotations.json` off the filesystem via `ocr_dir`.
CF reads those same files out of the repo. Neither context knows about the
other, so both keep working unchanged.

| | Local | Cloudflare |
|---|---|---|
| Ingest / `build_registry()` | **only here** (R2) | never |
| Editing | uvicorn, direct file writes | Worker → GitHub API |
| Book build | `build_site.py` (Python) | Astro build (ported JS) |
| Offline | yes | no |

Two consequences:

- **Local is not optional.** R2 makes ingest local-only, so onboarding a new
  book always requires the Python setup. It is not legacy tooling to be retired.
- **Local stays the better editor** — saves are file writes with no API round
  trip, token, or rate limit. CF is for reading and light annotation away from
  the desk.

**R9 — `annotations.json` must tolerate two writers.** The same committed file
can now be edited locally and from the browser. Editing locally without pushing,
then annotating via the Worker, means the Worker commits onto a stale base.

Git surfaces this as a conflict rather than losing data, but hand-merging JSON
is unpleasant. Mitigations, in increasing order of effort: have the Worker
refuse to write when its base SHA is not the branch head (a 409 the UI reports,
so a stale write is *rejected* rather than merged); or key annotations per block
in separate files so two edits rarely touch the same one. Undecided; the SHA
check is nearly free and should probably ship with the first Worker.

## Open questions

- **One `blocks.json` per book, or split per page?** Per-page files make a page
  fetch a single object and keep git diffs small when re-ingesting one page;
  one file is simpler and needs no code change. Undecided.
- **Does the Astro build need the scan images?** The editor shows them; the
  published book may not. If not, they stay out of the repo entirely.
- **Where does `site/` live** once CF Pages builds it — still committed, or
  fully ephemeral? R1's logic does not extend to it: `site/` has no annotations
  referring back to it.
