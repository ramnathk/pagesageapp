# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

PageSage is a personal corpus for reading ancient Sanskrit/Hindi texts (Tantrāloka, Mahānirvāṇa, Kālikāpurāṇa, Netra Tantra, …) with every layer — original verses, commentaries, translations — collated in one place across multiple printed editions. It is currently a **Markdown + YAML data repository with no application code**: you read it directly in Obsidian or on GitHub. See `README.md` for the full authoring convention; the essentials are below.

A second sub-project, an **OCR viewer/editor web app**, lives under `ocrapp/` (Phases 1–2 shipped — see "OCR viewer" below).

## History: this repo pivoted once

This was originally a Node/TypeScript OCR + annotation pipeline app (SvelteKit-ish, vitest, ESLint, Google Document AI). Commit `70f4048` (`feat: pivot to collated text corpus`) removed all of that in favor of the Markdown corpus model — the old app, its `CLAUDE.md`, and its tooling are preserved on the **`archive/ocr-pipeline`** branch. `.gitignore` still contains leftover Node/SvelteKit entries from that era; ignore them unless reviving that branch's work.

## The corpus data model (`corpus/`)

Every verse/passage is **one small Markdown file with YAML frontmatter**, grouped by work under `corpus/<work>/`. The join key across editions and languages is a hand-assigned **`canonical_id`** (`chapter.verse`, e.g. `1.21`; split verses get a letter suffix `1.21a`). Two editions of the same verse share the same `canonical_id`, which is how everything gets pulled together later.

- **`unit_type`**: `mula` (root verse) · `commentary` (anchored via `comments_on`, always a list, even for one verse) · `translation` (a standalone translation from a different book than its source verse; a *machine* translation instead lives inline as a blockquote inside the `mula` file).
- **Filename convention**: `<canonical_id>--<unit_type>--<book_version>.md`, e.g. `1.21--commentary--jayaratha.md`.
- **`canonical_id` follows one reference edition** per work (declared in that work's `_work.md`); other editions map onto it and record their own numbering in `verse_number_in_book`.
- Full frontmatter field list and worked examples: `README.md`, and real files under `corpus/tantraloka/` (`_work.md`, `1.21--mula--sharma-1987.md`, `1.21--commentary--jayaratha.md`, `1.21--translation--gnoli-en.md`).

`corpus/SOURCES.md` tracks candidate/in-progress editions per work with a layer-coverage table (`sa-mula`, `sa-comm`, `en-trans`, etc.) and a capture-status flag (🔵 candidate → 🟡 sourced → 🟢 capturing → ✅ captured). Check it before starting a new capture pass to see what's already sourced.

Source scans live in `books/<slug>/source.pdf` once a book is set up; `sample
files/` is the staging area for PDFs that haven't been OCR'd yet.

**Full books live outside this repo** — only the 13-page Kālikāpurāṇa fixture is committed, so `pytest` works on a fresh clone. Point the app at a books directory with `PAGESAGE_DATA_ROOT` and `PAGESAGE_BOOKS`; see [`docs/book-storage.md`](docs/book-storage.md) for the layout and why `annotations.json` still needs its own git repo.

## OCR viewer/editor (`ocrapp/`) — Phases 1–2 shipped

**Status and what's left: `docs/ROADMAP.md`** — the single status view; check it first. Design docs: `docs/superpowers/specs/` (overall + Phase 2), plans: `docs/superpowers/plans/`. **OCR is run manually** (Mistral web UI) and the output dropped into the repo — the app never calls the Mistral API. Required OCR settings, expected folder/JSON shape, and a verification checklist: `docs/ocr-run-settings.md`. Usage guide: `ocrapp/README.md`.

**Purpose:** books are run through Mistral OCR (per-page `page-metadata.json`: blocks with bounding boxes, semantic `type` — `title`/`text`/`references`/`table`/`image`/`header` — and Markdown content). This app renders that output side-by-side with the original scan and, in later phases, lets you annotate blocks (`unit_type`, `language`, `canonical_id`, …) for corpus export — turning OCR output directly into `corpus/**/*.md` instead of hand-authoring it.

**Architecture:** four layers, kept strictly separate — OCR input (immutable, never edited) → an app-owned block registry (`blocks.json`, stable ids minted as `<book>-p<page>-<seq>`) → an annotation layer (`annotations.json`) → derived output (`site/`, and corpus export in Phase 3). A FastAPI server (`ocrapp/server.py`) serves page JSON and scan images to a no-build vanilla-JS frontend (`ocrapp/static/`). Book sources are declared in `ocrapp/books.yaml`.

**`annotations.json` is the only irreplaceable artifact** — it is hand-made and **committed to git**. `blocks.json`, `_scan/`, and `site/` are all derived and gitignored; never add `annotations.json` to that list (`ocrapp/tests/test_gitignore.py` guards this).

**Publication is opt-in:** a book needs `status: published` in `books.yaml` to reach the public site; the default `fixture` excludes it. The builder emits a **field allowlist**, so a new annotation field cannot leak.

**Key design decisions already made** (see spec §4, §6, §6a for full reasoning):
- Mistral does **not** link footnote markers to their footnote text, and does not assign block ids — both are reconstructed in this pipeline from geometry, not trusted from OCR output.
- Footnote-marker numbering resets **per column**, not per page, on multi-column pages (verified against real data — physical page 1 of the Kālikāpurāṇa sample has two independent `1..5` footnote runs, one per column).
- Mistral's `document_annotation` (custom-schema LLM pass) was evaluated as a footnote-linking source and rejected as ground truth — it ignores geometry (mis-attributes columns to pages) and returns body phrases rather than block ids. It's at most an optional weak hint, never a dependency.
- OCR block **confidence** should be enabled on every run; scores drive low-confidence flagging for human review (median ~0.986; garbled transcriptions reliably score < 0.85, and are usually genuine print degradation rather than hallucination).
- Script (`devanagari` vs `iast-latin`) is detected per block from Unicode ranges; **language** (Sanskrit vs Hindi, both Devanagari) is never auto-detected — it's a human annotation field, since the two scripts don't distinguish the languages.

**Commands:**
```bash
python3 -m pip install -r ocrapp/requirements.txt   # setup (also needs pdftoppm)
python3 -m pytest ocrapp -v                          # run all tests
python3 -m pytest ocrapp/tests/test_layout.py -v     # run one test file
uvicorn ocrapp.server:app --reload --port 8000       # run the editor
python3 -m ocrapp.build_site                         # generate site/
```

## Working conventions in this repo

- Design docs and implementation plans live under `docs/superpowers/specs/` and `docs/superpowers/plans/`, named `YYYY-MM-DD-<topic>-{design,plan}.md` (superpowers `brainstorming`/`writing-plans` skill convention). Check there before starting new feature work — a spec or plan may already exist.
- `.claude/settings.json` (committed) declares the plugins/marketplaces this project's workflow depends on (`superpowers`, `frontend-design`, `skill-creator`, `github`, `claude-md-management`); personal cross-project preferences stay in the user's own `~/.claude/settings.json`.
