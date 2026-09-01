# Annotation provenance: prefills must not count as human edits

**Status:** proposed
**Date:** 2026-08-31
**Affects:** `ocrapp/static/app.js`, `ocrapp/annotations.py`, `ocrapp/server.py`

## Problem

The page rail reports counts like `12 / 22` on page 1 and `8 / 18` on page 2,
but `annotations.json` contains only **four** records for the whole book. The
counter is not measuring human work.

Two independent defects produce this.

### Defect 1 — machine prefills are indistinguishable from human edits

`server.py:63` merges `defaults_for()` into every block before returning it:

```python
{**blk, "annotation": {**ann.defaults_for(blk), **stored.get(blk["id"], {})}}
```

`app.js:759` then loads that merged record into `ANN`, the same map the rail
counts from. Two default fields are truthy:

| Default | Source | Truthy for |
|---|---|---|
| `unit_type: "reference"` | `_TYPE_PREFILL` (`annotations.py:16`) | every Mistral `references` block |
| `skip: True` | `block["type"] == "header"` (`annotations.py:57`) | every running head / page number |

`annotated()` (`app.js:225`) tests both, so both light the pencil and increment
the counter. Measured against the fixture, this accounts for the counts exactly:

```
page 1: ann=12/22  triggered_by={'unit_type': 12}
page 2: ann=8/18   triggered_by={'skip': 2, 'unit_type': 6}
page 3: ann=5/14   triggered_by={'skip': 2, 'unit_type': 3}
page 4: ann=7/17   triggered_by={'skip': 2, 'unit_type': 5}
```

This violates the invariant `annotated()`'s own docstring states
(`app.js:224`): *"a pre-filled default alone must not mark a block."* The
frontend cannot honour it, because by the time it sees the record the server has
already flattened prefill and stored value into one object.

### Defect 2 — navigation writes empty records

`app.js:312` saves on the text field's `blur`, unconditionally:

```js
F.text.addEventListener("blur", () => saveField({ text: F.text.value || null }));
```

Focusing the field and leaving without typing sends `{"text": null}`, and
`update()` (`annotations.py:38-43`) creates the record regardless. Pressing
`Enter` (focuses text, `app.js:334`) then `j` is enough. This is where
`p1-012`, `p1-014` and `p1-017` came from.

These records are **not** currently miscounted — `null` is falsy, so
`annotated()` correctly ignores them. The harm is different: they add
git-tracked noise to the one artifact in this app that cannot be regenerated,
and they make `annotations.json` unreadable as a record of human judgment.

## Requirements

**R1.** The rail's `ann` counter and the block pencil badge MUST count only
values a human stored. A block carrying nothing but `defaults_for()` output
counts as un-annotated, whatever its `type`.

**R2.** The editor form MUST still display prefills. Selecting a `references`
block shows `reference` pre-selected in `unit_type`; a `header` block shows
`skip` checked. Prefills remain a labour-saving suggestion — they simply stop
counting as work done.

**R3.** A stored value MUST win over a prefill for the same field. A `header`
block explicitly un-skipped by a human shows unchecked and stays unchecked.

**R4.** A no-op save MUST NOT create or modify a record. Writing a patch whose
every value equals the block's prefill (or which is empty) leaves
`annotations.json` byte-identical.

**R5.** Clearing a field back to its prefill SHOULD remove that key from the
record, and a record left with no keys SHOULD be dropped entirely, so undoing
an edit fully undoes it.

**R6.** `p1-013`'s `{"unit_type": "commentary"}` is a genuine — if accidental —
human keystroke, not a prefill. It is out of scope for the automated fix and
will be reset separately by hand.

> **⚠ SUPERSEDED (2026-09-01)** — R7 is reversed by R1 of
> [`2026-09-01-persisted-prefills-design.md`](2026-09-01-persisted-prefills-design.md).
> Prefills are now persisted into `blocks.json`, taking exactly the escape hatch
> this requirement names below. The driver is a serverless deployment target,
> where the cost is the per-invocation *fetch* of the registry, not the parse.

**R7.** Prefills are never persisted. `defaults_for()` is a pure function of the
block's `type` and `script`, recomputed per request from `blocks.json` and held
only in the browser for the session. `annotations.json` records human decisions
exclusively.

*Consequence:* a change to `_TYPE_PREFILL` silently re-guesses every
unannotated block. That is intended — the guess improves everywhere at once —
but it means the prefill is not a stable historical record. If "what did the
machine suggest at review time?" ever matters, it belongs in `blocks.json`
(derived, regenerable, versioned per import), not here.

> **⚠ SUPERSEDED (2026-09-01)** — R8 is reversed by R5 of
> [`2026-09-01-persisted-prefills-design.md`](2026-09-01-persisted-prefills-design.md).
> Confirmations are now recorded per field, in a `confirmed` list on the block's
> annotation record. R8's premise — that the counter should measure *divergence
> from the machine*, not attention paid — no longer holds: the heuristic is good
> enough that overrides are rare and confirmations are the bulk of the work, so
> under R8 the main activity of a review pass left no trace at all.
>
> R8's *conclusion* survives in narrowed form as R6 of the new spec: a
> confirmation is still not an **edit**, and still must not move the rail's `ann`
> counter or light the pencil badge. What changes is only that it is now
> recorded somewhere, as a second and separate signal.

**R8.** Accepting a prefill unchanged is not an edit and is not recorded
(follows from R5). Confirming that a `references` block really is `reference`
leaves no block record; the page-level `reviewed` stamp is what registers that
a human looked. A page fully reviewed and agreed-with reads `0 / 22` with a
green stamp — deliberately, since the counter measures *divergence from the
machine*, not attention paid.

## Proposed implementation

Keep `ANN` stored-only; hold prefills in a parallel map used for display alone.

```js
const PRE = {};   // server prefills — shown in the form, never counted

// in main(), once, before the page loop:
Object.assign(ANN, await (await fetch(`/api/books/${slug}/annotations`)).json());

// in the page loop, replacing app.js:759:
data.blocks.forEach(b => { if (b.annotation) PRE[b.id] = b.annotation; });

// in select() and paintBlock(), for form display (R2, R3):
const view = { ...PRE[id], ...ANN[id] };
```

`annotated()` keeps reading `ANN` and needs no change — it becomes correct once
`ANN` stops carrying prefills. The `/api/books/{slug}/annotations` endpoint
already exists (`server.py:96-97`) and already returns raw stored data.

For R4/R5, `update()` drops keys matching the prefill and deletes emptied
records:

```python
def update(ocr_dir, block_id, patch, prefill=None):
    data = load(ocr_dir)
    merged = {**data.get(block_id, {}), **patch}
    if prefill:                      # a value equal to its prefill is not an edit
        merged = {k: v for k, v in merged.items() if v != prefill.get(k)}
    merged = {k: v for k, v in merged.items() if v not in (None, "", False)}
    if merged:
        data[block_id] = merged
    else:
        data.pop(block_id, None)
    save(ocr_dir, data)
    return merged
```

## Illustration: what `annotations.json` will contain

### Before (today)

Four records; three of them empty navigation artifacts. Rail shows `12 / 22`.

```json
{
  "kalikapurana-p1-012": {
    "text": null
  },
  "kalikapurana-p1-013": {
    "unit_type": "commentary"
  },
  "kalikapurana-p1-014": {
    "text": null
  },
  "kalikapurana-p1-017": {
    "text": null
  }
}
```

### After the change, no further editing

The three empty records are never written (R4), and prefills were never stored
to begin with. Only the one real keystroke survives. Rail shows `1 / 22`.

```json
{
  "kalikapurana-p1-013": {
    "unit_type": "commentary"
  }
}
```

After the R6 hand-reset, the file is `{}` and the rail reads `0 / 22` — the
honest state of a book nobody has annotated yet.

### After a real annotation pass on page 1

Only human judgments appear. Note what is *absent*: the twelve `references`
blocks still show `reference` in the form via `PRE`, but none of them are here.

```json
{
  "kalikapurana-p1-002": {
    "unit_type": "mula",
    "language": "sanskrit"
  },
  "kalikapurana-p1-013": {
    "unit_type": "commentary",
    "language": "english",
    "text": "However, we come across another traditional view which holds that the purāṇas are older than the Vedas…"
  },
  "kalikapurana-p1-019": {
    "unit_type": "reference",
    "notes": "Vāyu P. citation looks garbled in the scan — check against print"
  },
  "page:1": {
    "reviewed": true
  }
}
```

`p1-019` is a `references` block, so `unit_type: "reference"` matches its
prefill and would normally be stripped by R5 — it persists here only because
`notes` is also set, making the record non-empty. A human explicitly
un-skipping a header would likewise appear as `{"skip": false}` (R3), which R5
must preserve rather than strip as falsy — `false` differs from the `true`
prefill and is therefore a real edit.

> The R5 falsy-stripping rule and the R3 explicit-`false` rule collide here.
> Stripping must compare against the prefill, not against falsiness in the
> abstract; the snippet above is indicative and needs this case pinned by a
> test before it ships.

## Verification

One test per defect, in `ocrapp/tests/`:

1. A `references` block with no stored record is not `annotated()`; a `header`
   block with no stored record is not `annotated()`. (R1)
2. `update()` with a patch equal to the block's prefill leaves the file
   byte-identical, and an emptied record is removed. (R4, R5)
3. A stored `{"skip": false}` on a `header` block survives a round-trip and
   still reads as un-skipped. (R3, and the collision noted above)

Existing coverage to re-run: `python3 -m pytest ocrapp -v` (114 tests).
