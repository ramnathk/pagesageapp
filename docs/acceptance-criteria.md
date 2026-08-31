# Acceptance criteria — OCR viewer/editor

What the app must do, in Given/When/Then form. The specs under
`superpowers/specs/` explain **why** each decision was made; this file states
**what** must hold, so a change can be checked against something other than
memory.

**Status of each scenario is marked:**

- ✅ **pinned** — a test fails if this breaks (test named inline)
- 👁 **eyes-only** — true today, nothing enforces it; a regression is silent
- 🔮 **not built** — written down so the intent survives

The eyes-only rows are the honest part of this document. They are concentrated
in the frontend, because `ocrapp/tests/` is pytest with no browser: it asserts on
the *source text* of `app.js`/`app.css`/`index.html` and therefore cannot see
anything that depends on rendering. **Every UI regression found so far has been
in an eyes-only row.**

---

## 1. Data model invariants

The rules everything else rests on. Breaking one of these corrupts the corpus,
so all are pinned.

**AC-1.1 — `annotations.json` is the only irreplaceable artifact** ✅
`test_gitignore.py::annotations_json_is_actually_tracked`
```gherkin
Given blocks.json, _scan/ and site/ are all derived from OCR input
 When the repository is committed
 Then annotations.json is tracked by git
  And blocks.json, _scan/ and site/ are ignored
```
Being un-ignored is not enough — the file must be *tracked*, which is why there
are two tests.

**AC-1.2 — a write never truncates a record** ✅
`test_annotations.py::update_merges_rather_than_replaces`
```gherkin
Given block b has unit_type "mula"
 When a patch setting only language "sa" is saved
 Then the block has both unit_type "mula" and language "sa"
```

**AC-1.3 — block ids are stable and encode their page** ✅
`test_blocks.py`
```gherkin
Given a book slug, a page number and a sequence index
 When a block id is minted
 Then it has the form <book>-p<page>-<seq> with seq zero-padded to 3
  And re-running the import produces the same id for the same block
```
Everything joins on this: annotations, footnote links, the rail's page rollup.

**AC-1.4 — page-level keys never reach the public site** ✅
`test_build_site.py::page_level_keys_never_reach_the_site`
```gherkin
Given annotations.json holds a "page:1" record with private notes
 When the site is built
 Then no part of that record appears in the output
```
`build()` indexes by block id rather than iterating keys, so these are
structurally invisible — this pins that property against a future rewrite.

**AC-1.5 — publication is opt-in and allowlisted** ✅
`test_build_site.py::{fixture_book_produces_no_public_page,publish_allowlist_leaks_nothing}`
```gherkin
Given a book without status "published"
 When the site is built
 Then it produces no public page
```
```gherkin
Given a published book whose blocks carry private notes and confidence scores
 When the site is built
 Then no note, score, bounding box or scan path appears in the HTML
```

**AC-1.6 — human judgment is never overwritten by a guess** 🔮
```gherkin
Given a block whose unit_type was set by a human
 When a classifier proposes a different unit_type
 Then the stored value is unchanged
```
Not built (ROADMAP B12). Stated now because it is the one hard rule of the
classification work, and the merge semantics of AC-1.2 are what will enforce it.

---

## 2. OCR interpretation

**AC-2.1 — footnote numbering is scoped per column** ✅
`test_footnotes.py::numbering_is_scoped_per_column_not_per_page`
```gherkin
Given a two-column page with an independent 1..5 footnote run in each column
 When markers are linked to notes
 Then a marker links to the note in its own column
```
Verified against real data: physical page 1 of the Kālikāpurāṇa has exactly this.

**AC-2.2 — matching is by number, never by sequence position** ✅
`test_footnotes.py::matching_is_by_number_not_sequence_position`
```gherkin
Given marker 3 appears before marker 2 in reading order
 When markers are linked
 Then marker 3 links to note 3
```
A sequence-order fallback was considered and rejected: it is the
confidently-wrong failure mode spec §6a rejects.

**AC-2.3 — unreconciled footnotes are flagged, never guessed** ✅
`test_footnotes.py::{unmatched_marker_gets_no_target,unmatched_note_is_kept_with_no_backlinks,whole_fixture_reconciliation}`
```gherkin
Given a marker whose note was lost in OCR
 When markers are linked
 Then the marker has no target
  And it renders with a visible warning rather than a wrong link
```
The fixture's exact reconciliation — **20 linked, 4 orphan markers, 7 uncited
notes** — is pinned. Those numbers are a useful oracle for anything counting
footnote problems.

**AC-2.4 — script is detected, language is never guessed** ✅
`test_script_detect.py`, `test_annotations.py::defaults_prefill_script_and_reference_type`
```gherkin
Given a block of Devanagari text
 When defaults are computed
 Then script is "devanagari"
  And language is null
```
Devanagari carries both Sanskrit and Hindi; the script cannot distinguish them.

**AC-2.5 — reflow joins hyphenated words across page breaks** ✅
`test_build_site.py::{hyphen_rejoins_across_the_real_page_boundary,reference_blocks_are_never_joined,non_hyphenated_boundary_is_not_joined}`
```gherkin
Given a word split by a hyphen at a page boundary
 When the reading view is built
 Then the halves are rejoined into one word
  And a boundary without a hyphen is not joined
  And reference blocks are never joined to anything
```

---

## 3. Editor — server

All pinned by `test_server.py`.

**AC-3.1 — a page request before import fails loudly** ✅
```gherkin
Given a book that has not been imported
 When its page JSON is requested
 Then the response is 409 with an instruction to import first
```

**AC-3.2 — page JSON merges annotations and defaults in one round-trip** ✅
```gherkin
Given a block with a stored annotation
 When its page is requested
 Then each block carries an annotation record
  And stored values override computed defaults
```

**AC-3.3 — thresholds persist to the manifest** ✅
```gherkin
Given new low-confidence cutoffs
 When they are saved
 Then books.yaml keeps them, with its comments intact
  And subsequent page payloads carry the new values
  And an out-of-range value is rejected with 422
```

**AC-3.4 — diacritics survive the round-trip** ✅
```gherkin
Given annotation text containing "पठन्ति स्यात्"
 When it is saved and reloaded
 Then the text is byte-identical
  And the file on disk contains the characters, not \u escapes
```

**AC-3.5 — the preview reflects unsaved-to-site state** ✅
```gherkin
Given a book that is not published
 When its preview is requested
 Then the reading view renders from current annotations
  And the publication allowlist still governs the real site
```

---

## 4. Editor — frontend

**This is where the coverage gap lives.** Source-text guards can prove markup and
wiring exist; they cannot prove anything is visible, clickable or correctly
positioned.

### Page rail

**AC-4.1 — the rail derives from one set of rules** ✅
`test_editor_static.py::{rail_reuses_the_existing_flag_rules,fnbadge_and_rail_share_one_footnote_rule}`
```gherkin
Given a block flagged low-confidence in the text pane
 When its page's rail tile is drawn
 Then the tile counts that same block
  And neither restates the rule the other uses
```
Enforced by requiring `pageStats` to call `isLow` / `annotated` / `fnCounts`
rather than re-deriving. Drift here means a block goes red while its tile does
not.

**AC-4.2 — counters are jump targets** ✅ *wiring* / 👁 *behaviour*
`test_editor_static.py::{counter_click_is_handled_before_the_row,rail_jump_uses_reading_order}`
```gherkin
Given page 5 has 2 low-confidence blocks
 When the ◉ counter on tile 5 is clicked
 Then the first such block in reading order is selected
  And the view scrolls to it
  And clicking the tile elsewhere jumps to the page instead
```
Pinned: the `.rc` branch precedes `.rr` (else the row handler shadows the
counter), and resolution sorts by `reading_order`. **Not pinned: that the click
actually lands.** Verified once by executing the resolver against live API data —
every counter on pages 1/2/5/7/8 resolved to a genuinely matching block.

**AC-4.3 — a rebuild never sits on the scroll path** ✅
`test_editor_static.py::rail_is_not_rebuilt_on_scroll`
```gherkin
Given the reader scrolls through the book
 When the current page changes
 Then only the .cur class moves
  And the rail is not rebuilt
```
`sync()` runs per animation frame; a full `innerHTML` write there drops frames at
book scale.

**AC-4.4 — counts refresh exactly where they can change** ✅
`test_editor_static.py::rail_repaints_where_its_counts_can_change`
```gherkin
Given a rail tile showing current counts
 When a block is edited, a threshold changes, or a filter is clicked
 Then the tile is repainted
```

**AC-4.5 — "reviewed" is a state toggle, not a selection** ✅ *shape* / 👁 *look*
`test_editor_static.py::reviewed_control_is_a_toggle_not_a_checkbox`
```gherkin
Given there are no bulk operations in the app
 When the reviewed control is drawn
 Then it is not a checkbox
  And it exposes aria-pressed
```
A column of checkboxes reads as "select rows for a bulk action". Pinned as
markup; that it *looks* like a state toggle is eyes-only.

**AC-4.6 — a clean page shows nothing rather than zeros** 👁
```gherkin
Given a page with no low-confidence blocks and no footnote breaks
 When its tile is drawn
 Then the problem row is empty
```
Absence reads faster than `0 0` when scanning hundreds of tiles.

**AC-4.7 — filters narrow the page list** 👁
```gherkin
Given the fixture book
 When the "refs" filter is active
 Then only pages with footnote breaks are listed
  And "all" restores every page
```
Verified once by execution: `refs` → pages 1,2,5,6,8; `attn` excludes reviewed
pages; `conf` reports raw machine state regardless of review.

**AC-4.8 — reviewed pages leave the attention worklist** 👁
```gherkin
Given page 10 has low-confidence blocks and is marked reviewed
 When the "attn" filter is active
 Then page 10 is not listed
  And it remains listed under "conf"
```
The distinction matters: `conf` is machine state, `attn` is machine state minus
human judgment.

### Header and panes

**AC-4.9 — a popover is never nested in a clipping container** ✅
`test_css_cascade.py::popover_is_not_nested_in_an_overflow_hidden_container`
```gherkin
Given .tgs is overflow:hidden to clip the segmented control's corners
 When the settings popover is placed in the header
 Then it is not a descendant of .tgs
```
**Added after this exact bug shipped:** the popover opened but rendered
invisibly, silently taking the legend and the confidence cutoffs with it. The
guard first asserts `.tgs` still clips, so it cannot outlive its premise.

**AC-4.10 — the settings popover shows cutoffs and the colour key** 👁
```gherkin
Given the header
 When the ⚙ is clicked
 Then the confidence cutoffs are visible and editable
  And every block type appears in the colour key
```
The failure of AC-4.9 *was* the failure of this. Markup presence is checked;
visibility is not — that needs a browser.

**AC-4.11 — controls are grouped by what they act on** 👁
```gherkin
Given the header
 Then boxes and labels sit together as scan-overlay controls
  And dim-clean sits with the cutoffs that decide what it emphasises
  And book is a link, not a view toggle
```

**AC-4.12 — the header never wraps** 👁
```gherkin
Given a viewport at or below 1000px
 Then the header stays one line at its fixed 46px
```
ROADMAP B10: when it wrapped, it overlapped the editor pane — the bug reported
as "the header disappears". A hard-to-see failure with an easy-to-misread
symptom.

**AC-4.13 — keyboard shortcuts do not fire while typing** ✅
`test_editor_static.py::keyboard_shortcuts_are_guarded_while_typing`
```gherkin
Given focus is in a text area
 When "s" is typed
 Then the character is entered
  And the skip flag is not toggled
```

**AC-4.14 — annotation text never reaches markup unescaped** ✅
`test_editor_static.py` (XSS guards)
```gherkin
Given annotation text containing HTML
 When it is shown in the editor
 Then it is assigned via .value or escaped, never interpolated raw
```

---

## 5. Known gaps

**5.1 — no browser in the test environment.** The single largest gap. Everything
marked 👁 above is unenforced for this reason, and every UI regression so far has
landed there. Closing it means a headless-browser suite (Playwright), which is a
new dev dependency and was deliberately deferred.

**5.2 — scans break past page 99.** `ingest.py` builds
`page-{n:02d}.jpg`, but `pdftoppm` pads to the width of the total page count, so
a 100+ page book writes `page-001.jpg` while the server looks for `page-100.jpg`.
Invisible on the 13-page fixture, fatal on the first real book. `render_scans`
also returns early if *any* `page-*.jpg` exists, so a partial render is never
repaired. **Unfixed.**

**5.3 — startup is serial.** `main()` fetches every page in sequence before
first paint. Fine at 13 pages, ~868 round-trips for a real volume.

**5.4 — "needs attention" is noisy on index pages.** Śloka Index tables have
per-token confidence of 0.42–0.45, so they trip the min threshold on nearly
every row — 12 of 13 fixture pages flag. Honest but low-signal; the reviewed
flag is the intended escape hatch. A per-type threshold may be the real fix.

**5.5 — no ground truth for classification.** ROADMAP B13. Until the fixture is
hand-labelled, no accuracy claim about `unit_type` or `language` can be checked,
and the Sanskrit-vs-Hindi case has no OCR'd data at all.
