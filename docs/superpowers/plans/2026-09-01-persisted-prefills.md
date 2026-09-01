# Plan: persisted prefills and confirmation tracking

**Design:** [`../specs/2026-09-01-persisted-prefills-design.md`](../specs/2026-09-01-persisted-prefills-design.md)
**Branch:** `feat/ocr-viewer-phase1` (continues from `ad8ead5`)
**Baseline:** `python3 -m pytest ocrapp -v` → 120 tests, 2 pre-existing LFS
failures. Record the exact count before starting; every task below must leave it
no worse.

TDD throughout: write the failing test, watch it fail for the right reason, then
implement.

---

## Task 1 — persist prefills into `blocks.json`

**Verified:** `annotations.py` imports nothing from `ocrapp`, so
`blocks.py` → `from .annotations import defaults_for` introduces **no cycle**.
The spec's fallback plan (moving `defaults_for` into `blocks.py`) is not needed.

**Test first** — `ocrapp/tests/test_blocks.py`:
- a `references` block's record has `prefill == {"unit_type": "reference", "script": ..., "skip": False}`
- a `header` block's record has `prefill["skip"] is True`
- `text`, `language`, `notes` are **absent** from `prefill`, not `null`

**Implement** — `blocks.py:build_page_records()`, after each record is built:

```python
records[-1]["prefill"] = {k: v for k, v in defaults_for(records[-1]).items()
                          if v is not None and v != ""}
```

`defaults_for()` takes `type` and `script`, both present on the record by this
point. The comprehension drops the three always-empty fields (spec R1).

**Careful:** `skip: False` must survive — it is falsy but meaningful. The filter
tests `is not None` and `!= ""`, never truthiness. This is the same trap
`annotations.py:56` documents; a test must pin it.

**Verify:** regenerate the fixture registry, confirm `prefill` is present and
`git status` shows `blocks.json` still ignored.

---

## Task 2 — read the persisted prefill, with fallback

**Test first** — `ocrapp/tests/test_server.py`:
- a registry record carrying `prefill` returns it without calling `defaults_for`
  (monkeypatch `defaults_for` to raise, assert the request still succeeds)
- a record with **no** `prefill` key still returns the right values (spec R4)

**Implement** — three call sites, all doing the same merge today:

| Site | Change |
|---|---|
| `server.py:115` (`_prefill_for`) | `return blk.get("prefill") or defaults_for(blk)` |
| `server.py:63` | same fallback, inline |
| `server.py:161` | same fallback, inline |
| `build_site.py:294` | same fallback, inline |

Four sites, not three — `build_site.py` recomputes too. A small module-level
helper `prefill_of(blk)` avoids repeating the fallback expression; put it in
`annotations.py` next to `defaults_for()` so both importers reach it.

**Careful:** `blk.get("prefill") or ...` treats an empty dict as missing and
recomputes. That is correct here — a block with no guesses recomputes to an
empty dict anyway — but note it, since the idiom is usually a bug.

---

## Task 3 — store confirmations

**Test first** — `ocrapp/tests/test_annotations.py`:
- `update(..., {"confirmed": ["unit_type"]}, prefill=pre)` stores the list
- confirming a field does **not** store the field's value (spec R2 — the strip
  rule still applies to the value itself)
- `{"confirmed": []}` removes the key, and drops the record if nothing else
  remains
- a record holding only `confirmed` round-trips unchanged

**Implement** — `annotations.py:update()`. The current strip pass drops keys
equal to their prefill, then keys that are `None` or `""`. `confirmed` is
neither, so it survives both passes untouched. The only addition is dropping an
empty list:

```python
if merged.get("confirmed") == []:
    merged.pop("confirmed")
```

**Careful:** the strip runs `k not in prefill or v != prefill[k]`. Since
`confirmed` is never a prefill key, it always passes. Confirm this by test
rather than reasoning — this is the function `ad8ead5` just rewrote.

---

## Task 4 — keep confirmations out of the edit count and the public site

**Test first:**
- `annotated({"confirmed": ["unit_type"]})` is `false` (spec R6)
- `"confirmed" not in PUBLIC_FIELDS` (spec R7)
- a built site for a book with confirmations contains no `confirmed` string

**Implement:** expected to be **zero production changes**. `annotated()`
(`app.js:228`) is a closed whitelist of five fields; `PUBLIC_FIELDS`
(`build_site.py:20`) is a closed allowlist of four. Both already exclude
`confirmed`.

This task exists to *prove* the guarantee, not to build it. If either test
passes on the first run without any change, that is the expected outcome — do
not invent work. If either **fails**, that is a real leak and takes priority
over the remaining UI tasks.

---

## Task 5 — right-pane per-field icons (spec R9)

Depends on tasks 1–3.

**Implement** — `app.js`, three helpers plus rendering in `select()`:

```js
function confirmedOf(id) { return (ANN[id] || {}).confirmed || []; }
function vetted(id, f)   { return confirmedOf(id).includes(f) || f in (ANN[id] || {}); }
```

`f in ANN[id]` covers the override case: a human who changed the value has
vetted it as surely as one who confirmed it.

Render an icon next to `unit_type`, `script` and `skip` **only when that field
is in `PRE[id]`**. Two styles: filled = unvetted, muted = vetted. Every icon
gets a `title` ("inferred, not yet confirmed" / "inferred, confirmed by you"),
and the two states must differ in **shape or fill, not colour alone** (spec
R10).

Add the confirm control here. One `PUT` per block carrying the whole
`confirmed` list — not one per field (spec, implementation note).

**Careful:** `select()` assigns user-controlled values via `.value` only, never
string-interpolated into markup — enforced by `test_editor_static.py`. Icons are
static markup and safe, but keep field values out of any template literal.

---

## Task 6 — middle-pane block icon (spec R8)

Depends on task 5's helpers.

A block shows the marker when `prefilled(id).length > 0`, styled by whether
**every** prefilled field is vetted. Reuse `paintBlock()` (`app.js:241`), which
already toggles `ann` and `skip` classes — add a third class rather than a new
render path.

**Careful:** `paintBlock()` and `paintRail()` are called on every save. Keep the
computation O(fields per block); do not re-scan the page.

---

## Task 7 — regenerate, verify end to end, commit

1. Re-run ingest on the fixture so `blocks.json` carries prefills.
2. `python3 -m pytest ocrapp -v` — no regressions against the recorded baseline.
3. Manual pass with `uvicorn ocrapp.server:app --reload --port 8000`:
   - a `references` block shows a filled icon on `unit_type` and `script`
   - confirming both mutes them, and the middle-pane marker changes state
   - the rail's `ann` count **does not move** when confirming (spec R6 — this is
     the regression `ad8ead5` fixed; check it explicitly)
   - overriding a field still increments the count
   - reload: all states persist
4. `python3 -m ocrapp.build_site` and grep the output for `confirmed` — expect
   no hits.
5. Confirm `git status` shows `annotations.json` modified and `blocks.json`
   **not** listed (`test_gitignore.py` guards this).

---

## Deferred, with a `ponytail:` marker at the call site

- **A confirmation can outlive the guess it confirmed.** Re-ingest with a changed
  heuristic can leave `confirmed: ["unit_type"]` against a different suggested
  value. Mark it in `update()`; fix by storing the confirmed value or
  invalidating on prefill change, if it bites.
- **Improving a heuristic now needs a re-ingest** to propagate. Accepted trade
  for the serverless fetch win, and **already scoped to a later story**: on-demand
  regeneration per page. Do not build a partial workaround for it here, and do
  not add a `ponytail:` marker — it is a planned follow-up, not debt. The one
  thing this story must not do is make per-page regen harder; storing prefills
  inside the per-page block records (task 1) is what keeps it easy.
- **Rail review-completeness signal.** The rail still counts divergence only;
  surfacing confirmation progress there is a separate story.
