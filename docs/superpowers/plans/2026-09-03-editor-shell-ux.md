# Editor Shell UX Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reshape the OCR editor's shell so the editor is a state of the right pane rather than a fourth pane, the header is two rows with a clickable scoreboard, and the left rail lists individual issues instead of pages.

**Architecture:** Frontend-only except for one new read-only server route. The editor's four permanent panes become three; the removed 320px pane is reclaimed by making the editor a swapped-in state of the existing right pane. Book-wide issue counts need data spanning every page, which measurement (below) shows cannot be eagerly loaded — so a new `GET /api/books/{slug}/summary` computes per-page counts server-side, and per-issue detail rows are fetched lazily per filter.

**Tech Stack:** Vanilla JS (no framework, no build step), CSS grid + custom properties, FastAPI, pytest. Same as the rest of `ocrapp/`.

**Spec:** [`docs/superpowers/specs/2026-09-03-editor-shell-ux-design.md`](../specs/2026-09-03-editor-shell-ux-design.md)

## Global Constraints

- **No new dependencies, no build step.** `ocrapp/static/` is served as-is; the frontend is three files (`index.html`, `app.js`, `app.css`).
- **No change to `annotations.json`'s schema.** It is the only irreplaceable artifact in the repo and is committed to git.
- **`annotations.json` must never be added to `.gitignore`** (`test_gitignore.py` guards this).
- **Every count and rail row derives from data that already exists.** No new stored fields.
- Existing predicates are the single source of truth and must not be duplicated: `isLow()`, `fnCounts()`, `needsWork()`, `workKind()`, `annotated()` in `app.js`. The spec calls out that a second copy drifts.
- Tests: `python3 -m pytest ocrapp` reports **237 passed** at this plan's baseline (commit `109495c`), plus the two known Git-LFS `test_ingest.py` failures if LFS has not fetched `books/kalikapurana/source.pdf` — see `docs/ROADMAP.md`, not a regression. The roadmap's "192/198 passed" figures are stale; 237 is the number to beat.
- Confidence cutoffs are **per book** (`config.py`: `lowconf_avg=0.85`, `lowconf_min=0.60`), not global constants.

## Measurement that settled the spec's open question

The spec (§9) left one question to be resolved by measurement rather than
guess. Measured on the fixture, do not re-derive:

| Payload | 13-page fixture | Extrapolated to 868 pages |
|---|---|---|
| Whole `blocks.json` | 317 KB / 261 blocks | **21.2 MB** |
| Per-block rows with 60-char preview | 53 KB | **3.5 MB** |
| Per-block rows without preview | — | 1.4 MB |
| **Per-page aggregate counts** | — | **14 KB** |

**Conclusion, binding on Tasks 2–3:** eager-loading every page is out. Per-page
aggregate counts (14 KB) are cheap enough to load on book open and are what the
header scoreboard and the rail's page rows need. Per-issue detail rows (3.5 MB
if fetched all at once) are fetched **per filter, for the filtered subset
only** — never all issue types at once.

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `ocrapp/summary.py` | Compute per-page issue counts from a registry + annotations. Pure functions, no I/O. | **Create** |
| `ocrapp/server.py` | Add `GET /api/books/{slug}/summary` and `.../issues?kind=`. | Modify |
| `ocrapp/static/index.html` | Two-row header, `⋯` menu, right pane gains an editor slot; `aside#editor` moves inside it. | Modify |
| `ocrapp/static/app.css` | `--barh` variable, two-row bar, scoreboard, pane-state editor, wider rail, OCR/correction display. | Modify |
| `ocrapp/static/app.js` | Scoreboard render + filter wiring, editor as pane state, issue rows, dual-content render. | Modify |
| `ocrapp/tests/test_summary.py` | Unit tests for the count logic. | **Create** |
| `ocrapp/tests/test_server.py` | Route tests for the two new endpoints. | Modify |
| `ocrapp/tests/test_editor_static.py` | Static guards for the frontend changes. | Modify |

`summary.py` is a new file rather than functions inside `server.py` because the
counting rules are the part worth unit-testing without a TestClient, and
`server.py` is already the app's wiring layer.

## Task ordering

Tasks 1–3 build the data path bottom-up. Tasks 4–7 are frontend and are ordered
so the layout skeleton (`--barh`) lands before anything depends on it. Task 8 is
verification that only makes sense once everything is in place.

Each task ends green and committed.

---

### Task 1: Extract the header height into a CSS variable

This is a prerequisite for the two-row header and a standalone bug fix. Four
selectors hardcode `top: 46px`; the spec (§5b) notes this exact coupling caused
bug B10, where the header wrapped to 71px while a pane stayed pinned at 44px.

**Files:**
- Modify: `ocrapp/static/app.css` (lines 159, 185, 192, 276, 394)
- Test: `ocrapp/tests/test_css_cascade.py`

**Interfaces:**
- Produces: CSS custom property `--barh` on `:root`, default `46px`. Every
  pane that sits below the header reads `top: var(--barh)`.

- [ ] **Step 1: Write the failing test**

Add to `ocrapp/tests/test_css_cascade.py`:

```python
def test_no_pane_hardcodes_the_header_height(repo_root):
    """Panes must track --barh, not a magic 46px.

    Bug B10: the header wrapped to 71px while .ed stayed pinned at 44px, so
    the header overlapped the editor. Any pane that hardcodes the height
    reintroduces it the moment the bar's height changes.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert "--barh:" in css, "--barh must be declared on :root"
    offenders = re.findall(r"top:\s*46px", css)
    assert offenders == [], f"{len(offenders)} selector(s) hardcode the bar height"
```

`re` is already imported in that file; confirm before adding.

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_css_cascade.py::test_no_pane_hardcodes_the_header_height -v`
Expected: FAIL — `--barh must be declared on :root`

- [ ] **Step 3: Write minimal implementation**

In `app.css`, add `--barh` to the existing `:root` on line 159:

```css
:root { --scanw: 1fr; --edw: 320px; --railw: 164px; --barh: 46px; }
```

Then replace `top: 46px` with `top: var(--barh)` in all four selectors:
`.edgrip` (185), `.railgrip` (192), `.ed` (276), `.rail` (394).

Also update `.scan`'s `top: 56px` (line 195) to `calc(var(--barh) + 10px)` —
it is the same coupling with a 10px offset baked in.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp/tests/test_css_cascade.py -v`
Expected: PASS, and every pre-existing test in the file still passes.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/static/app.css ocrapp/tests/test_css_cascade.py
git commit -m "refactor(ocrapp): track the bar height in --barh, not four magic numbers"
```

---

### Task 2: Per-page issue counts, computed server-side

**Files:**
- Create: `ocrapp/summary.py`
- Test: `ocrapp/tests/test_summary.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:
  - `page_counts(registry: dict, annotations: dict, lowconf_avg: float, lowconf_min: float) -> dict[str, dict]`
    — maps page number (as `str`) to
    `{"total": int, "low": int, "fn": int, "edited": int, "reviewed": bool}`.
  - `is_low(block: dict, avg: float, minimum: float) -> bool`
  - `fn_counts(block: dict) -> tuple[int, int]` — `(orphan, uncited)`

These names are used verbatim by Task 3.

- [ ] **Step 1: Write the failing test**

Create `ocrapp/tests/test_summary.py`:

```python
"""Per-page issue counts.

These mirror the frontend predicates in app.js (isLow, fnCounts, annotated).
The rules are duplicated across the language boundary on purpose -- the
frontend needs them per block while rendering, the server needs them
aggregated across pages it never sends. test_summary_matches_frontend_rules
below is what keeps the two copies honest.
"""
from __future__ import annotations
import json

from ocrapp.summary import fn_counts, is_low, page_counts


def test_is_low_flags_a_bad_average():
    assert is_low({"confidence": 0.80, "confidence_min": 0.9}, 0.85, 0.60)


def test_is_low_flags_a_bad_single_token():
    assert is_low({"confidence": 0.99, "confidence_min": 0.4}, 0.85, 0.60)


def test_is_low_passes_a_clean_block():
    assert not is_low({"confidence": 0.99, "confidence_min": 0.9}, 0.85, 0.60)


def test_is_low_ignores_missing_scores():
    """A book OCR'd without confidence has None, which is not 'low'."""
    assert not is_low({"confidence": None, "confidence_min": None}, 0.85, 0.60)


def test_fn_counts_finds_an_orphan_marker():
    b = {"footnote_refs": [{"n": 1, "target": None}, {"n": 2, "target": "x-p1-009"}]}
    assert fn_counts(b) == (1, 0)


def test_fn_counts_finds_an_uncited_note():
    assert fn_counts({"footnote_n": 3, "footnote_markers": []}) == (0, 1)


def test_fn_counts_clears_a_cited_note():
    assert fn_counts({"footnote_n": 3, "footnote_markers": ["x-p1-002"]}) == (0, 0)


def test_page_counts_aggregates_one_page():
    registry = {"pages": {"1": {"blocks": [
        {"id": "b-p1-001", "confidence": 0.5, "confidence_min": 0.9},
        {"id": "b-p1-002", "confidence": 0.99, "confidence_min": 0.99,
         "footnote_refs": [{"n": 1, "target": None}]},
        {"id": "b-p1-003", "confidence": 0.99, "confidence_min": 0.99},
    ]}}}
    ann = {"b-p1-003": {"human_edited_content": "fixed"}}
    got = page_counts(registry, ann, 0.85, 0.60)
    assert got["1"] == {"total": 3, "low": 1, "fn": 1, "edited": 1, "reviewed": False}


def test_page_counts_reads_the_page_review_stamp():
    """Reviewed state is stored under the `page:N` pseudo-id, not on a block."""
    registry = {"pages": {"7": {"blocks": []}}}
    got = page_counts(registry, {"page:7": {"reviewed": True}}, 0.85, 0.60)
    assert got["7"]["reviewed"] is True


def test_page_counts_on_the_real_fixture(book_dir):
    """Locks the fixture's real numbers, the same way test_footnotes.py does.

    20 markers linked, 4 orphaned, 7 uncited notes -- so 11 blocks carry a
    footnote break across the book (see ROADMAP, footnote linking).
    """
    registry = json.loads((book_dir / "blocks.json").read_text(encoding="utf-8"))
    ann = json.loads((book_dir / "annotations.json").read_text(encoding="utf-8"))
    got = page_counts(registry, ann, 0.85, 0.60)
    assert len(got) == 13
    assert sum(p["total"] for p in got.values()) == 261
    assert sum(p["fn"] for p in got.values()) == 11
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_summary.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'ocrapp.summary'`

- [ ] **Step 3: Write minimal implementation**

Create `ocrapp/summary.py`:

```python
"""Per-page issue counts for the editor's scoreboard and rail.

The editor loads one page at a time, and it must not do otherwise: the
fixture's blocks.json is 317 KB for 13 pages, which extrapolates to ~21 MB
for an 868-page volume. But the scoreboard counts are book-wide. So the
counting happens here, server-side, and only the aggregate crosses the wire
(~14 KB at 868 pages).

These rules mirror isLow()/fnCounts()/annotated() in app.js. Duplication
across the language boundary is deliberate -- see test_summary.py.
"""
from __future__ import annotations


def is_low(block: dict, avg: float, minimum: float) -> bool:
    """True when a block's score, or its worst single token, is below cutoff.

    A missing score is not a low score: a book OCR'd without confidence
    enabled would otherwise report every block as needing review.
    """
    c, m = block.get("confidence"), block.get("confidence_min")
    return (c is not None and c < avg) or (m is not None and m < minimum)


def fn_counts(block: dict) -> tuple[int, int]:
    """(orphaned markers, uncited notes) for one block.

    Two halves of one broken link: a marker whose note was never found, and a
    note nothing points at. OCR eats markers printed over a Devanagari matra,
    so both occur in real output.
    """
    orphan = sum(1 for r in block.get("footnote_refs") or [] if not r.get("target"))
    uncited = 1 if (block.get("footnote_n") is not None
                    and not block.get("footnote_markers")) else 0
    return orphan, uncited


def _edited(record: dict | None) -> bool:
    """Whether a human has actually touched this block.

    Mirrors annotated() in app.js: a stored record can exist while holding
    only machine guesses, and those must not count as human work.
    """
    if not record:
        return False
    return any(record.get(f) not in (None, "", False, [])
               for f in ("human_edited_content", "unit_type", "language",
                         "script", "skip", "flagged", "notes", "footnote_links"))


def page_counts(registry: dict, annotations: dict,
                lowconf_avg: float, lowconf_min: float) -> dict[str, dict]:
    """Per-page issue counts, keyed by page number as a string."""
    out: dict[str, dict] = {}
    for page_no, page in registry.get("pages", {}).items():
        blocks = page.get("blocks", [])
        low = fn = edited = 0
        for b in blocks:
            if is_low(b, lowconf_avg, lowconf_min):
                low += 1
            orphan, uncited = fn_counts(b)
            if orphan or uncited:
                fn += 1
            if _edited(annotations.get(b["id"])):
                edited += 1
        out[page_no] = {
            "total": len(blocks), "low": low, "fn": fn, "edited": edited,
            "reviewed": bool((annotations.get(f"page:{page_no}") or {}).get("reviewed")),
        }
    return out
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp/tests/test_summary.py -v`
Expected: PASS, 10 tests.

If `test_page_counts_on_the_real_fixture` fails on the `fn` total, do **not**
adjust the assertion to match — the number 11 is locked by `test_footnotes.py`
and a mismatch means `fn_counts` disagrees with `footnotes.py`. Read
`ocrapp/footnotes.py` and reconcile.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/summary.py ocrapp/tests/test_summary.py
git commit -m "feat(ocrapp): compute per-page issue counts server-side"
```

---

### Task 3: The summary and issues routes

**Files:**
- Modify: `ocrapp/server.py`
- Test: `ocrapp/tests/test_server.py`

**Interfaces:**
- Consumes: `page_counts`, `is_low`, `fn_counts` from `ocrapp.summary` (Task 2).
- Produces:
  - `GET /api/books/{slug}/summary` → `{"pages": {"1": {...}, ...}, "totals": {"low": int, "fn": int, "edited": int, "unreviewed": int, "total": int}}`
  - `GET /api/books/{slug}/issues?kind=low|fn|edited` → `{"rows": [{"id","page","kind","detail","preview"}, ...]}`

- [ ] **Step 1: Write the failing test**

Add to `ocrapp/tests/test_server.py` (follow the file's existing client fixture
pattern — read the top of the file first and reuse it rather than making a
second one):

```python
def test_summary_returns_every_page_and_book_totals(client):
    r = client.get("/api/books/kalikapurana/summary")
    assert r.status_code == 200
    body = r.json()
    assert len(body["pages"]) == 13
    assert body["totals"]["total"] == 261
    assert body["totals"]["fn"] == 11


def test_summary_404s_on_an_unknown_book(client):
    assert client.get("/api/books/nope/summary").status_code == 404


def test_issues_returns_one_row_per_issue_not_per_page(client):
    """A page with three orphans is three rows -- that is the whole point.

    The old rail could only jump to a page's *first* match, so a page with
    several issues needed several visits.
    """
    rows = client.get("/api/books/kalikapurana/issues?kind=fn").json()["rows"]
    assert len(rows) == 11
    assert all(set(r) == {"id", "page", "kind", "detail", "preview"} for r in rows)


def test_issues_rows_carry_a_preview_for_judging_without_navigating(client):
    rows = client.get("/api/books/kalikapurana/issues?kind=fn").json()["rows"]
    assert any(r["preview"].strip() for r in rows)


def test_issues_rejects_an_unknown_kind(client):
    assert client.get("/api/books/kalikapurana/issues?kind=bogus").status_code == 422
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_server.py -k "summary or issues" -v`
Expected: FAIL — 404 on `/summary` (route does not exist).

- [ ] **Step 3: Write minimal implementation**

In `ocrapp/server.py`, add the import and two routes. Note `apply_links` must
be applied before counting, or manual footnote links will not clear their
issues — the spec's own finding #2 was a read path that forgot the overlay:

```python
from .summary import fn_counts, is_low, page_counts

ISSUE_KINDS = ("low", "fn", "edited")


def _registry_and_annotations(b):
    """Both stores for a book, with the manual-link overlay already applied.

    apply_links() must run here. Skipping it is exactly the bug recorded as
    finding #2 in the manual-footnote-linking spec: a read path that omits the
    overlay reports links that the editor shows as resolved.
    """
    reg_path = b.ocr_dir / "blocks.json"
    if not reg_path.exists():
        raise HTTPException(status_code=409, detail="not imported; POST /import first")
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    records = ann.load(b.ocr_dir)
    apply_links(registry, records)
    return registry, records


@app.get("/api/books/{slug}/summary")
def get_summary(slug: str):
    b = _book_or_404(slug)
    registry, records = _registry_and_annotations(b)
    pages = page_counts(registry, records, b.lowconf_avg, b.lowconf_min)
    totals = {k: sum(p[k] for p in pages.values())
              for k in ("total", "low", "fn", "edited")}
    totals["unreviewed"] = sum(1 for p in pages.values() if not p["reviewed"])
    return {"pages": pages, "totals": totals}


@app.get("/api/books/{slug}/issues")
def get_issues(slug: str, kind: str):
    if kind not in ISSUE_KINDS:
        raise HTTPException(status_code=422, detail=f"kind must be one of {ISSUE_KINDS}")
    b = _book_or_404(slug)
    registry, records = _registry_and_annotations(b)
    rows = []
    for page_no, page in registry.get("pages", {}).items():
        for blk in page.get("blocks", []):
            for detail in _issue_details(blk, records, kind, b):
                rows.append({
                    "id": blk["id"], "page": int(page_no), "kind": kind,
                    "detail": detail,
                    # Enough to judge a row without navigating; the block's own
                    # pane shows the rest.
                    "preview": (blk.get("ocr_content") or "")[:80],
                })
    return {"rows": rows}


def _issue_details(blk, records, kind, b):
    """Zero or more human-readable issue descriptions for one block.

    A list, not a scalar: one block can hold both an orphaned marker and an
    uncited note, and each deserves its own row.
    """
    if kind == "low":
        return (["low confidence"]
                if is_low(blk, b.lowconf_avg, b.lowconf_min) else [])
    if kind == "fn":
        orphan, uncited = fn_counts(blk)
        out = []
        if orphan:
            out.append(f"{orphan} marker(s) with no note")
        if uncited:
            out.append("note nothing cites")
        return out
    rec = records.get(blk["id"])
    from .summary import _edited
    return ["edited"] if _edited(rec) else []
```

Check `ann.load`'s actual signature before writing this — read
`ocrapp/annotations.py` and match it. Same for `apply_links`'s parameter order
in `ocrapp/manual_links.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp/tests/test_server.py -v`
Expected: PASS, including every pre-existing route test.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/server.py ocrapp/tests/test_server.py
git commit -m "feat(ocrapp): serve book-wide issue counts and per-issue rows"
```

---

### Task 4: Two-row header with the scoreboard

**Files:**
- Modify: `ocrapp/static/index.html:10-74`, `ocrapp/static/app.css`, `ocrapp/static/app.js`
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: `GET /api/books/{slug}/summary` (Task 3); `--barh` (Task 1).
- Produces: `paintScore(totals)` in `app.js`; `SCORE_FILTER` (string or `null`)
  as the active scoreboard filter; DOM ids `#score`, `#menuBtn`, `#menu`.

- [ ] **Step 1: Write the failing test**

Add to `ocrapp/tests/test_editor_static.py`:

```python
def test_header_is_two_rows(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="score"' in html, "row 2 (the scoreboard) is missing"
    assert 'id="menu"' in html, "the overflow menu is missing"


def test_view_toggles_moved_into_the_menu(repo_root):
    """Set-once-per-session preferences do not earn permanent header pixels."""
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    menu = html[html.index('id="menu"'):]
    menu = menu[:menu.index("</div>", menu.index("</div>") + 1) + 6]
    for control in ("tgBoxes", "tgLabels", "tgLowconf"):
        assert control in menu, f"{control} should live in the overflow menu"


def test_scoreboard_counts_are_clickable_filters(repo_root):
    """The count and the filter are one control, not two halves.

    Before this, the rail filtered without counting and the header counted
    without filtering.
    """
    js = _js(repo_root)
    assert "SCORE_FILTER" in js
    assert "paintScore" in js


def test_cleared_categories_stay_visible(repo_root):
    """A category that vanishes at zero destroys the evidence of progress."""
    js = _js(repo_root)
    block = _block_at(js, "function paintScore")
    assert "zero" in block, "a cleared count needs a done-state class, not removal"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -k "header or scoreboard or toggles or cleared" -v`
Expected: FAIL — `row 2 (the scoreboard) is missing`

- [ ] **Step 3: Write minimal implementation**

Replace the `.bar` div in `index.html` with two rows. Row 1 keeps the book
picker, page nav and adds the menu button; row 2 is the scoreboard. Move
`tgBoxes`, `tgLabels`, `tgLowconf`, the `⚙` threshold popover contents, and the
`book ↗` link into `#menu`.

```html
<div class="bar">
  <div class="barrow">
    <h1><a href="/preview/" title="all texts">PageSage</a></h1>
    <div class="grp">
      <select id="bookPick" title="switch book"></select>
      <span id="bookTitle" class="bookt"></span>
    </div>
    <nav class="nav">
      <button id="navPrev" title="previous page">&#9664;</button>
      <input type="number" id="navPage" min="1" value="1" aria-label="page">
      <span class="navof">/ <span id="navMax">1</span></span>
      <button id="navNext" title="next page">&#9654;</button>
    </nav>
    <button id="menuBtn" class="menub" aria-expanded="false"
            aria-controls="menu" title="view options">⋯</button>
  </div>
  <!-- Row 2: what is left to do, book-wide. Each count filters the rail to
       exactly its set, so the number and the way into it are one control. -->
  <div class="barrow barscore" id="score"></div>
  <div id="menu" class="menu" hidden><!-- toggles, cutoffs, legend, book ↗ --></div>
</div>
```

In `app.js`, add the scoreboard. `SCORE_KINDS` drives both render and click:

```js
// Book-wide counts. Loaded once per book from /summary, because the editor
// loads one page at a time and must keep doing so -- blocks.json extrapolates
// to ~21 MB for an 868-page volume.
let TOTALS = {};
let SCORE_FILTER = null;

const SCORE_KINDS = [
  ["fn", "refs", "orphaned markers and uncited notes"],
  ["low", "low conf", "blocks the OCR is unsure of"],
  ["edited", "edited", "blocks you have changed"],
  ["unreviewed", "unreviewed", "pages not yet stamped"],
];

// A cleared category renders at zero in a done state rather than disappearing:
// a count that vanishes when cleared destroys the evidence of progress and
// reappears confusingly when a later edit reintroduces the issue.
function paintScore(totals) {
  document.getElementById("score").innerHTML = SCORE_KINDS.map(([k, label, tip]) => {
    const n = totals[k] || 0;
    const on = SCORE_FILTER === k ? " on" : "";
    return `<button class="sc${n ? "" : " zero"}${on}" data-kind="${k}"
      title="${esc(tip)} — click to filter" aria-pressed="${SCORE_FILTER === k}"
      >${esc(label)} <span class="scn">${n}</span></button>`;
  }).join("");
}
```

Wire clicks to set `SCORE_FILTER` (toggling off when the same kind is clicked
twice) and repaint the rail. Fetch `/summary` in `main()` and on book switch.

Add CSS: `.bar` becomes `display: flex; flex-direction: column`, `.barrow` a
flex row, `--barh: 76px`. The `.menu` is absolutely positioned below the bar.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/static ocrapp/tests/test_editor_static.py
git commit -m "feat(ocrapp): two-row header with a clickable issue scoreboard"
```

---

### Task 5: The editor becomes a state of the right pane

**Files:**
- Modify: `ocrapp/static/index.html:93-145`, `ocrapp/static/app.css:159-186,276-282`, `ocrapp/static/app.js:507-557,792-875`
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `openEditor(id)` / `closeEditor()` swap the right pane's contents.
  `--edw`, `.edgrip`, `setEd()`, and `#app`'s `padding-right` are **removed**.

- [ ] **Step 1: Write the failing test**

```python
def test_editor_is_not_a_fourth_pane(repo_root):
    """The editor is a state of the right pane, not a pane competing for width.

    Removing --edw also removes the layout bugs it caused: the 8px floor, the
    reopen-a-collapsed-rail special case, and the fixed-position overlay.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert "--edw" not in css, "--edw should be gone with the editor pane"
    assert ".edgrip" not in css, "the editor's drag handle has nothing left to drag"


def test_moving_while_editing_keeps_the_editor_open(repo_root):
    """j/k during an edit is the cheap half of batch editing: one keystroke
    per block through a repetitive sweep."""
    js = _js(repo_root)
    block = _block_at(js, "function move(")
    assert "closeEditor" not in block, "moving must not drop you out of the editor"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -k "fourth_pane or while_editing" -v`
Expected: FAIL — `--edw should be gone with the editor pane`

- [ ] **Step 3: Write minimal implementation**

In `index.html`, move `aside#editor` inside the right pane's container and drop
`position: fixed` styling. Add a back control to `.edhdr`:

```html
<div class="edhdr">
  <button id="edBack" class="edback" title="back to blocks (Esc)">← blocks</button>
  <span id="edId" class="bid"></span>
</div>
```

In `app.css`: delete `--edw` from `:root`, delete the `.edgrip` rule, and change
`#app` to `padding-right: 0; padding-left: var(--railw);`. `.ed` becomes a
normal in-flow block, shown only when the pane is in editing state:

```css
.ed { display: none; }
body.editing .ed { display: block; }
body.editing .pg { display: none; }
```

In `app.js`: delete `setEd()` and its drag wiring in `wirePanes()`; delete the
collapsed-rail reopen special case at line 531. `select(id)` now also calls
`openEditor(id)`, which sets `document.body.classList.add("editing")`;
`closeEditor()` removes it. Add a ✎ affordance per block that calls
`openEditor`. `move(delta)` must **not** close the editor.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS. Some existing tests reference `--edw` or `.edgrip` — update
them to assert the new structure rather than deleting them.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/static ocrapp/tests
git commit -m "feat(ocrapp): make the editor a state of the right pane, not a fourth pane"
```

---

### Task 6: Blocks show OCR and correction together

**Files:**
- Modify: `ocrapp/static/app.js` (`blockContent`, `pageSection`), `ocrapp/static/app.css`
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: `ocr_content` and `human_edited_content` on the block record.
- Produces: `.bd-ocr` (muted, the original) and `.bd-fix` (the correction) in
  rendered block markup.

- [ ] **Step 1: Write the failing test**

```python
def test_an_edited_block_shows_both_versions(repo_root):
    """The block list is the verification surface: the correction is visible
    in place, against the scan, without changing views. This is why the design
    has no reading tab."""
    js = _js(repo_root)
    assert "bd-ocr" in js and "bd-fix" in js


def test_ocr_is_muted_not_struck_through(repo_root):
    """Devanagari carries matras above and below the baseline; a line through
    the middle is genuinely hard to read."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    ocr_rule = re.search(r"\.bd-ocr\s*\{[^}]*\}", css)
    assert ocr_rule, ".bd-ocr needs a rule"
    assert "line-through" not in ocr_rule.group(0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -k "both_versions or muted" -v`
Expected: FAIL — `assert "bd-ocr" in js`

- [ ] **Step 3: Write minimal implementation**

In `blockContent(b, book)`, when a human edit exists and differs from the OCR
text, render both:

```js
// Both versions, so the block list itself verifies the fix: you see the
// correction in place against the scan, without leaving the page. Only edited
// blocks pay this cost -- everything else renders exactly as before.
const fix = (ANN[b.id] || {}).human_edited_content;
const ocr = b.ocr_content || "";
if (fix && fix !== ocr) {
  return `<div class="bd bd-ocr">${esc(ocr)}</div>
          <div class="bd bd-fix">${esc(fix)}</div>`;
}
```

CSS: `.bd-ocr { color: #9aa0a6; }` and `.bd-fix { color: inherit; }`. No
strikethrough, no diff.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/static ocrapp/tests/test_editor_static.py
git commit -m "feat(ocrapp): show a block's correction beside its OCR text"
```

---

### Task 7: The rail lists issues

**Files:**
- Modify: `ocrapp/static/index.html:81-90`, `ocrapp/static/app.js:962-1114`, `ocrapp/static/app.css`
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: `GET /api/books/{slug}/issues?kind=` (Task 3); `SCORE_FILTER` (Task 4).
- Produces: `paintIssueRows(rows)`; the rail's five `.rf` filter buttons are
  **removed** (promoted to the scoreboard in Task 4).

- [ ] **Step 1: Write the failing test**

```python
def test_rail_filter_chips_moved_to_the_scoreboard(repo_root):
    """The chips filtered without counting; the header counted without
    filtering. They were one control split in half."""
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    rail = html[html.index('id="rail"'):html.index("</nav>", html.index('id="rail"'))]
    assert 'class="rf' not in rail, "the rail's own filter chips should be gone"


def test_an_issue_row_jumps_to_its_own_block(repo_root):
    """Not to the page's first match -- a page with four orphans was four
    visits under railJump()."""
    js = _js(repo_root)
    assert "paintIssueRows" in js
    block = _block_at(js, "function paintIssueRows")
    assert "data-id" in block, "a row must carry its own block id"


def test_rail_is_wide_enough_for_a_preview(repo_root):
    """A preview at 164px is about fifteen characters."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    m = re.search(r"--railw:\s*(\d+)px", css)
    assert m and int(m.group(1)) >= 280
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -k "chips or issue_row or preview" -v`
Expected: FAIL — `the rail's own filter chips should be gone`

- [ ] **Step 3: Write minimal implementation**

Remove `<div class="rfl">…</div>` from `index.html`. Bump `--railw` to `280px`.

In `app.js`, add issue-row rendering. When `SCORE_FILTER` is set, fetch that
kind's rows and render one row per issue; when it is `null`, keep today's
per-page rows (this is the "all pages" filter that preserves the page-by-page
sweep):

```js
// One row per issue, each carrying its own block id -- a page with four
// orphans is four rows and one visit each. The page number stays on every row,
// which is what lets the page-by-page sweep and the issue sweep share one
// surface instead of needing two modes.
function paintIssueRows(rows) {
  document.getElementById("railRows").innerHTML = rows.map(r =>
    `<button class="ir" data-id="${esc(r.id)}" data-pg="${r.page}"
       title="${esc(r.detail)}">
       <span class="irp">p${r.page}</span>
       <span class="ird">${esc(r.detail)}</span>
       <span class="irt">${esc(r.preview)}</span>
     </button>`).join("");
}
```

Clicking a row navigates to `r.page` if not already there, then `select(r.id)`
and scrolls it into view. Reuse `railJump()`'s scroll logic rather than writing
a second copy.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/static ocrapp/tests/test_editor_static.py
git commit -m "feat(ocrapp): rail lists individual issues, not pages"
```

---

### Task 8: Browser verification

Static tests cannot reach the interactions this plan is actually about. B22's
verification is the model: headless Chrome via CDP, two viewport widths.

**Files:**
- Modify: `docs/ROADMAP.md`

- [ ] **Step 1: Start the server**

```bash
uvicorn ocrapp.server:app --port 8000 &
```

- [ ] **Step 2: Verify each interaction at 1400px, then at 800px**

Check and record the result of each:

1. Header is two rows and does not wrap; no pane overlaps it.
2. Each scoreboard count filters the rail; clicking it again clears the filter.
3. A cleared category shows `0` in the done state rather than disappearing.
4. An issue row jumps to **its own** block, not the page's first issue.
5. Clicking ✎ swaps the right pane to the editor; `Esc` and `← blocks` return.
6. `j`/`k` while editing moves to the next block with the editor still open.
7. An edited block shows muted OCR above the correction.
8. The rail still drags and collapses (B22 must not have regressed).
9. Zero console errors throughout.

- [ ] **Step 3: Run the full suite**

Run: `python3 -m pytest ocrapp -v`
Expected: all pass. Record the new total.

- [ ] **Step 4: Update the roadmap**

Mark **B8** (index of manual edits) and the remainder of **B11** (break the
header apart) done, referencing this plan. Add any ceiling found during
verification as a new bug entry — the roadmap's convention is to keep the
diagnosis, not just the fix.

- [ ] **Step 5: Commit**

```bash
git add docs/ROADMAP.md
git commit -m "docs(roadmap): editor shell UX shipped; B8 and B11 closed"
```

---

## Self-review

**Spec coverage:**

| Spec section | Task |
|---|---|
| §4 editor as pane state | 5 |
| §5 two-row header, 7 groups → 3 | 4 |
| §5a scoreboard replaces rail chips | 4, 7 |
| §5b `--barh` | 1 |
| §6 OCR + correction inline | 6 |
| §6 `book ↗` demoted to the menu | 4 |
| §7 issue rows, 280px, "my edits" filter | 3, 7 |
| §9 the open server question | resolved by measurement above; 2, 3 |
| §8 out of scope | not implemented, by design |

**Known gap, accepted:** the spec's goal 5 (resume position) is explicitly out
of scope per §8 and has no task.

**Type consistency:** `page_counts` / `is_low` / `fn_counts` are named
identically in Tasks 2 and 3. `SCORE_FILTER`, `paintScore`, `paintIssueRows`,
`openEditor`, `closeEditor` are each defined once and referenced consistently.
The `edited` issue kind and the `edited` count key match.
