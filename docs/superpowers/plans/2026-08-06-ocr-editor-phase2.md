# OCR Editor + Public Static Site (Phase 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Design:** [`../specs/2026-08-06-ocr-editor-public-site-design.md`](../specs/2026-08-06-ocr-editor-public-site-design.md) — approved. This plan is the *how*; the spec owns the *why*.

**Goal:** (1) A localhost editor where OCR text is corrected and each block labelled with `unit_type`/`language`/`script`, autosaving to `annotations.json`; (2) `python3 -m ocrapp.build_site` producing a static `site/` tree of reflowed, continuous, readable text.

**Architecture:** Two new modules beside Phase 1's — `annotations.py` (load/save/merge the human layer) and `build_site.py` (annotations + registry → static HTML). Two new API routes for autosave. The Phase 1 viewer gains a third pane. `annotations.json` lives inside the book's OCR dir beside `blocks.json` and **is committed to git**.

**Tech Stack:** Unchanged from Phase 1 — Python 3.9+, FastAPI, PyYAML, pytest, vanilla JS. **No new dependencies**; HTML is generated with f-strings, not a template engine.

## Global Constraints

Phase 1's constraints all still hold (UTF-8 `ensure_ascii=False`, OCR input immutable, no CDN assets, `from __future__ import annotations`, ids `<book>-p<page>-<seq>`). Additional:

- **`annotations.json` is the only irreplaceable artifact.** Never rewrite it wholesale from derived data; merge into it.

  ⚠️ **Live hazard, not a hypothetical.** `.gitignore` already carries `*/blocks.json` and `*/_scan/` under an "ocrapp: derived artifacts" heading. `annotations.json` will land in that same directory, next to those two, and is *not* derived — adding `*/annotations.json` to that list would silently make the one irreplaceable file untracked. Task 6 Step 6 verifies this positively rather than trusting a comment.
- **Every annotation field is optional.** An unannotated block must render exactly as OCR produced it — the site is readable before any labelling.
- **`language` is NEVER auto-detected.** Devanagari carries both Sanskrit and Hindi; `script` is detected, `language` is human judgment.
- **The publisher emits a field allowlist**, never "the record minus some keys". Adding a field to the annotation record must not be able to leak it.
- **Corpus-compatible vocabulary:** `unit_type` ∈ `mula|commentary|translation|transcription|reference`, `language` ∈ ISO-639 (`sa|hi|en`) — matching `README.md`'s frontmatter spec exactly, so labels carry forward to Phase 3 unrenamed.
- **`status: fixture` books never reach `site/`.**

---

## File Structure

```
ocrapp/
  annotations.py         # NEW: load/save/merge the human layer
  build_site.py          # NEW: static site generator (python3 -m ocrapp.build_site)
  config.py              # EXTEND: Book gains title/source_url/source_note/status
  server.py              # EXTEND: 2 routes; GET /pages/{n} merges annotations
  static/
    index.html           # EXTEND: third pane
    app.css              # EXTEND: editor pane + edited-marker styles
    app.js               # EXTEND: selection, autosave, keyboard nav
    site.css             # NEW: public-site stylesheet (copied into site/)
  tests/
    test_annotations.py  # NEW
    test_build_site.py   # NEW
    test_server.py       # EXTEND: annotation round-trip
site/                    # NEW, gitignored — generated output
```

**Annotation record** (keyed by Phase 1 block id) — the contract both the editor and the builder depend on:

```json
{
  "kalikapurana-p7-002": {
    "text": "पठन्ति स्यात् स हीनायुः…",
    "unit_type": "mula",
    "language": "sa",
    "script": "devanagari",
    "skip": false,
    "notes": ""
  }
}
```

`text: null` (or absent) means "use OCR content as-is".

---

## Task 1: Book metadata reaches the code

**Why first:** the spec says these keys were "added without any code change" — true of *loading* (unknown keys are ignored), but `Book` has only `slug`/`ocr_dir`/`pdf`, so `build_site` cannot currently read `title` or `status`. Everything downstream needs this.

**Files:**
- Modify: `ocrapp/config.py`
- Test: `ocrapp/tests/test_config.py`

**Interfaces:**
- `Book` gains `title: str`, `source_url: str | None`, `source_note: str | None`, `status: str` (default `"fixture"`).

- [x] **Step 1: Write the failing test**

Add to `ocrapp/tests/test_config.py`:

```python
def test_book_carries_publication_metadata(repo_root):
    b = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)[0]
    assert b.title == "Kālikāpurāṇa"
    assert b.source_url.startswith("https://archive.org/")
    assert b.source_note
    assert b.status == "fixture"


def test_status_defaults_to_fixture(tmp_path):
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: x\n    ocr_dir: "o"\n    pdf: "p.pdf"\n',
                 encoding="utf-8")
    assert load_books(m, tmp_path)[0].status == "fixture"
```

**Default to `fixture`, not `published`** — a book must be opted *in* to publication, never out.

- [x] **Step 2: Run the test, watch it fail**

`python3 -m pytest ocrapp/tests/test_config.py -v` → FAIL, `AttributeError: 'Book' object has no attribute 'title'`. Confirmed: 2 failed, 1 passed.

- [x] **Step 3: Extend the dataclass**

Add the four fields to `Book` and populate with `b.get(...)` in `load_books` (`title` falling back to `slug`). Also added a `published` property, since `status == "published"` would otherwise be spelled out at every call site in `build_site`.

- [x] **Step 4: Full suite green**

`python3 -m pytest ocrapp -v` → **27 passed** (25 before, +2 new).

---

## Task 2: The annotation layer

**Files:**
- Create: `ocrapp/annotations.py`
- Test: `ocrapp/tests/test_annotations.py`

**Interfaces:**
- `load(ocr_dir) -> dict[str, dict]` — `{}` when the file is absent.
- `save(ocr_dir, data) -> None` — UTF-8, `ensure_ascii=False`, `indent=2`, sorted keys (stable git diffs).
- `update(ocr_dir, block_id, patch) -> dict` — merge one block's fields, persist, return the merged record.
- `defaults_for(block) -> dict` — the pre-fill rules, pure, no I/O.

`defaults_for` implements §4's busywork elimination:
- `skip` is `True` when `block["type"] == "header"` (verified: all 26 `header` blocks in the sample are running heads or page numbers), else `False`.
- `script` copies Phase 1's detected value.
- `unit_type` is `"reference"` when the block type is `references`, else `None`.
- `text` is `None`, `language` is `None`, `notes` is `""`.

- [x] **Step 1: Write the failing tests**

Create `ocrapp/tests/test_annotations.py` covering: empty load on a fresh dir; round-trip through `save`/`load` with diacritics intact (`assert "पठन्ति" in path.read_text(encoding="utf-8")` — proves `ensure_ascii=False`, which `json.load` alone would hide); `update` merging rather than replacing (set `unit_type`, then `language`, assert both survive); `defaults_for` on a `header` block giving `skip=True` and on a `text` block giving `skip=False`; `update` on an unknown id creating the record. Added a sorted-keys test too, since stable git diffs are the reason for `sort_keys`.

- [x] **Step 2: Run, watch fail** (`ImportError: cannot import name 'annotations'`)

- [x] **Step 3: Implement `annotations.py`**

56 lines. `FILENAME = "annotations.json"` beside `blocks.json`. Note the module name collides visually with `from __future__ import annotations` — legal (the future import is compiler-level, not a name lookup) but worth knowing when reading the imports.

- [x] **Step 4: Verify** — **35 passed**.

---

## Task 3: Server routes + merged page JSON

**Files:**
- Modify: `ocrapp/server.py`
- Test: `ocrapp/tests/test_server.py`

**Interfaces:**
- `PUT /api/books/{slug}/blocks/{id}` — body is a partial annotation; merges, returns the merged record.
- `GET /api/books/{slug}/annotations` — the whole map.
- `GET /api/books/{slug}/pages/{n}` — each block gains an `annotation` key (stored values over `defaults_for`), so the editor renders current state in **one** request.

- [x] **Step 1: Write the failing tests**

Added to `ocrapp/tests/test_server.py`, with the isolated-tmp-root setup extracted into a shared `_isolated_book()` helper (the older 409 test was duplicating it inline).

Covered: `PUT` then `GET /annotations`; `PUT` twice merging; diacritics reaching the file as UTF-8; page JSON carrying `annotation` with header `skip=True` and a stored value overriding the default; `PUT`/`GET` on an unknown book returning 404.

⚠️ Do **not** call `POST /import` in these tests — import also renders scans, and the stub PDF is not a real document (`pdftoppm` fails with "Couldn't find trailer dictionary"). Call `write_registry(build_registry(...))` directly.

- [x] **Step 2: Run, watch fail** — 405 Method Not Allowed, 5 failed.

- [x] **Step 3: Implement the routes**

Merged in `get_page` as `{**defaults_for(blk), **stored.get(blk["id"], {})}`.

- [x] **Step 4: Verify** — **40 passed**; fixture dir confirmed free of `annotations.json`.

---

## Task 4: The editor pane

**Files:**
- Modify: `ocrapp/static/index.html`, `app.css`, `app.js`

**Interfaces:** no server change; consumes Task 3's routes.

- [x] **Step 1: Add the third pane**

A right-hand pane (`#editor`), empty until a block is selected. Selecting a block in *either* existing pane opens it.

- [x] **Step 2: Controls**

`<textarea>` for text, `<select>` for `unit_type`/`language`/`script`, `<input type=checkbox>` for skip, `<textarea>` for notes. Native elements throughout — no widget library.

- [x] **Step 3: Autosave**

`PUT` on `change`/`blur`, then `toast("saved")` reusing Phase 1's toast. No save button. Mark edited blocks with a CSS class so corrected text is visually distinct from raw OCR.

- [x] **Step 4: Keyboard navigation**

`j`/`k` move between blocks, `1`–`5` set `unit_type`, `s` toggles skip, `Enter` focuses the textarea, `Esc` returns to navigation. **Guard every shortcut on the event target not being an input/textarea**, or typing `s` into the text area toggles skip instead of typing.

- [x] **Step 5: Reuse Phase 1's low-confidence filter as the worklist**

Blocks `< 0.85` are where OCR errors concentrate; the existing toggle already dims the rest.

- [x] **Step 6: Escape all interpolation**

Phase 1 hardened `app.js` so every attribute and text interpolation goes through `esc()`. Annotation text is user-controlled and lands in the DOM — the same discipline applies. Set textarea contents via `.value`, not `innerHTML`.

- [x] **Step 7: Manual browser verification** — done in **headless Chrome over CDP** (stdlib-only websocket client, no new deps; script kept out of the repo).

261 blocks rendered, **0 console errors**, and every interaction confirmed:

| Check | Result |
|---|---|
| Click a block opens the editor on that id | ✅ `kalikapurana-p7-003` |
| Typing `s` in the text area types `s` | ✅ value `"s"`, skip unchanged |
| `s` in navigation mode toggles skip | ✅ |
| `Esc` blurs the field | ✅ |
| `j` advances selection | ✅ p7-003 → p7-004 |
| `1` sets `mula` and persists | ✅ server returned `{"unit_type":"mula"}` |

Also caught pre-browser by the new static test: **`SLUG` was declared but never assigned**, so every autosave would have `PUT`ed to `/api/books/null/...`.

Afterwards, delete the `annotations.json` the run wrote into the fixture dir.

---

## Task 5: Reflow

**Files:**
- Create: `ocrapp/build_site.py` (the reflow half)
- Test: `ocrapp/tests/test_build_site.py`

**Interfaces:**
- `reflow(registry, annotations) -> list[dict]` — pure, no I/O, no HTML. Ordered renderable units across the whole book.

Rules:
- Pages ascending; within a page, Phase 1's `reading_order` (which already handles two-column pages).
- `skip`ped blocks dropped.
- Text is the annotation's `text` when set, else the OCR `content`.
- **Hyphen rejoining across page boundaries.** Verified real: page 1 has `"…produced the purāṇa-"` and page 2 has `"saṃhitā out of the materials…"`.

  ⚠️ **The spec's wording ("last block of a page" → "first block of the next") does not match the data — implementing it literally produces no join at all.** Checked against the fixture:

  - Page 1's last **three** blocks are `references` (`3. Viṣṇu-P 2.`, `4. Vāyu-P.`, `5. Brahmāṇḍa-P.`). The `purāṇa-` block is *not* last.
  - Page 2's first **two** blocks are `header`s (`Kālikāpurāṇa`, `ii`). The `saṃhitā` block is *not* first.

  The correct rule is **last non-skipped `text` unit of a page → next non-skipped `text` unit**, evaluated *after* skip-dropping and reading-order sorting. This is why Task 2's header auto-skip is a prerequisite: without it, a running head sits between the two halves of the word.

  Note also that `reading_order` places headers *first* within each page, not last — another reason positional "first/last block" reasoning fails here.

- [x] **Step 1: Write the failing tests**

Order on the real two-column page 1; skipped blocks absent; annotation `text` overriding OCR content; and for the join, all four of:

1. **The real case joins:** `purāṇa-` + `saṃhitā` → `purāṇasaṃhitā`, on the actual fixture registry — not a hand-built two-block stub, which is exactly what would hide the header/references interference above.
2. **A non-hyphenated boundary is NOT joined** (catches an over-eager rule).
3. **`references` blocks are never joined**, even ending in a hyphen. Page 1's reference entries contain `Viṣṇu-P.` — internal hyphens in citations must not trigger anything.
4. **A skipped block between the two halves does not block the join** — the header auto-skip dependency, asserted directly.

- [x] **Step 2: Run, watch fail**

- [x] **Step 3: Implement `reflow`**

Join only when the trailing character is a hyphen **and both** the emitting and receiving units are `type == "text"`. Never join across `references`, `table`, `title`, or `image` units.

- [x] **Step 4: Verify** — 7 reflow tests green.

⚠️ **The join target is the last _prose_ unit, not the previous unit.** My first
implementation used `units[-1]` and the real-data test failed while every
synthetic case passed: page 1's hyphenated block is followed by three
`references` blocks (footnotes print below the body), so the previous unit is a
footnote. This is the same class of error as the spec's original wording.

---

## Task 6: The static build

**Files:**
- Modify: `ocrapp/build_site.py` (add rendering + `__main__`)
- Create: `ocrapp/static/site.css`
- Test: `ocrapp/tests/test_build_site.py`

**Interfaces:**
- `render_book(book, units) -> str`, `build(data_root, manifest, out_dir) -> list[str]` (slugs built), plus `if __name__ == "__main__":`.

Output tree:

```
site/
  index.html          # book list — published books only
  <slug>/
    index.html        # reflowed continuous text
    img-*.jpeg        # extracted figures, copied
  style.css
```

- **Allowlist:** emit only `text`, `unit_type`, `language`, `script` per unit and `title`/`source_url`/`source_note` per book. Never iterate the record's keys.
- `unit_type` → CSS class; `mula` preserves line breaks and gets verse styling; `reference` small and indented.
- `language` + `script` → `lang="…"` attribute and font selection.
- Page-number anchors (`#p684`) for linking to a printed page.
- **Figures yes, scans no** — figures are ~4.5 KB and are content; scans are 270 KB/page reproductions and the copyright-sensitive part. The PDF is never copied; readers get `source_url`.

  The fixture has **exactly one** figure — `pages/page-13/img-0.jpeg`, referenced by a single `image` block whose content is the Markdown `![img-0.jpeg](img-0.jpeg)`. That one case is the entire test surface for figure copying, so assert on it specifically: the file lands in `site/<slug>/img-0.jpeg` and the emitted `<img src>` points at it (not at `/api/books/.../img/...`, which is the editor-only route and will 404 on a static host).
- Escape all interpolated text (`html.escape`, stdlib).

- [x] **Step 1: Write the failing tests**

Per §9 of the spec: **`status: fixture` produces no page** (the whole sample book is a fixture, so build a tmp `published` book for the positive case); the allowlist holds — built HTML contains no confidence score, no bounding-box number, no `notes` string, and no `_scan` reference (assert on a `notes` value seeded with a distinctive sentinel, so a leak is unmissable); diacritics survive into the HTML; `lang` attributes present.

- [x] **Step 2: Run, watch fail**

- [x] **Step 3: Implement rendering**

f-strings + `html.escape`. No template engine — the whole site is two page shapes.

- [x] **Step 4: One long page per book**

Per §10.1: one scrolling page per book with page anchors. The fixture is 13 pages; revisit when a full-length book exists. Leave a `ponytail:` comment naming that ceiling.

- [x] **Step 5: Typography**

**Changed during implementation, at the user's request:** a system font stack is a guess about the reader's machine, so the font is now **bundled**. Noto Serif Devanagari (SIL OFL) is self-hosted as woff2 under `static/fonts/` — *not* linked from the Google Fonts CDN, which would break the offline rule and send every reader's IP to a third party.

Verified against the corpus rather than assumed: all **65 Devanagari** and all **58 IAST Latin** characters present, zero missing, so one family covers both scripts. GSUB carries `akhn`/`half`/`cjct`/`rkrf`/`rphf`/`nukt`/`blwf`, and a browser probe confirmed conjuncts (क्ष्म्र्य, ऋद्धिः), reph/rakar, nukta and halant all form correctly with no tofu. 202 KB for two weights; `OFL.txt` ships alongside as the licence requires.

- [x] **Step 6: Add `site/` to `.gitignore`, and prove `annotations.json` is tracked**

Add `/site/` under the derived-artifacts heading. Then verify the neighbouring hazard positively — a comment is not a check:

```bash
git check-ignore -v "<ocr_dir>/annotations.json"   # must exit 1 (NOT ignored)
git ls-files --error-unmatch "<ocr_dir>/annotations.json"  # must exit 0 (tracked)
git check-ignore -v site/index.html                # must exit 0 (ignored)
```

The second command is the one that matters and only passes once the file is actually committed — an untracked-but-not-ignored file is still one `rm` from gone. Add a `# NOT derived — never ignore` comment beside the pattern list.

- [x] **Step 7: Build for real**

`python3 -m ocrapp.build_site` → confirm it exits 0 and, because the only book is a fixture, produces just `site/index.html` with no book pages. Then flip a tmp copy to `published` and eyeball the rendered HTML in a browser.

---

## Task 7: Documentation

**Files:**
- Modify: `docs/ROADMAP.md`, `ocrapp/README.md`, `CLAUDE.md`

- [x] **Step 1: ROADMAP** — flip Phase 2 to ✅ shipped; tick the browser-verification item (done in Task 4 Step 7).
- [x] **Step 2: `ocrapp/README.md`** — document the editor workflow, keyboard shortcuts, the two new routes, `build_site`, and that `annotations.json` is committed while `site/` is not.
- [x] **Step 3: `CLAUDE.md`** — the "OCR viewer — planned, not yet built" section is stale as of Phase 1 and more so now; update to describe the shipped state and add the `build_site` command.
- [x] **Step 4: Full verification** — `python3 -m pytest ocrapp -v` all green, `git status` clean of generated artifacts, and state the actual test count rather than asserting success.

---

## Out of scope (Phase 3)

Block merge/split, verse↔translation linking, `canonical_id`, `verse_number_in_book`, `comments_on`, corpus export, footnote linking, re-import id reconciliation. §7 of the spec has the full analysis. **Phase 2 keeps blocks exactly as OCR produced them** — sufficient for reflowed reading, insufficient for corpus export, and that is the deliberate line.
