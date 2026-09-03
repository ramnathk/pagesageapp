# Manual Footnote Linking Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a human link an orphaned footnote to the body block that cites it, by pasting the note's block id, and place the resulting `[^N]` marker by ordinary text editing.

**Architecture:** A machine-normalized text layer (`parsed_content`) is added to the block registry at ingest, rewriting OCR superscript markers to typeable `[^N]` syntax. Human links are stored in `annotations.json` as `footnote_links` on the body block and applied as a read-time overlay — never baked into the derived registry. Two existing fields are renamed first so all three text layers are named for the layer they belong to.

**Tech Stack:** Python 3 / FastAPI / pytest (backend), vanilla ES modules with no build step (frontend), plain JSON on disk for both registry and annotations.

**Spec:** [`docs/superpowers/specs/2026-09-02-manual-footnote-linking-design.md`](../specs/2026-09-02-manual-footnote-linking-design.md)

## Global Constraints

- **The OCR input is immutable.** Never write to `books/*/pages/*/page-metadata.json`. Every derived value goes in `blocks.json`; every human value goes in `annotations.json`.
- **`annotations.json` is the only irreplaceable artifact.** It is committed. Never add it to `.gitignore` — `ocrapp/tests/test_gitignore.py` guards this and must keep passing.
- **Publication is an allowlist.** The real gate is the hardcoded key set of the
  `unit` dict built in `build_site.reflow()` — a field not copied in there cannot
  reach the site. `PUBLIC_FIELDS` (`build_site.py:20`) *documents* that intent but
  has no consumer, so changing it protects nothing. `footnote_links` and `flagged`
  are editor state: keep them out of the `unit` dict, and out of `PUBLIC_FIELDS`.
  (Corrected 2026-09-02: an earlier draft claimed `PUBLIC_FIELDS` was enforcing.)
- **No new dependencies.** No build step for the frontend; `ocrapp/static/app.js` is served as-is.
- **Never interpolate user-controlled text into markup.** Assign via `.value` / `.textContent`; `ocrapp/tests/test_editor_static.py` guards this.
- **Marker notation:** `[^N]`, N being 1–2 digits. Parsed by the regex `\[\^(\d{1,2})\]`.
- Run all tests with `python3 -m pytest ocrapp -v`. **Seven** failures are pre-existing and environment-only: 2 LFS/pdftoppm, and 5 in `test_editor_static.py` where Node emits ANSI colour codes the assertions do not strip. Ignore those seven; every other test must pass.

---

### Task 1: Rename the two text fields to name their layers

Renames `content` → `ocr_content` in the registry and `text` → `human_edited_content` in the annotations. Done first so every later task is written in the final vocabulary. Pure rename: no behaviour changes.

**Files:**
- Modify: `ocrapp/blocks.py:52` (the `"content"` key written into each record)
- Modify: `ocrapp/build_site.py:20,24,43,49,79,81,150,170,174,183,270`
- Modify: `ocrapp/static/app.js:405,543` and wherever `b.content` is read
- Modify: `ocrapp/tests/test_blocks.py`, `test_build_site.py`, `test_server.py`
- Note: `ocrapp/footnotes.py` reads `block["content"]` from **OCR metadata**, not from the registry — those stay `content` and must NOT be renamed.

**Interfaces:**
- Consumes: nothing.
- Produces: registry block records with key `ocr_content`; annotation records with key `human_edited_content`. Every later task uses these names.

- [ ] **Step 1: Find every reader, separating registry from OCR metadata**

```bash
grep -rn '"content"\|\.content\b\|\[.content.\]' ocrapp/*.py ocrapp/static/app.js ocrapp/tests/*.py
grep -rn '"text"\|\.text\b\|a\.text\|get("text")' ocrapp/*.py ocrapp/static/app.js ocrapp/tests/*.py
```

The distinction that matters: `footnotes.py` and `layout.py` take raw Mistral
blocks (`meta["blocks"]`), whose key is `content` and stays `content`.
`blocks.py` *writes* the registry record — that key becomes `ocr_content`.

- [ ] **Step 2: Write the failing test**

```python
# ocrapp/tests/test_blocks.py
def test_record_uses_ocr_content_key(book_dir):
    from ocrapp.blocks import build_registry
    reg = build_registry(book_dir, "kalikapurana")
    blk = reg["pages"]["1"]["blocks"][0]
    assert "ocr_content" in blk, "registry names the OCR layer explicitly"
    assert "content" not in blk, "bare `content` is ambiguous once parsed_content exists"
```

- [ ] **Step 3: Run it and watch it fail**

Run: `python3 -m pytest ocrapp/tests/test_blocks.py::test_record_uses_ocr_content_key -v`
Expected: FAIL — `assert 'ocr_content' in blk`

- [ ] **Step 4: Rename the registry key**

In `ocrapp/blocks.py`, inside `build_page_records()`:

```python
            "ocr_content": b["content"],          # b is a raw Mistral block
            "content_hash": _content_hash(b["content"]),
```

- [ ] **Step 5: Rename the annotation key across its readers**

`ocrapp/build_site.py` — note `PUBLIC_FIELDS` and `_JOINABLE` both carry the name:

```python
PUBLIC_FIELDS = ("human_edited_content", "unit_type", "language", "script")
```

**Do NOT rename `_JOINABLE`.** It reads `_JOINABLE = {"text"}` and stays that
way: it is compared against `unit["type"]`, an OCR block *type* value
("text"/"title"/"table"), not against an annotation field name. Renaming it
silently breaks cross-page hyphen rejoining. (Corrected 2026-09-02 after an
implementer caught the error in this plan's first draft.)

In `reflow()`, the unit dict keeps its own internal key `text` (it is a
rendering structure, not storage) but reads the renamed annotation:

```python
            text = a.get("human_edited_content") or b["ocr_content"]
```

In `ocrapp/static/app.js`:

```javascript
  F.text.value = a.human_edited_content ?? "";
```

```javascript
  F.text.addEventListener("blur", () =>
    saveField({ human_edited_content: F.text.value || null }));
```

- [ ] **Step 6: Rename the two silent readers in `app.js`**

These two break *quietly* if missed — nothing throws, the app just stops
counting edits and stops flagging blocks as human-touched:

`annotated()` (`app.js:278`) decides whether a block counts as human-edited,
which drives the page rail's `ann` count:

```javascript
function annotated(a) {
  return !!(a && (a.human_edited_content || a.unit_type || a.language
                  || a.notes || a.skip));
}
```

and `ocrTextOf()`'s placeholder source, plus any `b.content` read in
`blockContent()` / `pageSection()` — those now read `b.ocr_content`.

```bash
grep -n "\.text\b\|\.content\b" ocrapp/static/app.js
```

- [ ] **Step 7: Rename in `annotations.py`'s prefill**

`defaults_for()` returns a `text` key that must match the stored name:

```python
    return {
        "human_edited_content": None,
        "unit_type": _TYPE_PREFILL.get(block["type"]),
        "language": None,
        "script": block.get("script"),
        "skip": block["type"] == "header",
        "notes": "",
    }
```

- [ ] **Step 8: Run the full suite**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS, except the two pre-existing LFS failures. Fix any test that
still asserts the old key names — `test_blocks.py:20` asserts
`first["content"].startswith("# INTRODUCTION")` and is one of them.

- [ ] **Step 9: Migrate out-of-repo annotation files**

The fixture's `annotations.json` has zero records, so it needs nothing. Real
books outside the repo may have records. This one-shot rewrites the key only:

```python
# scripts/rename_annotation_keys.py
"""One-shot: text -> human_edited_content in an annotations.json.

Idempotent; run once per book directory outside this repo.
"""
import json, sys
from pathlib import Path

for p in map(Path, sys.argv[1:]):
    data = json.loads(p.read_text(encoding="utf-8"))
    n = 0
    for rec in data.values():
        if "text" in rec:
            rec["human_edited_content"] = rec.pop("text")
            n += 1
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8")
    print(f"{p}: renamed {n} records")
```

- [ ] **Step 10: Commit**

```bash
git add ocrapp scripts/rename_annotation_keys.py
git commit -m "refactor(ocrapp): name the text layers for the layers they are

content -> ocr_content, text -> human_edited_content. A third text layer
is about to land; two of the three being named for neither of them is how
the confusion gets rebuilt. footnotes.py keeps `content` -- it reads raw
Mistral blocks, not registry records."
```

---

### Task 2: Superscript → `[^N]` conversion

The deterministic rewrite that produces parsed-content. Pure function, no I/O.

**Files:**
- Modify: `ocrapp/footnotes.py` (add `to_bracket_notation`, `bracket_markers`)
- Test: `ocrapp/tests/test_footnotes.py`

**Interfaces:**
- Consumes: `marker_digits(content) -> list[tuple[int, int]]` (exists).
- Produces:
  - `to_bracket_notation(content: str) -> str` — superscripts rewritten to `[^N]`.
  - `bracket_markers(text: str) -> list[tuple[int, int]]` — `[(char_offset, n)]` for `[^N]` tokens, same shape as `marker_digits()`.

- [ ] **Step 1: Write the failing tests**

```python
# ocrapp/tests/test_footnotes.py
import glob, json
from ocrapp.footnotes import (marker_digits, to_bracket_notation,
                              bracket_markers, _SUP)


def test_converts_a_single_marker():
    assert to_bracket_notation("dharma³ and") == "dharma[^3] and"


def test_converts_multi_digit_runs():
    # Adjacent superscripts are one marker: 1 then 2 reads as 12, not 1 and 2.
    assert to_bracket_notation("x¹²y") == "x[^12]y"


def test_leaves_unmarked_text_alone():
    assert to_bracket_notation("1.1 In the religious tradition") == \
        "1.1 In the religious tradition"


def test_bracket_markers_round_trips_marker_digits():
    src = "a³b⁵c"
    nums = [n for _, n in marker_digits(src)]
    got = [n for _, n in bracket_markers(to_bracket_notation(src))]
    assert got == nums == [3, 5]


def test_bracket_markers_ignores_ordinary_brackets():
    assert bracket_markers("see [3] and [^4]") == [(12, 4)]


def test_whole_fixture_converts_losslessly():
    """Every marker preserved, and no other character disturbed.

    This is the guarantee the design rests on: conversion is a mechanical
    rewrite of the same scan that already drives geometric linking, not an
    inference. If this fails, parsed-content cannot be trusted as a baseline.
    """
    seen = 0
    for p in sorted(glob.glob("books/kalikapurana/pages/page-*/page-metadata.json")):
        for b in json.loads(open(p, encoding="utf-8").read())["blocks"]:
            src = b["content"]
            found = marker_digits(src)
            if not found:
                assert to_bracket_notation(src) == src
                continue
            seen += len(found)
            out = to_bracket_notation(src)
            assert [n for _, n in bracket_markers(out)] == [n for _, n in found]
            # Strip markers from both sides: the remainder must be identical.
            import re
            assert re.sub(r"\[\^\d{1,2}\]", "", out) == \
                "".join(ch for ch in src if ch not in _SUP)
    assert seen == 24, f"fixture is known to hold 24 markers, found {seen}"
```

- [ ] **Step 2: Run them and watch them fail**

Run: `python3 -m pytest ocrapp/tests/test_footnotes.py -v -k "bracket or convert or fixture"`
Expected: FAIL — `ImportError: cannot import name 'to_bracket_notation'`

- [ ] **Step 3: Implement both functions**

Add to `ocrapp/footnotes.py`:

```python
# The human-editable spelling of a marker. Superscripts cannot be typed on an
# ordinary keyboard, and a human has to be able to place these by hand; `[^3]`
# is also Pandoc/Obsidian footnote syntax, so the Markdown corpus renders it.
_BRACKET = re.compile(r"\[\^(\d{1,2})\]")


def to_bracket_notation(content: str) -> str:
    """OCR superscript markers rewritten as `[^N]`.

    Deterministic: it reuses marker_digits(), the same scan that drives
    geometric linking. Text without markers is returned unchanged.
    """
    out = []
    last = 0
    for pos, n in marker_digits(content):
        run = 0
        while pos + run < len(content) and content[pos + run] in _SUP:
            run += 1
        out.append(content[last:pos])
        out.append(f"[^{n}]")
        last = pos + run
    out.append(content[last:])
    return "".join(out)


def bracket_markers(text: str) -> list[tuple[int, int]]:
    """[(char_offset, n)] per `[^N]` token, in text order.

    The bracket-notation counterpart of marker_digits(), and deliberately the
    same shape so both can feed the same rendering path.
    """
    return [(m.start(), int(m.group(1))) for m in _BRACKET.finditer(text)]
```

- [ ] **Step 4: Run them and watch them pass**

Run: `python3 -m pytest ocrapp/tests/test_footnotes.py -v`
Expected: PASS, including `test_whole_fixture_converts_losslessly` with 24 markers.

- [ ] **Step 5: Commit**

```bash
git add ocrapp/footnotes.py ocrapp/tests/test_footnotes.py
git commit -m "feat(ocrapp): convert OCR superscript markers to [^N] notation

Verified lossless over the whole fixture: 16 blocks, 24 markers, every
marker preserved in number and order, and the surrounding text identical
once markers are stripped from both sides."
```

---

### Task 3: `parsed_content` in the registry

**Files:**
- Modify: `ocrapp/blocks.py:36-72` (`build_page_records`)
- Test: `ocrapp/tests/test_blocks.py`

**Interfaces:**
- Consumes: `to_bracket_notation()` from Task 2; `ocr_content` from Task 1.
- Produces: every registry block record carries `parsed_content: str`.

- [ ] **Step 1: Write the failing test**

```python
# ocrapp/tests/test_blocks.py
def test_parsed_content_uses_bracket_notation(book_dir):
    from ocrapp.blocks import build_registry
    reg = build_registry(book_dir, "kalikapurana")
    blocks = [b for p in reg["pages"].values() for b in p["blocks"]]
    marked = [b for b in blocks if "[^" in b["parsed_content"]]
    assert marked, "the fixture has markers; some block must carry one"
    for b in marked:
        assert "³" not in b["parsed_content"] or "[^3]" in b["parsed_content"]


def test_parsed_content_equals_ocr_content_when_unmarked(book_dir):
    from ocrapp.blocks import build_registry
    reg = build_registry(book_dir, "kalikapurana")
    for p in reg["pages"].values():
        for b in p["blocks"]:
            if "[^" not in b["parsed_content"]:
                assert b["parsed_content"] == b["ocr_content"]
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_blocks.py -v -k parsed_content`
Expected: FAIL — `KeyError: 'parsed_content'`

- [ ] **Step 3: Add the field**

In `ocrapp/blocks.py`, import it and add one key to the record dict:

```python
from .footnotes import link_page, to_bracket_notation
```

```python
            "ocr_content": b["content"],
            # The machine-normalized baseline a human edit forks from: same
            # text, markers in a notation a keyboard can produce. Derived, so
            # it is rebuilt at every ingest -- but committed, so a rebuild that
            # changes it is a reviewable diff rather than a silent mutation.
            "parsed_content": to_bracket_notation(b["content"]),
```

- [ ] **Step 4: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_blocks.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ocrapp/blocks.py ocrapp/tests/test_blocks.py
git commit -m "feat(ocrapp): add parsed_content, the baseline a human edit forks from"
```

---

### Task 4: Commit `blocks.json`

Implements R1 of the Cloudflare hosting design, which already supersedes the
current `.gitignore` rule. Needed here so a re-ingest that changes any block's
parsed-content is reviewable rather than silent.

**Files:**
- Modify: `.gitignore:78,94`
- Modify: `ocrapp/tests/test_gitignore.py:44-48`
- Add: `books/kalikapurana/blocks.json`, `books/kalikapurana-noconf/blocks.json`

- [ ] **Step 1: Invert the guard test**

In `ocrapp/tests/test_gitignore.py`, replace `test_derived_artifacts_are_ignored`:

```python
def test_registry_is_tracked(repo_root):
    """blocks.json is committed, per the Cloudflare hosting design (R1).

    It now carries parsed_content -- the baseline every human edit diverges
    from. Ignoring it would let a re-ingest change that baseline invisibly,
    underneath annotations that no longer match what they were written against.
    """
    book = "books/kalikapurana"
    assert not _ignored(repo_root, f"{book}/blocks.json")
    r = subprocess.run(["git", "ls-files", "--error-unmatch", f"{book}/blocks.json"],
                       cwd=repo_root, capture_output=True)
    assert r.returncode == 0, "blocks.json exists but is not tracked -- commit it"


def test_scan_output_is_still_ignored(repo_root):
    """The rendered page images stay out: large, binary, and rebuildable."""
    assert _ignored(repo_root, "books/kalikapurana/_scan/page-1.png")
    assert _ignored(repo_root, "site/index.html")
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_gitignore.py -v`
Expected: FAIL — `assert not _ignored(...)` for `blocks.json`

- [ ] **Step 3: Un-ignore it**

In `.gitignore`, delete the `**/blocks.json` line (94) and correct the comment
at line 78 so it no longer claims blocks.json is ignored:

```
#   ignored:    _scan/  — regenerable page images, covered below
#   committed:  blocks.json, annotations.json
```

- [ ] **Step 4: Regenerate and commit both registries**

```bash
python3 -c "
from ocrapp.blocks import build_registry, write_registry
for slug in ('kalikapurana', 'kalikapurana-noconf'):
    d = f'books/{slug}'
    write_registry(d, build_registry(d, slug))
    print('rebuilt', d)
"
```

- [ ] **Step 5: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_gitignore.py -v`
Expected: PASS — but only after `git add`, since the tracked check reads the index.

- [ ] **Step 6: Commit**

```bash
git add .gitignore ocrapp/tests/test_gitignore.py books/*/blocks.json
git commit -m "chore(ocrapp): commit blocks.json, per the hosting design's R1

It now carries parsed_content, the baseline human edits fork from. A
re-ingest that changes it must be a reviewable diff, not a silent
mutation under annotations written against the old text."
```

---

### Task 5: `footnote_links` overlay, server-side

Applies human links at read time and generates **both** directions.

**Files:**
- Create: `ocrapp/manual_links.py`
- Modify: `ocrapp/server.py:52-81` (`get_page`), `:157-181` (`preview_book`)
- Test: `ocrapp/tests/test_manual_links.py`

**Interfaces:**
- Consumes: registry page dicts; `annotations.load()`.
- Produces: `apply_links(blocks: list[dict], stored: dict) -> list[dict]` —
  returns blocks with overlay entries merged into `footnote_refs` and
  `footnote_markers`. Pure; does not mutate its arguments.

- [ ] **Step 1: Write the failing tests**

```python
# ocrapp/tests/test_manual_links.py
"""The overlay: human links applied at read time, never baked into blocks.json.

The registry is rebuilt at every ingest, so a link written into it would be
destroyed. These tests pin both that it is applied and that it is reciprocal.
"""
from ocrapp.manual_links import apply_links


def _blocks():
    return [
        {"id": "b-p1-003", "type": "text", "parsed_content": "dharma and"},
        {"id": "b-p1-019", "type": "references", "parsed_content": "3. Visnu-P 2.",
         "footnote_n": 3},
    ]


def test_link_adds_a_ref_to_the_body_block():
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    refs = out[0]["footnote_refs"]
    assert refs == [{"n": 3, "target": "b-p1-019", "manual": True}]


def test_link_adds_the_backlink_to_the_note():
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    assert out[1]["footnote_markers"] == ["b-p1-003"]


def test_overlay_does_not_mutate_the_registry_blocks():
    src = _blocks()
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    apply_links(src, stored)
    assert "footnote_refs" not in src[0], "the registry must stay pristine"


def test_manual_links_extend_rather_than_replace_computed_ones():
    blocks = _blocks()
    blocks[0]["footnote_refs"] = [{"n": 1, "pos": 4, "target": "b-p1-011"}]
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(blocks, stored)
    assert len(out[0]["footnote_refs"]) == 2
    assert out[0]["footnote_refs"][0]["n"] == 1


def test_a_moved_target_is_flagged_stale_not_dropped():
    """A re-OCR can shift source_index, so an id can come to name a new block.

    The link is the human's judgment; the app detects that it no longer lands
    where it was made, and says so. Dropping it on a heuristic would discard
    work nobody can reconstruct.
    """
    blocks = _blocks()
    blocks[1]["content_hash"] = "sha1:ffffffffffff"
    stored = {"b-p1-003": {"footnote_links": [
        {"target": "b-p1-019", "n": 3, "target_hash": "sha1:000000000000"}]}}
    out = apply_links(blocks, stored)
    ref = out[0]["footnote_refs"][0]
    assert ref["target"] == "b-p1-019", "still linked"
    assert ref["stale"] is True


def test_a_matching_hash_is_not_stale():
    blocks = _blocks()
    blocks[1]["content_hash"] = "sha1:abc123abc123"
    stored = {"b-p1-003": {"footnote_links": [
        {"target": "b-p1-019", "n": 3, "target_hash": "sha1:abc123abc123"}]}}
    out = apply_links(blocks, stored)
    assert "stale" not in out[0]["footnote_refs"][0]


def test_a_link_without_a_hash_is_never_stale():
    """Links written before target_hash existed must not all light up."""
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    assert "stale" not in out[0]["footnote_refs"][0]


def test_a_target_on_another_page_is_left_for_the_caller():
    """Cross-page is the normal case, so a missing target is not an error.

    Page 6's orphan marker has no uncited note on page 6 at all. The backlink
    simply cannot be written when the note is not in this page's block list.
    """
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p9-001", "n": 7}]}}
    out = apply_links(_blocks(), stored)
    assert out[0]["footnote_refs"] == [{"n": 7, "target": "b-p9-001", "manual": True}]
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_manual_links.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'ocrapp.manual_links'`

- [ ] **Step 3: Implement the overlay**

```python
# ocrapp/manual_links.py
"""Human footnote links, applied over the computed ones at read time.

Geometry recovers most marker/note pairs, but not all: OCR drops a marker when
it sits over a Devanagari matra, and no amount of matching recovers a character
that was never transcribed. Those pairs are made by hand, stored in
annotations.json, and merged in here.

They are never written into blocks.json. That file is rebuilt at every ingest,
so a link baked into it would be destroyed by the next run.
"""
from __future__ import annotations
import copy


def apply_links(blocks: list[dict], stored: dict) -> list[dict]:
    """`blocks` with human links merged into both directions of the relation.

    Pure: the registry's own dicts are copied, never mutated, so a caller that
    holds the parsed registry is unaffected.

    A target that is not in `blocks` is normal, not an error -- the note often
    sits on another page, which is exactly the case manual linking exists for.
    The forward ref is still written; only the backlink has nowhere to go.
    """
    out = [copy.deepcopy(b) for b in blocks]
    by_id = {b["id"]: b for b in out}
    for block_id, rec in stored.items():
        src = by_id.get(block_id)
        if src is None:
            continue
        for link in rec.get("footnote_links") or []:
            target, n = link.get("target"), link.get("n")
            if not target or n is None:
                continue
            # `manual: True` so the UI can distinguish a hand-made pairing from
            # a geometric one; downstream logic treats them identically.
            entry = {"n": n, "target": target, "manual": True}
            note = by_id.get(target)
            # A hash mismatch means the id now names a different block than the
            # one that was linked -- a re-OCR shifted source_index. Flag it for
            # a human; never drop the link, which is a judgment we cannot redo.
            want = link.get("target_hash")
            if want and note is not None and note.get("content_hash") != want:
                entry["stale"] = True
            src.setdefault("footnote_refs", []).append(entry)
            if note is not None:
                note.setdefault("footnote_markers", []).append(block_id)
    return out
```

- [ ] **Step 4: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_manual_links.py -v`
Expected: PASS (6 tests)

- [ ] **Step 5: Wire it into the two read paths**

`ocrapp/server.py`, in `get_page()` — apply before the annotation merge:

```python
    stored = ann.load(b.ocr_dir)
    linked = apply_links(page["blocks"], stored)
    blocks = [
        {**blk, "annotation": {**ann.prefill_of(blk),
                               **stored.get(blk["id"], {})}}
        for blk in linked
    ]
```

and in `preview_book()`, where the whole book is reflowed:

```python
    stored = ann.load(b.ocr_dir)
    for page in registry["pages"].values():
        page["blocks"] = apply_links(page["blocks"], stored)
```

with the import at the top:

```python
from .manual_links import apply_links
```

- [ ] **Step 6: Test the served page carries the link**

```python
# ocrapp/tests/test_server.py
def test_get_page_applies_manual_links(book_dir, tmp_path):
    """A hand-made link must reach the editor the same way a computed one does."""
    from ocrapp import annotations as ann
    body, note = "kalikapurana-p6-002", "kalikapurana-p1-011"
    # Write to the real fixture dir, then restore -- the module-level `client`
    # reads books.yaml, and annotations.json is the committed artifact.
    before = ann.load(book_dir)
    try:
        ann.save(book_dir, {body: {"footnote_links": [{"target": note, "n": 5}]}})
        r = client.get("/api/books/kalikapurana/pages/6")
    finally:
        ann.save(book_dir, before)
    assert r.status_code == 200
    blk = next(b for b in r.json()["blocks"] if b["id"] == body)
    assert any(x.get("target") == note for x in blk["footnote_refs"])
```

- [ ] **Step 7: Run the full suite**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS apart from the two pre-existing LFS failures.

- [ ] **Step 8: Commit**

```bash
git add ocrapp/manual_links.py ocrapp/server.py ocrapp/tests/
git commit -m "feat(ocrapp): apply human footnote links as a read-time overlay

Never baked into blocks.json, which is rebuilt at every ingest. A target
on another page is normal rather than an error -- that is the case manual
linking exists for."
```

---

### Task 6: Render `[^N]` markers on the built site

`_with_markers()` bails when the marker count differs from the ref count, so a
hand-placed `[^3]` would silently drop **every** marker in its block. This task
teaches it bracket notation.

**Files:**
- Modify: `ocrapp/build_site.py:119-145` (`_with_markers`), `:150` (`_render_unit`)
- Test: `ocrapp/tests/test_build_site.py`

**Interfaces:**
- Consumes: `bracket_markers()` from Task 2.
- Produces: `_with_markers(escaped, refs, bracket=False)` — the existing
  superscript path is unchanged when `bracket=False`.

- [ ] **Step 1: Write the failing tests**

```python
# ocrapp/tests/test_build_site.py
def test_bracket_marker_renders_as_a_linked_superscript():
    from ocrapp.build_site import _with_markers
    out = _with_markers("dharma[^3] and", [{"n": 3, "target": "b-p1-019"}],
                        bracket=True)
    assert '<sup class="fnm"><a href="#b-p1-019">3</a></sup>' in out
    assert "[^3]" not in out, "the notation is editing syntax, not output"


def test_other_markers_survive_alongside_a_manual_one():
    """The regression this whole task exists to prevent.

    _with_markers() abandons the block when counts disagree, so a hand-added
    marker the refs list did not know about used to blank every marker in the
    block -- including the correct, computed ones.
    """
    from ocrapp.build_site import _with_markers
    refs = [{"n": 2, "target": "b-1"}, {"n": 4, "target": "b-2"}]
    out = _with_markers("a[^2]b[^4]c", refs, bracket=True)
    assert 'href="#b-1"' in out and 'href="#b-2"' in out


def test_unlinked_bracket_marker_renders_without_a_link():
    from ocrapp.build_site import _with_markers
    out = _with_markers("x[^9]", [{"n": 9}], bracket=True)
    assert '<sup class="fnm">9</sup>' in out
    assert "<a" not in out


def test_superscript_path_is_untouched():
    from ocrapp.build_site import _with_markers
    out = _with_markers("dharma³", [{"n": 3, "target": "t"}])
    assert '<sup class="fnm"><a href="#t">³</a></sup>' in out
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_build_site.py -v -k marker`
Expected: FAIL — `_with_markers() got an unexpected keyword argument 'bracket'`

- [ ] **Step 3: Teach it both notations**

In `ocrapp/build_site.py`:

```python
from .footnotes import bracket_markers, marker_digits
```

```python
def _with_markers(escaped: str, refs, bracket: bool = False) -> str:
    """Wrap each footnote marker in the already-escaped text.

    Two notations, chosen by the layer the string came from: `[^3]` for text a
    human has edited (or the parsed baseline), a superscript glyph for raw OCR
    content. Both scans return the same shape, so one loop serves both.

    Re-scans the escaped string rather than trusting stored offsets: escaping
    leaves both notations alone but shifts positions ("&" -> "&amp;").
    """
    found = bracket_markers(escaped) if bracket else marker_digits(escaped)
    if not found or len(found) != len(refs):
        return escaped
    out = []
    last = 0
    for (pos, n), ref in zip(found, refs):
        # A bracket token is `[^` + digits + `]`; a superscript run is just the
        # digits. The rendered glyph is the bare number either way.
        width = len(f"[^{n}]") if bracket else len(str(n))
        glyph = str(n) if bracket else escaped[pos:pos + width]
        out.append(escaped[last:pos])
        target = ref.get("target")
        if target:
            out.append(f'<sup class="fnm"><a href="#{html.escape(target, quote=True)}">'
                       f"{glyph}</a></sup>")
        else:
            # Unlinked on purpose: OCR dropped the note. Guessing here is the
            # failure mode spec section 6a rejected.
            out.append(f'<sup class="fnm">{glyph}</sup>')
        last = pos + width
    out.append(escaped[last:])
    return "".join(out)
```

- [ ] **Step 4: Select the notation in `_render_unit`**

The unit's text is bracket notation whenever it came from parsed-content or a
human edit — which, after Task 3, is always. Pass the flag explicitly:

```python
    body = html.escape(text)
    if unit.get("footnote_refs"):
        body = _with_markers(body, unit["footnote_refs"], bracket=True)
```

and in `reflow()`, read the parsed baseline rather than the raw OCR text:

```python
            text = a.get("human_edited_content") or b["parsed_content"]
```

- [ ] **Step 5: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_build_site.py -v`
Expected: PASS

- [ ] **Step 6: Verify a real built page still has its markers**

```bash
python3 -m ocrapp.build_site && grep -c 'class="fnm"' site/kalikapurana/index.html
```

Expected: a non-zero count, and no `[^` anywhere in the output:

```bash
grep -c '\[\^' site/kalikapurana/index.html   # expect 0
```

- [ ] **Step 7: Commit**

```bash
git add ocrapp/build_site.py ocrapp/tests/test_build_site.py
git commit -m "feat(ocrapp): render [^N] markers, keeping the superscript path

_with_markers() abandons a block when marker and ref counts disagree, so
a hand-placed marker used to blank every marker in its block, including
the correctly computed ones."
```

---

### Task 7: The link list in the editor rail

`+` adds a row, pasting a note id fills its read-only `N` and appends `[^N]` to
the text area, `−` removes both the row and its token.

**Files:**
- Modify: `ocrapp/static/index.html` (markup after the text area)
- Modify: `ocrapp/static/app.js` (`paintFnPanel`, new handlers)
- Modify: `ocrapp/static/app.css` (row layout)
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: `saveField()` (exists), `SCORES` (exists, the served record by id),
  `footnote_links` from Task 5.
- Produces: DOM ids `edLinkAdd` (button) and `edLinks` (row container); each row
  is `.edlink` holding `input.edlink-id`, `span.edlink-n`, `button.edlink-del`.

- [ ] **Step 1: Write the failing tests**

```python
# ocrapp/tests/test_editor_static.py
def test_link_list_markup_exists(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="edLinks"' in html
    assert 'id="edLinkAdd"' in html


def test_link_row_never_interpolates_the_pasted_id(repo_root):
    """A block id is user-controlled: it arrives by paste.

    Every other field in this editor assigns via .value/.textContent for the
    same reason; a row built with innerHTML would be the one hole.
    """
    body = _block_at(_js(repo_root), "function addLinkRow")
    assert "innerHTML" not in body, "build the row with createElement, not innerHTML"


def test_number_is_rendered_not_typed(repo_root):
    """N comes from the pasted note, never from the human."""
    body = _block_at(_js(repo_root), "function addLinkRow")
    assert "edlink-n" in body
    assert 'createElement("span")' in body, "the number is a label, not an input"
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -v -k link`
Expected: FAIL — `assert 'id="edLinks"' in html`

- [ ] **Step 3: Add the markup**

In `ocrapp/static/index.html`, directly after the text-area field group and
before the read-only footnotes panel:

```html
      <div class="edf">
        <div class="edlbl">cites footnotes
          <button id="edLinkAdd" class="edbtn" title="paste a footnote block id">+</button>
        </div>
        <div id="edLinks"></div>
      </div>
```

- [ ] **Step 4: Implement the rows**

In `ocrapp/static/app.js`:

```javascript
// Manual footnote links. The human works from the body block and pastes the
// id of the note it cites -- ids are click-to-copy in both panes, so a note
// two pages back is as reachable as one in view. N is never typed: it is read
// from the pasted note and shown read-only.
function linksOf(id) {
  return (ANN[id] && ANN[id].footnote_links) || [];
}

function addLinkRow(link) {
  const row = document.createElement("div");
  row.className = "edlink";
  const inp = document.createElement("input");
  inp.className = "edlink-id";
  inp.placeholder = "paste footnote block id";
  inp.value = link ? link.target : "";
  if (link && link.target_hash) row.dataset.hash = link.target_hash;
  const num = document.createElement("span");
  num.className = "edlink-n";
  num.textContent = link ? "[^" + link.n + "]" : "";
  const del = document.createElement("button");
  del.className = "edlink-del";
  del.textContent = "−";
  del.title = "remove this link and its marker";
  row.append(inp, num, del);
  document.getElementById("edLinks").append(row);
  inp.addEventListener("change", () => resolveLink(row));
  del.addEventListener("click", () => removeLink(row));
  return row;
}

// A pasted id is only a link if it names a footnote. Rejecting is better than
// guessing: a wrong pairing is worse than no pairing, and silently accepting
// a body block's id would put a marker on text that never had one.
function resolveLink(row) {
  const inp = row.querySelector(".edlink-id");
  const num = row.querySelector(".edlink-n");
  const id = inp.value.trim();
  const b = SCORES[id];
  if (!id) return;
  if (!b) return toast("no block with that id on a loaded page");
  if (b.type !== "references" || b.footnote_n == null)
    return toast("that block is not a numbered footnote");
  num.textContent = "[^" + b.footnote_n + "]";
  // Pin the target's content hash so a later re-OCR that moves block ids is
  // detectable rather than silent (spec 3.2).
  row.dataset.hash = b.content_hash || "";
  // Provisional position: the app knows the number, not the place. Appending
  // at the end and letting the human move it beats guessing a position.
  if (!F.text.value) F.text.value = SCORES[SEL].parsed_content;
  F.text.value = F.text.value.trimEnd() + "[^" + b.footnote_n + "]";
  commitLinks();
}

function removeLink(row) {
  const n = (row.querySelector(".edlink-n").textContent.match(/\d+/) || [])[0];
  row.remove();
  // Strip the token too. Left behind, it would out-number the refs list and
  // _with_markers() would abandon every marker in the block.
  if (n) F.text.value = F.text.value.replace("[^" + n + "]", "");
  commitLinks();
}

function commitLinks() {
  const links = [...document.querySelectorAll("#edLinks .edlink")].map(r => {
    const l = {
      target: r.querySelector(".edlink-id").value.trim(),
      n: Number((r.querySelector(".edlink-n").textContent.match(/\d+/) || [0])[0]),
    };
    if (r.dataset.hash) l.target_hash = r.dataset.hash;
    return l;
  }).filter(l => l.target && l.n);
  saveField({
    footnote_links: links.length ? links : null,
    human_edited_content: F.text.value || null,
  });
}
```

Wire the `+` button once, beside the other one-time listeners:

```javascript
  document.getElementById("edLinkAdd")
    .addEventListener("click", () => addLinkRow(null));
```

and repaint the rows when a block is selected, inside `paintFnPanel(id)`:

```javascript
  const host = document.getElementById("edLinks");
  host.textContent = "";
  linksOf(id).forEach(addLinkRow);
```

- [ ] **Step 5: Show a stale link**

Detection is pointless if it is invisible. In `paintFnPanel()`, where the rows
are repainted, mark any row whose served ref carries `stale`:

```javascript
  // A link the overlay flagged: the id now names a different block than the
  // one that was linked. The human re-pairs it; the app does not guess.
  const stale = new Set(((SCORES[id] || {}).footnote_refs || [])
    .filter(r => r.stale).map(r => r.target));
  linksOf(id).forEach(l => {
    const row = addLinkRow(l);
    if (stale.has(l.target)) {
      row.classList.add("stale");
      row.title = "this block changed since the link was made — re-check it";
    }
  });
```

replacing the plain `linksOf(id).forEach(addLinkRow)` from Step 4.

- [ ] **Step 6: Style the row**

In `ocrapp/static/app.css`:

```css
.edlink { display: flex; gap: 6px; align-items: center; margin: 4px 0; }
.edlink-id { flex: 1; min-width: 0; font: inherit; }
.edlink-n { color: var(--muted); font-variant-numeric: tabular-nums; }
.edlink-del { flex: none; }
/* A link whose target moved under it. #b45309 is the same amber the broken-
   link channel already uses (.blk.w-fn, .fnwarn); this file spells that colour
   literally rather than via a token. */
.edlink.stale .edlink-id { border-color: #b45309; }
```

- [ ] **Step 7: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -v`
Expected: PASS

- [ ] **Step 8: Verify in a real browser**

```bash
uvicorn ocrapp.server:app --reload --port 8000
```

Open `http://localhost:8000/?book=kalikapurana`, go to page 6, select block
`kalikapurana-p6-002` (an orphan marker), click `+`, paste
`kalikapurana-p1-011`, and confirm: the label reads `[^5]`, `[^5]` is appended
to the text area, and the console is clean. Move the token, blur, reload the
page, and confirm both the text and the row survive.

- [ ] **Step 9: Commit**

```bash
git add ocrapp/static ocrapp/tests/test_editor_static.py
git commit -m "feat(ocrapp): link a footnote by pasting its block id

Ids are already click-to-copy, so a note two pages back links like one in
view -- no armed-link mode and no cross-page code path. N is read from the
pasted note and shown read-only; a non-footnote id is rejected."
```

---

### Task 8: The `flagged` channel

A human-owned follow-up flag, deliberately separate from the machine's
attention channel so personal todos never compete with OCR defects in the
`n`/`N` cursor.

**Files:**
- Modify: `ocrapp/static/index.html` (checkbox), `app.js` (paint + save), `app.css`
- Test: `ocrapp/tests/test_editor_static.py`

**Interfaces:**
- Consumes: `saveField()`.
- Produces: annotation key `flagged: true`; DOM id `edFlagged`.

- [ ] **Step 1: Write the failing tests**

```python
# ocrapp/tests/test_editor_static.py
def test_flagged_checkbox_exists(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="edFlagged"' in html


def test_flagged_stays_out_of_the_machine_attention_rule(repo_root):
    """`needsWork()` is machine-found problems only, by design.

    A human's own follow-up entering that rule would put personal todos in the
    same n/N cursor as OCR defects, which is the distinction this flag exists
    to preserve.
    """
    assert "flagged" not in _block_at(_js(repo_root), "function needsWork")
```

- [ ] **Step 2: Run and watch fail**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -v -k flagged`
Expected: FAIL — `assert 'id="edFlagged"' in html`

- [ ] **Step 3: Add the control**

In `ocrapp/static/index.html`, beside the existing `skip` checkbox:

```html
      <label class="edf"><input type="checkbox" id="edFlagged">
        flagged for follow-up</label>
```

In `ocrapp/static/app.js`, register the field, paint it in `openEditor()`:

```javascript
  F.flagged.checked = !!a.flagged;
```

and save it:

```javascript
  F.flagged.addEventListener("change", () =>
    saveField({ flagged: F.flagged.checked || null }));
```

Add to the `F` field map wherever the other controls are collected:

```javascript
  flagged: document.getElementById("edFlagged"),
```

- [ ] **Step 4: Mark flagged blocks distinctly**

In `paintBlock()` (or wherever block classes are stamped), add a class that is
**not** one of the `work` family:

```javascript
  el.classList.toggle("flagged", !!(ANN[id] && ANN[id].flagged));
```

with a marker in `app.css` visually distinct from the amber/red work channel:

```css
/* Human follow-up, deliberately not the machine's attention colours: a todo
   you set is not a defect the OCR found. --c-human already means "a person
   did this", which is exactly what this flag is. */
.blk.flagged { box-shadow: inset 3px 0 0 var(--c-human); }
```

- [ ] **Step 5: Set it by default when a link is made**

In `resolveLink()` from Task 7, after `commitLinks()`, add the default the
human can clear — the marker is in the block but not yet in the right place:

```javascript
  F.flagged.checked = true;
  saveField({ flagged: true });
```

- [ ] **Step 6: Run and watch pass**

Run: `python3 -m pytest ocrapp/tests/test_editor_static.py -v`
Expected: PASS

- [ ] **Step 7: Confirm it is not in the publication allowlist**

```bash
grep -n "PUBLIC_FIELDS" ocrapp/build_site.py
```

Expected: `("human_edited_content", "unit_type", "language", "script")` — no
`flagged`, no `footnote_links`. Both are editor state and must not reach the
public site.

- [ ] **Step 8: Commit**

```bash
git add ocrapp/static ocrapp/tests/test_editor_static.py
git commit -m "feat(ocrapp): add a human follow-up flag, separate from attention

attention is machine-found defects and drives the n/N cursor; flagged is
a note you leave yourself. Mixing them would make personal todos compete
with OCR problems in the same queue."
```

---

### Task 9: Clear the uncited flag, and end-to-end verification

**Files:**
- Modify: `ocrapp/static/app.js` (`fnCounts`)
- Test: `ocrapp/tests/test_editor_static.py`, `ocrapp/tests/test_manual_links.py`

- [ ] **Step 1: Write the failing test**

```python
# ocrapp/tests/test_manual_links.py
def test_linking_makes_a_note_cited():
    """The whole point: an uncited note stops being flagged once linked.

    `footnote_markers` is what the frontend's uncited rule reads, so the
    overlay writing it is what clears the flag -- no second rule to drift.
    """
    from ocrapp.manual_links import apply_links
    blocks = [
        {"id": "b-p1-003", "type": "text", "parsed_content": "x"},
        {"id": "b-p1-019", "type": "references", "parsed_content": "3. y",
         "footnote_n": 3, "footnote_markers": []},
    ]
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(blocks, stored)
    assert out[1]["footnote_markers"] == ["b-p1-003"], "note is now cited"
```

- [ ] **Step 2: Run and watch it pass or fail**

Run: `python3 -m pytest ocrapp/tests/test_manual_links.py -v -k cited`
Expected: PASS already, if Task 5's overlay is correct — this test pins the
behaviour the frontend depends on rather than adding new code. If it fails,
fix `apply_links()`, not the test.

- [ ] **Step 3: Run the whole suite**

Run: `python3 -m pytest ocrapp -v`
Expected: PASS apart from the two known LFS failures. Record the counts.

- [ ] **Step 4: Link one real orphan end to end**

With the server running, link a genuine fixture orphan — page 6 block 002's
marker `n=1` has no uncited note on its own page, so it exercises the
cross-page path:

1. Select `kalikapurana-p6-002`, click `+`, paste an uncited note's id.
2. Confirm the label shows its `[^N]` and the token appends.
3. Move the token into position, blur, and reload — text and row persist.
4. Confirm the note's block no longer shows "no marker".

- [ ] **Step 5: Confirm the built site renders the link**

```bash
python3 -m ocrapp.build_site
grep -c 'class="fnm"' site/kalikapurana/index.html   # non-zero
grep -c '\[\^' site/kalikapurana/index.html          # expect 0
```

- [ ] **Step 6: Confirm the irreplaceable artifact is intact**

```bash
python3 -m pytest ocrapp/tests/test_gitignore.py -v
git status --short books/
```

Expected: `annotations.json` tracked and not ignored, registries tracked.

- [ ] **Step 7: Update the roadmap**

In `docs/ROADMAP.md`, mark **B18** done, note that it also carried the
`blocks.json` commit (R1 of the hosting design) and the field rename, and
correct the entry's stale claim that `footnote_of` stores the marker position —
position lives in the text.

- [ ] **Step 8: Commit**

```bash
git add docs/ROADMAP.md ocrapp
git commit -m "docs(roadmap): B18 done -- footnotes link by pasted block id"
```

---

## Self-Review

**Spec coverage.** §2 vocabulary → Task 1; §2 parsed-content → Tasks 2–3; §3
record shape → Task 5; §4 flow → Task 7; §4.1 cross-page → Tasks 5 and 9;
§5 flag channels → Task 8; §6 overlay → Task 5; §6 rendering → Task 6; §7
gitignore → Task 4; §8 testing → distributed, with the round-trip in Task 2 and
end-to-end in Task 9. §9's exclusions have no tasks, as intended.

**Type consistency.** `to_bracket_notation` / `bracket_markers` (Task 2) are
used under those names in Tasks 3 and 6. `apply_links` (Task 5) is used in
Task 9. `footnote_links` and `flagged` are spelled identically in Tasks 5, 7, 8.
`human_edited_content` and `parsed_content` are consistent from Task 1 onward.

**Known gap, deliberate.** Task 7's `resolveLink()` reads `SCORES`, which only
holds blocks from pages currently loaded. Pasting an id from an unloaded page
shows "no block with that id on a loaded page" rather than resolving it. This
is a real limitation of validating client-side; the fix is a lookup endpoint,
and it should be added only if the message proves annoying in practice — most
linking happens between neighbouring pages, which are typically both loaded.
