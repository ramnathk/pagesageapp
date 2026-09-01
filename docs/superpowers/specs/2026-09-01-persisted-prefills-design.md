# Persisted prefills and confirmation tracking

**Status:** proposed
**Date:** 2026-09-01
**Affects:** `ocrapp/blocks.py`, `ocrapp/annotations.py`, `ocrapp/server.py`,
`ocrapp/build_site.py`, `ocrapp/static/app.js`, `ocrapp/static/app.css`
**Supersedes:** R7 and R8 of
[`2026-08-31-annotation-provenance-design.md`](2026-08-31-annotation-provenance-design.md)
(both carry a forward-pointer back to this document)

| Prior requirement | Superseded by | Nature of the change |
|---|---|---|
| **R7** — prefills are never persisted | **R1** below | Reversal, via the escape hatch R7 itself names: persisted prefills belong in `blocks.json`. Driver is the serverless fetch cost. |
| **R8** — confirming a prefill is not recorded | **R5** below | Reversal of the *premise*. R8's conclusion survives narrowed as **R6**: a confirmation is still not an edit and still must not move the rail counter. |

Everything else in the prior spec — in particular R1 (count only human-stored
values), R3 (stored beats prefill) and R4/R5 (no-op saves write nothing) —
remains in force and is relied on here.

## Problem

Three separate gaps, one story.

### Gap 1 — prefills are recomputed on every request

`_prefill_for()` (`server.py:100`) parses the whole 200 KB `blocks.json` and
linear-scans every page to find one block, on every `PUT`. `server.py:63` and
`build_site.py:294` recompute `defaults_for()` for every block on every render.

Measured locally this is **1.4 ms per save** — irrelevant on a warm uvicorn.
The target deployment is **serverless**, where the cost is not the parse but the
*fetch*: each cold invocation re-reads the registry from object storage with no
process to cache it in. The prior spec's R7 forbade persisting prefills, but
explicitly named the escape hatch:

> If "what did the machine suggest at review time?" ever matters, it belongs in
> `blocks.json` (derived, regenerable, versioned per import), not here.

This story takes that hatch.

### Gap 2 — confirmation is unrepresentable

`update()` (`annotations.py:53`) strips any value equal to its prefill, so
agreeing with a guess writes nothing. Verified:

```
prefill:        {'unit_type': 'reference', 'script': 'iast-latin', ...}
confirm-as-is → {}          # stored nothing
override      → {'unit_type': 'mula'}
```

A field a human read and approved is byte-identical to one nobody opened.

R8 called that acceptable because "the counter measures *divergence from the
machine*, not attention paid." **That premise no longer holds.** The heuristic
is good enough that overrides are the rare case and confirmations are the bulk
of the work. Under R8 the main activity of a review pass leaves no trace, so
there is no way to answer "what still needs looking at" — the question that
actually drives the work.

### Gap 3 — inferred values are invisible

Nothing in either pane distinguishes a machine guess from a human decision. The
reviewer cannot see which of the six fields on screen were filled by
`defaults_for()` and which they set themselves.

## What is inferred today

For reference, `defaults_for()` (`annotations.py:67`) guesses exactly three of
six fields:

| Field | Rule | Not inferred |
|---|---|---|
| `script` | Devanagari codepoint anywhere → `devanagari`, else `iast-latin` | |
| `unit_type` | only `type: references` → `reference` (`_TYPE_PREFILL`) | |
| `skip` | `type == header` → `true` | |
| `text`, `language`, `notes` | — | always empty; `language` is deliberately never auto-detected, since Devanagari does not distinguish Sanskrit from Hindi |

## Requirements

**R1 — Prefills are persisted in `blocks.json`.** `build_page_records()` writes
a `prefill` object onto each block record. Reading a page or saving a block MUST
NOT call `defaults_for()` when the record carries one.

*Why `blocks.json` and not a new `prefills.json`:* the registry is already
fetched to render any page, so folding the prefill in keeps it at **one** object
-store round trip instead of two — the cost serverless actually punishes. It
also makes staleness structurally impossible: `ingest` writes the prefills in
the same pass that writes the blocks they derive from, so they cannot drift from
their inputs. A sibling file can.

**R2 — Prefills stay out of `annotations.json`.** `blocks.json` is derived and
gitignored; `annotations.json` is hand-made and committed. Persisting a guess
MUST NOT put it in the committed artifact. The existing strip-if-equal rule in
`update()` (`annotations.py:53`) is unchanged.

**R3 — Precedence is prefill-then-human.** The displayed value is
`{**prefill, **annotation}`, exactly as `server.py:63`, `server.py:161` and
`build_site.py:294` already merge it. Only the source of the left operand
changes.

**R4 — Stale registries keep working.** A `blocks.json` written before this
change has no `prefill` key. The server MUST fall back to computing
`defaults_for(blk)` for such records, so no re-ingest is required to upgrade and
a partially-migrated corpus cannot break a page.

**R5 — Confirming a prefill is recorded.** Accepting a guess unchanged MUST
store a durable marker. This **supersedes R8** of the prior spec.

**R6 — A confirmation is not an edit.** The rail's `ann` counter and the block
pencil badge MUST NOT count a record holding only confirmations. R1 of the prior
spec ("count only values a human stored") stands; a confirmation is a human act
but not a divergence, and conflating them would re-break the counter that
`ad8ead5` fixed.

**R7 — Confirmations never reach the public site.** `confirmed` is review
bookkeeping, not corpus data. `PUBLIC_FIELDS` (`build_site.py:20`) is a closed
allowlist, so this holds by construction — it must be verified, not implemented.

**R8 — Middle pane marks blocks with *asserted* inferred values.** A block shows
an icon only when a guess on it **asserts something**, styled to distinguish
*any unconfirmed guess remains* from *every guess confirmed or overridden*.

*Why not "any prefill":* `script` and `skip` are filled on **every** block —
`script` always resolves to one of two values read straight off the text, and
`skip` is `false` unless the block is a header. Keying the marker on "has a
prefill" therefore flags **100% of blocks** (261/261 in the fixture), which is
noise, not signal. The asserted set is:

| Guess | Asserted? | Why |
|---|---|---|
| `skip: true` | yes | a claim: "running head, keep it out of the corpus" |
| `unit_type` | yes | a claim about semantic role |
| `skip: false` | no | the absence of a decision, not a decision |
| `script` | no | observable from the text; ~always right; flagging it says nothing |

Measured on the fixture this marks **51 of 261 blocks (20%)** — the ones a
reviewer should actually look at.

*Scope:* this filter applies to the **middle pane only**. The right pane (R9)
marks every prefilled field, because there the icon sits beside a named field
rather than repeating down a page, so it is informative rather than noisy.

**R9 — Right pane marks the specific inferred fields.** Each of the three
guessable fields shows an icon in one of two styles:

| State | Meaning |
|---|---|
| **unvetted** (filled) | value still comes from the prefill, no human has confirmed or changed it |
| **vetted** (muted) | a human confirmed the guess, or overrode it |

Fields with no prefill (`text`, `language`, `notes`) show no icon.

**R10 — Icons are decoration, not the only channel.** Each icon carries a
`title` naming its state, and state MUST NOT be conveyed by colour alone.

## Data model

### `blocks.json` — block record gains one key

```json
{
  "id": "kalikapurana-p1-019",
  "type": "references",
  "script": "iast-latin",
  "prefill": {
    "unit_type": "reference",
    "script": "iast-latin",
    "skip": false
  }
}
```

Only the three guessable fields are written. `text`, `language` and `notes` are
always empty and are omitted rather than stored as `null` — a smaller registry
and no ambiguity between "no guess" and "guessed nothing".

> **Open question for implementation:** `defaults_for()` currently returns all
> six keys, and `update()`'s strip logic tests `k not in prefill`. Narrowing the
> prefill to three keys changes which keys survive a save. This must be pinned
> by a test before it ships — see Verification #3.

### `annotations.json` — record gains an optional `confirmed` list

```json
{
  "kalikapurana-p1-002": { "unit_type": "mula", "language": "sanskrit" },
  "kalikapurana-p1-019": { "confirmed": ["unit_type", "script"] },
  "page:1": { "reviewed": true }
}
```

A block whose every guess was confirmed and nothing overridden holds only
`confirmed`. Per R6 that record does **not** light the pencil.

### Resulting layer map

```
page-metadata.json   OCR input        immutable, never edited
blocks.json          registry         derived, gitignored, now carries prefills
annotations.json     human layer      committed — edits AND confirmations
site/                output           allowlisted, excludes `confirmed`
```

## Proposed implementation

**`blocks.py`** — in `build_page_records()`, add `"prefill": defaults_for(rec)`
after the record is built. Import from `annotations`; check for a cycle, and if
one exists move `defaults_for()` and `_TYPE_PREFILL` into `blocks.py` (their
inputs are `type` and `script`, both registry concepts) and re-export.

**`server.py`** — replace the body of `_prefill_for()` with a registry lookup
that returns `blk.get("prefill") or defaults_for(blk)` (R4). The linear scan
stays for now; it is one dict walk, and the serverless win is in dropping the
second fetch, not in the scan.

**`annotations.py`** — `update()` needs `confirmed` to survive the strip pass,
which currently drops keys equal to their prefill and keys that are `None`/`""`.
An empty `confirmed: []` must be dropped so unconfirming fully undoes.

**`app.js`** — `PRE[id]` already holds the prefill (`app.js:780`); its source
becomes the persisted field. Add:

```js
function prefilled(id)  { return Object.keys(PRE[id] || {}); }
function confirmed(id)  { return (ANN[id] || {}).confirmed || []; }
function vetted(id, f)  { return confirmed(id).includes(f) || f in (ANN[id] || {}); }
```

`annotated()` (`app.js:228`) is a closed whitelist of five fields and already
excludes `confirmed` — no change needed, but this must be asserted by a test
rather than assumed.

Confirming is a per-field control in the editor rail. **Interaction is
deliberately left to implementation**, with one constraint: confirming three
fields must not cost three round trips per block — batch the `confirmed` list
into one `PUT`.

## Verification

New tests in `ocrapp/tests/`:

1. `build_page_records()` writes `prefill` on a `references` block and a
   `header` block, and it matches `defaults_for()`. (R1)
2. A registry record with no `prefill` key still yields the right prefill via
   the server's fallback path. (R4)
3. `update()` with `{"confirmed": ["unit_type"]}` stores it; a record holding
   only `confirmed` is not `annotated()`; `confirmed: []` drops the record.
   (R5, R6)
4. `confirmed` is absent from `PUBLIC_FIELDS` and from built site output. (R7)
5. Confirming a prefill leaves the *value* keys stripped — the record holds
   `confirmed` but not the confirmed value itself. (R2, and the narrowing
   question flagged above)

Existing coverage to re-run: `python3 -m pytest ocrapp -v` (120 tests, 2
pre-existing LFS failures unrelated to this work).

## Consequences

- **A prefill change no longer propagates automatically.** Under R7 of the prior
  spec, editing `_TYPE_PREFILL` re-guessed every unannotated block instantly.
  Now the guess is frozen into `blocks.json` at ingest, so improving the
  heuristic requires re-running ingest. This is the deliberate trade for
  serverless: the prefill becomes a *versioned record of what the machine
  suggested*, which is what R7 said it would become if persisted.

  **Accepted, and already scoped out.** A later story adds **on-demand
  regeneration per page**, which is the general answer to this and removes the
  need for a whole-book re-ingest. Nothing in this story should be designed
  around the limitation, and no partial workaround should be built for it — the
  only requirement here is that per-page regen stays *possible*, which R1's
  choice of `blocks.json` preserves: prefills live in the same per-page records
  the regen would rewrite.
- **A confirmation can outlive the guess it confirmed.** Re-ingesting with a
  changed heuristic can leave `confirmed: ["unit_type"]` against a *different*
  suggested value than the human approved. Out of scope here; if it bites, the
  fix is to store the confirmed value alongside the field name, or to invalidate
  confirmations whose prefill changed. Worth a `ponytail:` marker at the call
  site.
- **`0 / 22` stops meaning "untouched".** The rail still counts divergence (R6),
  but confirmations now give a second, separate signal. Whether the rail should
  eventually surface *review completeness* alongside edit count is deferred.
