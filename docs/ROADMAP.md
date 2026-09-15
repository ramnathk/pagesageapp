# Roadmap

Single status view + deferred-work checklist for the OCR viewer/editor
(`ocrapp/`). The specs own the *reasoning*; this file owns *what's done and
what's left*, so it stays short and is the one place to update.

(`README.md` documents the corpus authoring convention and deliberately carries
no roadmap. §10 of the overall design doc points here.)

## Phases

| Phase | Scope | Status |
|---|---|---|
| **1** | Render-only viewer: scan + bbox overlay ‖ OCR blocks, hover-linking, block ids, low-confidence flagging | ✅ **shipped** |
| **2** | Private editor (correct text; label `unit_type`/`language`/`script`) + public static reading site | ✅ **shipped** |
| **3** | Semantic layer: block merge/split, verse↔translation links, `canonical_id`, corpus export | 🔮 deferred |

- Phase 1 plan: [`superpowers/plans/2026-08-06-ocr-viewer-phase1.md`](superpowers/plans/2026-08-06-ocr-viewer-phase1.md)
- Phase 2 design: [`superpowers/specs/2026-08-06-ocr-editor-public-site-design.md`](superpowers/specs/2026-08-06-ocr-editor-public-site-design.md)
- Phase 2 plan: [`superpowers/plans/2026-08-06-ocr-editor-phase2.md`](superpowers/plans/2026-08-06-ocr-editor-phase2.md)
- Overall design: [`superpowers/specs/2026-08-06-ocr-annotation-webapp-design.md`](superpowers/specs/2026-08-06-ocr-annotation-webapp-design.md)
- Annotation provenance: [`superpowers/specs/2026-08-31-annotation-provenance-design.md`](superpowers/specs/2026-08-31-annotation-provenance-design.md) — the B3 model
- Persisted prefills: [`superpowers/specs/2026-09-01-persisted-prefills-design.md`](superpowers/specs/2026-09-01-persisted-prefills-design.md) · [plan](superpowers/plans/2026-09-01-persisted-prefills.md)
- Icon and colour system: [`superpowers/specs/2026-09-01-icon-and-colour-system-design.md`](superpowers/specs/2026-09-01-icon-and-colour-system-design.md) — Lucide set, provenance iconography
- Rail resize + collapse: [`superpowers/specs/2026-09-02-rail-resize-and-collapse-design.md`](superpowers/specs/2026-09-02-rail-resize-and-collapse-design.md)
- Editor shell UX: [`superpowers/specs/2026-09-03-editor-shell-ux-design.md`](superpowers/specs/2026-09-03-editor-shell-ux-design.md) — two panes, scoreboard header, issue rail; absorbs B8 and B11's remainder
- Hosting (proposed, not built): [`superpowers/specs/2026-09-01-cloudflare-hosting-design.md`](superpowers/specs/2026-09-01-cloudflare-hosting-design.md)
- OCR run settings: [`ocr-run-settings.md`](ocr-run-settings.md)
- Where books live: [`book-storage.md`](book-storage.md) — one `books/` dir, one manifest, `test:` flag
- Acceptance criteria: [`acceptance-criteria.md`](acceptance-criteria.md)
- What can be wrong with a page: [`issue-types.md`](issue-types.md) — the
  page/block-level problems a scanned text can have, and what we do about each
  today (book-level capture problems stay in this file)

## Running the tests locally

`python3 -m pytest ocrapp` should report **192 passed**. If you also see two
failures in `test_ingest.py` (`test_render_scans_produces_13_pages`,
`test_render_scans_is_idempotent`) with `Syntax Error: Couldn't find trailer
dictionary`, that is **not a regression** — it means Git LFS has not fetched
`books/kalikapurana/source.pdf`, so `pdftoppm` is being handed a ~130-byte
pointer file. Check with `git lfs env | grep FetchExclude`: a `FetchExclude=*`
(the CGNAT/proxy workaround) skips LFS objects. Fetch it with
`git lfs pull --include='books/kalikapurana/source.pdf'` — or leave it, since
these are the only two tests that need a real PDF.

## Backlog — Phase 2.5 (editor usability)

Raised 2026-08-07 after the first real session with the shipped editor. Mostly
**captured, not planned** — no design or sequencing decided for the open items.
Ordered roughly by how much friction each one causes during actual annotation
work.

**Shipped so far:**
- 2026-08-19 — B10 + B11 (header), B7 (resizable panes), B17 (book-view link)
- 2026-08-19 — footnote marker ↔ text linking (a Phase 3 item, pulled early)
- 2026-09-01 — **B3** (per-field provenance, all three layers), B15 (single
  `books/` layout), B16 (`test:` flag), B20 (scan filename padding), B19
  (footnote counterpart highlight), multi-book picker
- 2026-09-02 — B22 (rail drag-resize + collapse)
- 2026-09-02 — B18 (manual footnote linking by pasted block id)
- 2026-09-03 — **B8** (index of manual edits) and **B11**'s remainder
  (scoreboard header, editor-as-a-state, issue-level rail rows) — see
  [`editor-shell-ux`](superpowers/specs/2026-09-03-editor-shell-ux-design.md)
  and its [task-8 verification report](../.superpowers/sdd/2026-09-03-editor-shell-ux/task-8-report.md)

Driven by real annotation sessions rather than the original ordering.

### Open items, in current priority order

Re-sorted 2026-09-02 after auditing the code (B3 done changes what's on top):

| # | Item | Why here | Blocked by |
|---|---|---|---|
| 1 | **B1** pre-fill the textarea | Highest friction: correcting a block still means retyping it | nothing — see the ⚠️ below |
| 2 | **B2** save feedback | A failed save silently loses an annotation | nothing |
| 3 | **Block merge** (Phase 3) | Real fixture cases waiting (`-p1-006`+`-007`); design decided | nothing |
| 4 | **B8** index of manual edits | Now cheap — B3 defines "human-edited" and the data is one fetch away | B3 ✅ |
| 5 | **B9** error logging | Wanted mainly to support B2 | nothing |
| 6 | **B13** → **B14** → **B12** | The classification cluster; B13 (hand labels) gates both others | sequential |
| 7 | **B4** `unit_type` count, **B5**/**B6** geometry heuristics | Open questions, low friction; B5/B6 largely superseded by the LLM decision | — |

**B18** (manual footnote link) shipped 2026-09-02 — see the Bugs list below.

⚠️ **B3 did not unblock B1 as much as this file implied.** The backend strips
values matching their prefill (`annotations.py:53-58`), but `prefill["text"]` is
`None` (`annotations.py:90`), so a pre-filled OCR string is *not* stripped and
would still store as an edit. B1 needs its own "unedited" flag on top of B3, not
just B3.

### Bugs (`[x]` = fixed; the diagnosis is kept, it is the useful part)

- [ ] **B1. Editing a block should pre-populate the text area.** Today the OCR
      text is only the `placeholder` (grey, vanishes on typing), so correcting a
      block means retyping it from scratch. That was a deliberate choice —
      `text: null` means "unedited", and pre-filling makes every visited block
      look edited — but it makes the primary workflow unusable.

      **Decided (2026-08-07): pre-filling must not count as an edit.** Track
      "unedited" separately from "text area is empty" rather than inferring it
      from content — otherwise every visited block reads as edited, which is the
      noise this is meant to avoid. Fallback if that proves fiddly: an explicit
      "load OCR text" button, so only deliberately-touched blocks are marked.

      ⚠️ **Verified 2026-09-02: B3 shipping did not fix this.** B3 built the
      provenance model, but `text` is not a prefilled field — `defaults_for()`
      sets `text: None`, so `update()`'s strip-if-equal-to-prefill never fires
      for a pre-filled OCR string, and it would store as a genuine edit. The
      textarea today still sets `value` from the stored annotation only and
      leaves OCR text in `placeholder`. B1 needs `text` brought into the prefill
      model (or its own unedited flag) — B3 is the foundation, not the fix.

- [x] **B10. Header bar: pin it, and stop it eating vertical space.** ✅ Done
      2026-08-19. Bar compacted to a fixed 46px that no longer wraps, and the
      editor rail's `top` moved to match it, so the overlap is gone. Original
      report and diagnosis kept below, since the reported symptom was not the
      bug.

      Originally reported as
      "disappears on scroll" — measured in a browser, and the bar is already
      `position: sticky; top: 0` and stays pinned at 3000px scroll. The real bug
      is different and worse: at ≤1000px wide the controls wrap to a second line,
      the bar grows 40px → 71px, and **the editor rail is hardcoded to
      `top: 44px`, so the header now overlaps the editor pane.** That overlap is
      almost certainly what read as "disappearing". Fix the height coupling (CSS
      variable or `position: sticky` on the rail too), not the pinning.

- [x] **B11. Break the header apart — legend, toggles, filter, page nav.** ✅ Done
      2026-08-19 (first pass), **remainder done 2026-09-03**. Legend + confidence
      cutoffs moved into a `?` popover, the three
      toggles became a segmented control, and page nav is now
      `◀ [7] / 868 ▶` — a number input, so it is constant-width at any book
      length. Original framing below. Four
      unrelated control groups share one bar (6 legend swatches + 3 checkboxes +
      13 page links), which is what forces the wrap in B10. Tuck them away:
      legend → collapsed pill or a hover/click popover in a corner; the three
      toggles → a small settings menu; keep only the low-confidence filter inline,
      since it doubles as the proofreading worklist (B8).

      **Remainder (2026-09-03):** the view toggles and threshold popover moved
      into a single `⋯` menu; the header is now two rows — row 1 book/page-nav/
      `⋯`, row 2 a scoreboard of four clickable counts (`fn`/`low`/`edited`/
      `unreviewed`) that double as the B8 index and as rail filters. A single
      `--barh` CSS variable now drives every offset that used to be a hardcoded
      header-height number (rail top, rail toggle top, scan sticky offset),
      closing the class of bug B10 originally reported. Design:
      [`editor-shell-ux`](superpowers/specs/2026-09-03-editor-shell-ux-design.md).
      Verified in headless Chrome at 1400px and 800px — see the task-8 report
      linked above. One pre-existing (not new) behavior worth noting for future
      verification passes: `app.css`'s `@media (max-width: 900px)` rule
      `display: none`s the rail and its toggle entirely below that width, so
      an 800px check that measures the rail's `getBoundingClientRect()` will
      read all-zero coordinates that can look like a header/rail overlap but
      aren't one — the element simply isn't in layout. Confirm `display` before
      reading geometry at narrow widths.

      **Page nav does not scale — this is the load-bearing part.** It renders one
      link per page (13 today, 1000 for a real volume). Proposed replacement: a
      "go to page" number input plus prev/next, using the printed page number
      (`684`) rather than the OCR index, since that's what a reader cites. A
      scrubber or a virtualized list are alternatives, but the input is the lazy
      option that works at any book length.
- [ ] **B2. Save feedback is too weak, and failures are nearly invisible.**
      There is a `toast("saved")` / `toast("save failed")`, but the toast is
      transient and identical in weight for both. A save *can* fail (server
      down, disk full, permissions) and the annotation is then only in the DOM —
      it looks saved and is lost on reload. Wants: per-field state, a persistent
      error rather than a 1.2s toast, and a retry.

### Provenance and simplification

- [x] **B3. Per-field provenance indicator: manual vs. guessed.** ✅ **Done
      2026-09-01**, across three commits (`ad8ead5` count human edits only,
      `3c19b1f` persist the guesses, `7214077` mark inferred fields). Design:
      [`annotation-provenance`](superpowers/specs/2026-08-31-annotation-provenance-design.md),
      [`persisted-prefills`](superpowers/specs/2026-09-01-persisted-prefills-design.md),
      [`icon-and-colour-system`](superpowers/specs/2026-09-01-icon-and-colour-system-design.md).

      **Data layer:** `annotations.update()` keeps only what *diverges from the
      prefill*, testing equality-with-prefill rather than falsiness — so
      `skip: false` on a header block survives as a real human decision instead
      of being stripped as empty. `prefill_of()` reads the frozen prefill from
      `blocks.json` with a `defaults_for()` recompute fallback.

      **UI layer:** the frontend keeps stored annotations (`ANN`) and guesses
      (`PRE`) as *separate maps* and merges them for display only, so a guess can
      never inflate the edit count. Each guessable field carries an icon —
      sparkles for machine-guessed-unvetted, diamond for vetted — greyed out when
      the human has overridden it, and clickable to confirm the guess as-is.

      The item's original note is now resolved: the `script` pre-fill and the
      `header` auto-skip are no longer unmarked guesses. Indicators cover the
      three guessable fields (`unit_type`, `script`, `skip`); `text`, `language`
      and `notes` have none because nothing prefills them.
- [ ] **B4. Are five `unit_type` values too many, especially crossed with
      `language`?** Question raised, not yet answered. Constraint to check
      first: the vocabulary is deliberately corpus-compatible (`README.md`
      frontmatter), so simplifying here means either diverging from the corpus
      spec or changing both together. Worth asking whether `transcription` and
      `reference` earn their place, and whether some `unit_type`×`language`
      pairs are unreachable.

### Classification — DECIDED: use an LLM, batched

**Decision (2026-08-07): use an LLM via the Batch API for `unit_type` and
`language`.** Keep the deterministic rules where they already win. This
supersedes the earlier no-AI framing, which rested on a cost assumption that
measurement disproved.

**Which model is an open question — start at `claude-haiku-4-5`, escalate if the
eval says so.** It is the cheapest option and the task shape suits a small model
(five fixed labels, short inputs, no reasoning chain). But this is *not* generic
classification: it needs to recognise that `aṣṭādaśabhyastu pṛthak purāṇam yattu
dṛśyate /` is a Sanskrit śloka in IAST — Latin script, not English — and to tell
Sanskrit from Hindi in shared Devanagari. Indic competence is exactly where
small models degrade first, and English benchmark scores do not predict it.
Escalation path is Haiku → Sonnet, decided by B13's ground truth, not by guess.

**Not Gemini Flash** — not on quality grounds, on structural ones. This repo is
Anthropic-tooled throughout (`.claude/`, skills, plugins); a second provider
means a second SDK, key, and failure mode for a job that costs ~$3 a book. If
Haiku fails the eval the next rung is Sonnet, not a cross-vendor swap. Revisit
only if both Anthropic tiers disappoint *and* cost somehow starts mattering.

| Task | Approach | Why |
|---|---|---|
| `mula` detection | **LLM** | Geometry caps at 80% precision and the errors are categorical, not tunable — see below |
| Sanskrit vs. Hindi | **LLM** | Language identity is a judgment about meaning; no character rule reaches it |
| `header` auto-skip | **Keep the rule** | Already 100% on all 26 blocks, deterministic, free |
| Script detection | **Keep the rule** | Unicode ranges are exact |

**Why geometry loses.** `width < 35%` predicts verse at **80% precision / 100%
recall** on the fixture. The 20 false positives are a *category* the geometry
cannot fix — narrow because of layout, not because they're verse:

```
p6 w=20.7%  '—Kṛtya-kalpataru, Part I, p. 30'      ← citation fragment
p6 w=21.5%  '(I) Kūrma-P. 1.1.17-20 (12th)'         ← citation fragment
p6 w=33.3%  '"aṣṭādaśabhyastu pṛthak purāṇam ...'   ← IAST śloka in English prose
```

The third is the point: that **is** Sanskrit verse, transliterated, quoted
inside English prose. Geometry sees "narrow box"; a reader sees a śloka with a
pāda break at the `/`. The distinguishing evidence lives in the text, which
geometry structurally cannot reach. Patching it means adding daṇḍa detection,
`॥४८॥` matching, and citation-shape rules — reimplementing a language model,
badly.

**Cost is not a constraint.** Measured against the real corpus:

| Scope | Blocks | Batch API cost |
|---|---|---|
| 13-page fixture | 237 | **~$0.04** |
| 300-page book | ~5,500 | **~$0.89** |
| 1000-page book | ~18,000 | **~$2.95** |

Basis: 76 KB of UTF-8 across 237 non-header blocks, ~120 tokens/block of
scaffolding, ~15 out. `claude-haiku-4-5` is $1/$5 per MTok; the Batch API halves
it. Devanagari costs ~2× Latin per character (2.4 vs 1.1 UTF-8 bytes), so
Sanskrit-heavy books run higher than page count suggests — still under $6.
Estimated from byte counts, **not a metered run** (no credentials configured, so
`count_tokens` was never called); verify against the first real batch.

**What we accept by deciding this:** a network dependency in a repo that is
otherwise offline-capable (the *editor* keeps working offline — only this
enrichment pass needs the network), non-deterministic output, and — for
`language` — overriding the spec's rule that it is never auto-detected. That
rule stands for *human* annotation; an LLM guess is not a human judgment, which
is exactly why it must be marked as a guess (B3) and stay reviewable.

- [ ] **B12. Batch classification runner.** The corpus is books, not pages —
      ~18,000 blocks for a single 1000-page volume, and many volumes. This is a
      long-running, resumable, restartable job, not a script you babysit. It must
      survive being killed halfway and picked up tomorrow.

      **Tracking — reuse the existing layers, do not invent a parallel store:**
      - Work unit is the Phase 1 block id (`kalikapurana-p7-002`). Already
        stable and already the key for everything else.
      - Results land in `annotations.json` with provenance (B3) marking them
        `guessed`, never `manual`. **A guess must never overwrite a human edit** —
        that is the one hard rule; `annotations.py` already merges rather than
        replaces, so build on that.
      - "Done" is derivable, not separately tracked: a block is done when it has
        a `guessed` or `manual` value for the field. **Resume = re-derive the
        unprocessed set**, so a crashed run costs nothing but the in-flight batch.
      - Batch job ids and their state belong in a **sidecar** (`batch-runs.json`,
        gitignored — it is derived and disposable), keyed by block id range. It
        records submitted/completed/failed per Anthropic batch id so a resumed
        run can poll an in-flight batch instead of re-submitting and re-paying.

      **Runner requirements:**
      - `--dry-run` printing block count and estimated cost before spending.
      - `--limit N` / `--pages A-B` so a run can be scoped and sanity-checked
        before committing to a whole volume.
      - Idempotent: re-running skips already-classified blocks by default;
        `--reclassify` forces, but still refuses to touch `manual` values.
      - Progress output that survives redirection to a log (counts, not a
        spinner) — this runs for a long time unattended.
      - Prompt caching on the instruction+schema prefix, which is identical
        across every block.

      ⚠️ **Report accuracy split by confidence band.** The classifier runs on raw
      OCR, including garbled low-confidence blocks (`vedodharma-nūlam/tadvidēm
      smṛtiśile`). A model will label mangled text confidently, and that
      confidence is unearned. A single aggregate accuracy number flatters the LLM
      on exactly the blocks a human most needs to review. Consider **not
      classifying** blocks below the 0.85 confidence threshold at all — they are
      already the proofreading worklist, and a guess there is worth less than the
      human pass those blocks are getting anyway.

      **Depends on B13 (ground truth) and B14 (harness)** — do not ship a
      classifier whose accuracy has never been measured.

- [ ] **B14. Evaluation harness — standalone, re-runnable, corpus-wide.**
      A real harness, not a one-off script: the model question recurs on every
      prompt tweak, model release, and re-OCR, and each time it must be
      answerable by one command against the same fixed set.

      **Requirements:**
      - **Independently runnable at any time**, decoupled from the classifier
        and the editor: `python3 -m ocrapp.eval [--model ...] [--book ...]`.
        Never a step inside the B12 batch runner — the point is to grade that
        runner from outside.
      - **Runs over every book with ground truth, not one fixture.** Iterate
        `books.yaml`, pick up each book with a labelled set, and report
        **per-book *and* aggregate** — an aggregate alone hides a model that
        collapses on one edition's typography or script mix.
      - **Accuracy split by confidence band** (≥0.85 vs below), per the B12
        warning. A single number flatters the model on garbled OCR.
      - **Per-field scoring** — `unit_type` and `language` scored separately;
        they have different difficulty and different failure modes. Include a
        confusion matrix, since *which* labels get swapped is the actionable
        part (`mula` vs `translation` is a different problem from `reference`
        vs `commentary`).
      - **Compare models on the identical set** so Haiku vs Sonnet is one
        command and a table, not two ad-hoc runs. Record model id, prompt
        version, and date with each result so a regression is attributable.
      - **Baseline row included**: score the 80%-precision width heuristic
        alongside the models. If an LLM cannot beat it, that is the finding.
      - **Offline replay** — cache raw model responses so re-scoring after a
        metric change costs nothing and needs no network.
      - **Committed results** (`docs/eval-results.md` or similar) so accuracy
        over time is visible in git history rather than living in a terminal
        someone closed.

      ⚠️ **"Entire test set of books" is one book today.** Only the Kālikāpurāṇa
      is OCR'd. The three Mahānirvāṇa PDFs in `sample files/` have no OCR output
      — and `san with hindi-ch4 mahanirvana.pdf` is the **only** source of the
      Sanskrit-vs-Hindi pairing, which is the single hardest thing the eval is
      meant to measure. Build the harness multi-book from the start, but expect
      it to report on one book until those are OCR'd. **The Sanskrit-vs-Hindi
      accuracy number is unobtainable until then** — do not let a strong
      Kālikāpurāṇa score imply the language task is solved.

- [ ] **B13. Hand-labelled ground truth set — do this first.** Nothing else in
      this section can be evaluated without it, including the model choice.
      Label the 237 fixture blocks by hand with `unit_type` + `language`. One-time
      cost; also the regression baseline for every future prompt or model change.

      Once it exists, the model question answers itself for pocket change: score
      Haiku (~$0.04) against it, and if it disappoints, re-score Sonnet on the
      same set (~$0.30). Two real numbers beats any amount of speculation about
      whether a small model is "good enough" at Sanskrit. **B14 is the harness
      that runs that comparison**; this item is the labelled data it grades
      against.

      Label in the editor rather than a side format — it already writes
      `unit_type` and `language`, and `annotations.json` is already committed.
      A labelled book is then just a book whose annotations are marked `manual`
      (B3), which keeps ground truth in the same shape as production data and
      avoids a parallel schema that drifts.

### Heuristics (geometry and Unicode only — the no-dependency option)

- [ ] **B5. Guess `mula` from block geometry.** Measured on the fixture: verse
      blocks are **29–35%** of page width vs. **~40%** for prose. But the
      hypothesis as originally framed — *indentation/left-offset* — does **not**
      hold: page 7's verse blocks start at `L=65/76` against prose's `L=62`, so
      the left edge barely moves. **Width is the signal, not offset.** Combined
      with a high Devanagari ratio it looks promising, though every candidate on
      page 7 is already `type: text` from Mistral, so this adds information
      rather than restating it. Needs a real precision/recall check against
      hand-labelled blocks before being trusted, and must surface as a guess
      (B3), never as a silent write.
- [ ] **B6. Guess `language` for `mula` units without AI.** Feasible in the
      narrow case: Sanskrit vs. English is trivially separable by script, which
      the existing `script` detection already does. The genuinely hard case —
      **Sanskrit vs. Hindi, both Devanagari** — is *not* present in this
      fixture at all (88 Devanagari blocks, zero Hindi), so any heuristic built
      now would be validated against data that cannot exercise it. The
      Mahānirvāṇa extracts have the Sanskrit+Hindi pairing and are not yet
      OCR'd. Cheap non-AI signals exist (Hindi postpositions `का/के/की/को/में`,
      `है/हैं` verb endings, absence of Sanskrit sandhi/case endings) but should
      be built and tested against that data, not this.

      Cross-check against **B12**: for the Sanskrit-vs-Hindi case specifically,
      an LLM is likely to beat a postposition heuristic, and at these prices the
      cost argument for hand-rolling one is gone. The stronger argument for a
      heuristic here is determinism and no network dependency — not price.

- [x] **B15. Migrate to the single `books/` layout.** ✅ **Done 2026-09-01**, per
      [`book-storage.md`](book-storage.md). The sample moved from an OCR-export
      folder name at the repo root to `books/kalikapurana/`, with its PDF
      alongside as `source.pdf` and the confidence-off counter-example run in
      `books/kalikapurana-noconf/`. `config.py` now derives `ocr_dir` and `pdf`
      from the slug (both still overridable), so `books.yaml` carries metadata
      rather than paths, and the fixture path is hoisted into
      `ocrapp/tests/conftest.py` instead of being hardcoded ~30 times.

      **Two parts deliberately not done**, still open:
      - `test: true` was **not** implemented — with one book in the manifest it
        buys nothing. See B16.
      - LFS needed no change: `.gitattributes` already ends with a catch-all
        `*.pdf filter=lfs`, so `books/**/*.pdf` was redundant.

      **Revised 2026-08-08: one directory, not two.** The earlier plan split
      `fixtures/` from `books/` with a manifest each. Since neither directory nor
      `fixtures.yaml` was ever created, nothing is being undone — every book now
      goes in `books/<slug>/` under the single `books.yaml`, and test samples are
      marked `test: true` there. Path stops encoding what metadata carries better.

      ⚠️ `.gitignore` needed fixing *before* the move, not after: the working
      rules were `*/_scan/` and `*/blocks.json`, which match only one level deep
      and worked by accident while the OCR dirs sat at the repo root. Under
      `books/<slug>/` they'd have stopped matching and `blocks.json` would have
      silently become tracked — beside `annotations.json`, which must stay
      tracked. Now `**/_scan/` and `**/blocks.json`, verified at both depths.

- [x] **B16. Decide the fate of the `test: true` flag.** ✅ **Done 2026-09-01** —
      implemented rather than cut. `Book` carries `test: bool = False`,
      `load_books` reads it, and `conftest.py` exposes a `test_books` fixture
      applying the filter. It *skips* when no book is flagged rather than
      falling back to every book, so the safety property fails loudly instead of
      quietly widening. The real manifest is guarded by a test asserting
      `kalikapurana` is the only flagged book.

      ⚠️ Weaker isolation than the two-directory plan, accepted knowingly: a flag
      makes a test writing a real book's `annotations.json` unlikely, where a
      directory split made it impossible. Revisit if it ever actually happens.

- [x] **B20. Fix the scan filename padding bug.** ✅ **Done 2026-09-01.**
      (Renumbered 2026-09-02 — was a second "B17", colliding with the book-view
      link below.)
      `scan_path()` hardcoded `page-{n:02d}.jpg`, but `pdftoppm` pads to the
      width of the *total* page count — `page-3.jpg` in a 9-page book,
      `page-03.jpg` at 13, `page-003.jpg` at 105. Two digits matched the 13-page
      fixture and nothing else, so **every book of 100+ pages served 404s for
      every scan**, and books of ≤9 pages broke too. Verified against real
      `pdftoppm` output at 9/13/99/105/1200 pages.

      Now globs the rendered directory and compares the stripped digits, so it
      reads whatever width was actually written rather than predicting one. The
      glob is on the digits (`page-*3.jpg` + exact compare) rather than a prefix,
      which would otherwise match `page-13` and `page-103` for page 3.

### Ergonomics

- [x] **B7. Resizable panes.** ✅ Done 2026-08-19. Two drag handles (scan↔text,
      text↔editor); widths persist in `localStorage`. The original `reset panes`
      button was **removed 2026-09-01** (`434d143`) as redundant once
      `closeEditor` existed — so the collapsed-rail edge case below is now
      reachable only by dragging a pane shut, not by a reset.

      Went with a CSS grid gutter over `resize: horizontal` — the native
      property resizes only its own element, and the scan/text split has to move
      *two* panes against each other. Widths live in two `:root` custom
      properties (`--scanw`, `--edw`) because `.cols` is rendered per page, so
      per-page state would drift between pages.

      ⚠️ Both `--edw` consumers floor their width (`#app` padding at 16px, the
      grip at 8px). Without that, collapsing the editor to 0 left the text column
      running underneath the drag handle. Same reason `select()` reopens a
      collapsed rail at 320px: clicking a block while the rail is collapsed
      otherwise selected it into a zero-width editor with no way back.
- [x] **B22. Page rail: drag-to-resize and collapse.** ✅ **Done 2026-09-02.**
      Design:
      [`rail-resize-and-collapse`](superpowers/specs/2026-09-02-rail-resize-and-collapse-design.md).
      The rail was the last fixed-width pane; it now gets the same two
      affordances as the others, reusing `drag()`, `.grip`, and the existing
      `--railw` variable rather than adding a third pattern.

      **`setRail()` floors at 120px, not 0** — below that the page tiles and the
      five filter chips stop being legible, and the floor means a drag can never
      strand the grip somewhere it cannot be grabbed back from. Drag and collapse
      stay separate mechanisms: a drag never hides the rail.

      **The toggle lives outside `nav#rail`.** It collapses the rail to a true
      0px and is the only way back, so inside the rail it would collapse with it
      and strand the user. Shown, it sits at the rail's top-right as `«`; hidden,
      it detaches to a floating `»` at the viewport edge. Collapsing writes the
      flag but leaves `localStorage.railw` alone, so reopening returns the
      dragged width instead of resetting to 164px.

      Verified in headless Chrome at 1400px and 800px: drag moves rail and
      content together, floor clamps at 120px, collapse zeroes both consumers,
      state survives reload, `aria-expanded` tracks. Six static guards added
      (192 → 198 tests), each mutation-tested.

      ⚠️ **Fixed a pre-existing bug while here:** at ≤900px the rail hides but
      `#app` kept a 164px gutter — dead space where the rail had been. Two
      failed fixes found the cause: the `@media` rule was losing to the later
      `#app` rule, *and* zeroing `--railw` in CSS does not work either because
      `wirePanes()` writes it as an **inline style on `:root`**, which outranks
      any stylesheet rule. Hence `padding-left: 0 !important` — the only
      `!important` in the file, commented in place. Anything else that needs to
      override a pane variable responsively will hit the same wall.

- [x] **B17. "Book view" link from the editor to the reflowed reading view.**
      ✅ Done 2026-08-19. `GET /preview/{slug}/` renders the reading view on
      demand; a header link opens it in a new tab. Renders per request, so it
      always reflects saved annotations with no separate
      `python3 -m ocrapp.build_site` step.

      Reuses `build_site`'s `reflow()` + `render_book()` rather than `build()`:
      `build()` filters to `published` books, and this has to work on a fixture
      without flipping that flag. **The publication allowlist still governs what
      reaches the public site** — this route is local-editor-only and does not
      weaken the Phase 2 gate (spec §6a).

      ⚠️ Two links in the generated markup assume a built `site/` tree and are
      rewritten in the response: `../style.css` → `/site.css`, and the "all texts"
      `../` → `/` (which would otherwise 404 under `/preview/`). If
      `render_book()`'s markup changes, `test_preview_rewrites_built_site_links`
      is what catches it.

- [x] **B19. Highlight a block's footnote counterparts on select.** ✅ Done
      2026-09-01 (`56d6d14`). Selecting a block rings every counterpart its
      footnote links point to (dashed outline) and replays a one-shot flash, so a
      marker and its note are visibly paired without reading ids. Honours
      `prefers-reduced-motion`; scrolling is counterpart-only. Five tests in
      `test_editor_static.py`.

- [x] **B18. Manually link an orphaned `references` block to its marker.** ✅
      Done 2026-09-02 (`feat/manual-footnote-linking`, 9-task plan). Footnote
      linking (Phase 3 entry below) already reconciles most markers
      automatically, but the fixture leaves **4 markers with no note and 7 notes
      with no marker** — mostly OCR losses where the marker digit was eaten by a
      Devanagari mātrā. Those are unfixable by geometry and need a human: select
      the body block, paste the target note's block id into its "cites
      footnotes" list, and the app appends a `[^N]` token to the text for the
      human to position.

      Design constraint (corrected from the original entry above): links are
      computed at registry-build time into `blocks.json`, which is **derived and
      regenerated at every ingest** (and, as of this branch, committed) — a
      manual link persists in `annotations.json` instead,
      as a `footnote_links` list on the **body** block (`[{target, n}, …]`), and
      is overlaid onto the computed links at read time (`ocrapp/manual_links.py`
      `apply_links()`), never baked into `blocks.json`. Marker **position** is
      not stored in the record at all — it lives in the text as a `[^N]` token,
      resolved to on-page pixel position the same way OCR-detected markers are.
      Same override-a-guess pattern as B3's manual-vs-guessed provenance.

      Two things beyond B18's original scope rode along on this branch:
      committing `blocks.json` (implementing R1 of
      `docs/superpowers/specs/2026-09-01-cloudflare-hosting-design.md`, so the
      registry is no longer purely derived-and-gitignored), and renaming the
      text-layer fields (`content`→`ocr_content`, `text`→`human_edited_content`).

      **Four findings after the 9 tasks passed review** — recorded in the spec
      (§4, §6, §7a) because each is a standing requirement, not a fixed bug:

      1. *Refs must match markers by number, not list position.* The renderer
         paired the k-th token with the k-th ref, which only held because the
         geometric linker emits refs in text order. The overlay appends, and the
         workflow has the human **move** the token — so a manual marker moved
         ahead of a geometric one rendered each with the other's digit and href,
         silently, on the published page. All nine per-task reviews missed it:
         no test fed an overlay result through `_with_markers()`.
      2. *All three read paths need the overlay*, not just the two server
         routes. `build_site.build()` was missing it, so links showed in preview
         and vanished from the published site.
      3. *`annotations.json` writes must be atomic.* Two `uvicorn` servers on
         one books directory wrote the file; the shorter write left the longer
         file's tail behind, yielding two JSON documents in one file. Since
         `load()` is on every read path, that took down every page with a bare
         `JSONDecodeError` naming nothing — and cost one unrecoverable edit.
         `save()` now writes a temp file and `os.replace()`s it; `load()` names
         the file and says it cannot be regenerated.
      4. *A rejected paste must stay visible.* Block ids are lowercase, so a
         capital letter read as "nothing happened" once the toast faded. Ids now
         resolve case-insensitively, and an unresolvable row keeps a red border.

      Still unverified: the editor UI has never been click-tested end to end
      beyond the manual session that surfaced findings 3 and 4.

- [x] **B8. Index of all manual edits, reachable from anywhere.** ✅ Done
      2026-09-03. The scoreboard's `edited` count is the persistent toolbar
      affordance: it shows the book-wide human-edited total and, clicked,
      filters the rail to one row per edited block (`issueRows("edited")`,
      built from the same `annotated()` predicate the badges already used —
      no new endpoint, no second source of truth). Each row jumps straight to
      its own block. Design:
      [`editor-shell-ux`](superpowers/specs/2026-09-03-editor-shell-ux-design.md).
      Verified in headless Chrome — task-8 report linked above.

      Original framing below, for the record. A summary view
      listing every human-edited block with a jump link to its page/block.
      Should be a persistent affordance in the toolbar, not a separate page.

      **Unblocked 2026-09-01: B3 shipped**, so manual edits are now
      distinguishable from pre-filled guesses (otherwise the index would just be
      "every block"). This is now cheap — `GET /api/books/{slug}/annotations`
      already returns the stored records, and the frontend's `annotated()`
      already defines "human-edited". Filter that payload; no new endpoint.

      Note the toolbar already has a *different* affordance that should not be
      confused with this one: the needs-attention counter with `n`/`N` jump,
      which is a cursor over **machine-flagged** work (low confidence, footnote
      breaks, unvetted guesses), not a listing of human edits. That counter
      button was itself removed in the 2026-09-03 rework (folded into the
      scoreboard), but the `n`/`N` keyboard path it drove survives unchanged
      (`workIds()`/`moveWork()`), confirmed still working in the task-8
      verification pass.

- [ ] **B23. Dual-content display covers text-shaped blocks only.**
      Not a bug to fix — a deliberate, standing limitation surfaced while
      implementing the editor-shell-ux dual OCR/correction display (B11's
      remainder). `blockContent()` returns early for `image`, `table`, and
      `title` block types, so a human correction to one of those 15 fixture
      blocks (7 `title`, 7 `table`, 1 `image` of 261 total) renders as OCR
      text alone — the `.bd-ocr`/`.bd-fix` pair never appears. `references`
      and `header` blocks *do* fall through to the shared text branch and are
      covered normally. Left alone deliberately: fixing it means either
      duplicating the pair-rendering logic into three more branches or
      restructuring `blockContent()` around it, and "what does a two-version
      display of a rendered table even look like" is a design question the
      spec never asked. Revisit only if a real annotation session needs to
      correct one of those 15 blocks and the single-version view proves
      actually confusing in practice.

- [ ] **B24. The editor eagerly fetches and renders every page into one
      scroll — this is the same scalability shape B8's summary endpoint was
      built to avoid, just not yet applied here.** `app.js`'s `main()` loads
      the whole book's `blocks.json` and renders all pages up front. The
      13-page fixture's `blocks.json` is 317 KB, which extrapolates to
      roughly **21 MB for an 868-page volume** (the working example used
      throughout this file for "a real book").

      **Both new routes — `GET /api/books/{slug}/summary` and
      `GET /api/books/{slug}/issues?kind=` — exist, are tested, and are
      deliberately unused by the editor.** With every block already resident
      in the frontend's `SCORES` map (populated by that same eager
      `blocks.json` fetch), fetching either one would be a second source of
      truth for data already in memory. That is not hypothetical: the
      scoreboard originally *did* read `/summary`, and because it fetched
      once at load while the rail derived its rows live, the header count and
      the rail rows it filtered to disagreed after the first edit. The fix
      (`computeTotals()`, commit `d9c8c66`) was to delete the fetch, not to
      add a refetch — a refetch can still disagree for the length of one
      round trip, which is the same bug wearing a disguise.

      Say this plainly rather than implying the routes are load-bearing:
      **neither is used today.** They are the right shape for when the page
      loop itself is paginated, at which point the frontend will no longer
      hold every block and server-side counting becomes the only option.
      `ocrapp/summary.py` is where that logic lives and it is worth keeping
      warm — but paginating the page loop is Phase-3-scale work, not part of
      this plan.

### Accuracy

- [ ] **B21. VLM second pass on low-confidence blocks.** (Renumbered 2026-09-02
      — was a second "B16", colliding with the `test:` flag item above.)
      Mistral scores 77.6
      chrF++ on real printed Sanskrit scans; Claude Opus 4.7 hits 82.2 and
      Gemini 2.5 Flash 86.3. For blocks below the 0.85 threshold, crop to
      Mistral's bounding box and have a VLM re-read *that crop only* — geometry
      stays fixed, the VLM contributes characters into an already-minted block.
      **Never let a VLM mint blocks**: they emit coordinates as generated
      tokens, the same failure that got `document_annotation` rejected in spec
      §6a. Claude needs no new vendor or key; Gemini scores higher but its
      4.1-point edge is inside the noise of a single-author benchmark — decide
      on the 13-page fixture, not the paper. Test first whether it can rescue
      page 1's `vedodharma-nūlam` (0.83): that block is genuine print
      degradation, and if a better reader can't fix it, the pass may not pay for
      itself. Full evidence: [`docs/sanskrit-ocr-model-choice.md`](sanskrit-ocr-model-choice.md).
      Overlaps B14's eval harness — reuse its confusion-matrix scoring rather
      than building a second one.

### Operations

- [ ] **B9. Error logging.** No log file today; uvicorn's console output is all
      there is, and frontend errors go only to the browser console. Wants
      non-verbose server-side error logging (failed saves especially, given B2)
      and a way to see frontend errors without DevTools open.

## Deferred — Phase 3 (the semantic layer)

Phase 2 keeps OCR blocks exactly as Mistral produced them. That is enough for
reflowed reading and **not** enough for corpus export. Full analysis in §7 of the
Phase 2 design; the short version:

- [ ] **Block merge/split** — the blocker. OCR blocks are not 1:1 with verses:
      page 7's verse 48 spans blocks 2–3 (with block 3 also starting the next
      verse); page 5's block 4 holds ten lines of quoted verse. Verified on real
      data. Nothing else in Phase 3 works without this.

      **Merge is wanted in the editor now, ahead of split** — e.g.
      `kalikapurana-noconf-p1-006` + `-007` are one passage broken in two by
      OCR. UI: multi-select adjacent blocks (shift-click) → `merge`. Same
      persistence constraint as B18: `blocks.json` is derived and gitignored, so
      a merge must live in `annotations.json` as a group of member ids (keep the
      lowest member id as the merged block's id so its existing annotations
      survive), with content concatenated and the bounding box unioned at read
      time. Merges that span members carrying footnote links have to carry those
      links through.

      **Status: design only, no code** (verified 2026-09-02). Added by `321e48d`
      alongside B18. Every `merge` in `ocrapp/` today is dict-merging of
      annotation records, not block merging; selection is a single scalar id, so
      multi-select is the first thing to build.
- [ ] **Verse ↔ translation linking** (`translated_from`) — page 7 is a
      facing-translation edition, so the pairing is recoverable but unrecorded.
- [ ] **`canonical_id` assignment** — the corpus join key; needs a UI, since it
      is a human judgment against a chosen reference edition.
- [ ] **`verse_number_in_book`** — extractable from printed markers (`॥४८॥`) but
      needs human confirmation.
- [ ] **`comments_on`** for commentary units (always a list).
- [ ] **Corpus export** — `POST /export` writing README-format `corpus/**/*.md`.
- [x] **Footnote marker ↔ text linking** ✅ Done 2026-08-19, ahead of the rest of
      Phase 3 — it needed none of the semantic layer, only geometry + content.
      `ocrapp/footnotes.py` matches a body marker's digit to a `references`
      block's leading number **within the detected column**, reusing
      `layout.assign_columns()`. Links are computed at registry-build time into
      `blocks.json` (derived, so no migration) and consumed by the reading view;
      unreconciled cases get an editor badge.

      **Measured on the fixture: 20 markers linked, 4 markers with no note, 7
      notes with no marker.** The gaps are OCR losses, not algorithm failures —
      markers over a Devanagari mātrā get eaten (`ocr-run-settings.md`) — so they
      render unlinked and are flagged rather than guessed. A sequence-order
      fallback was considered and rejected: it is the confidently-wrong failure
      mode §6a rejected the LLM for. `test_footnotes.py` locks in those three
      numbers plus the per-column scoping.

      ⚠️ Known ceilings, both single-occurrence in this fixture: one block can
      hold two notes inline (p8 blk42 `1. … 2. …`), registered as note 1 only;
      and `_join_into`'s hyphen rejoin shifts marker offsets, so the folded-in
      half's markers are dropped rather than mispointed.
- [ ] **Re-import id reconciliation** — match ids by IoU on re-OCR so annotations
      survive. Becomes relevant the first time a book is re-OCR'd after Phase 2.

## Deferred — smaller items

- [x] **Manual browser verification** — done in Phase 2 via headless Chrome
      (CDP): 261 blocks rendered, 0 console errors, and every editor interaction
      confirmed including the `s`-while-typing case.
- [ ] **OCR the Mahānirvāṇa extracts** — three PDFs sit in `sample files/` with no
      OCR output. `books.yaml` has a commented block noting their Internet
      Archive ids; `source_url`s still need confirming.
- [ ] **Full-length book** — the Kālikāpurāṇa fixture is a 13-page extract, so
      page-count-sensitive decisions stay unresolved until a real volume exists.
      The site currently emits one scrolling page per book with `#p<n>` anchors;
      per-page HTML may be the better shape for hundreds of pages.
- [x] **Multi-book navigation in the editor** ✅ Done 2026-09-01 (`6414f26`).
      `GET /api/books` returns every book with a `problem` field; the editor has a
      book `<select>` that lists them all, greys out broken ones as `disabled`
      *with the reason*, honours `?book=<slug>`, and falls back to the first
      usable book. The reading side gets an index at `GET /preview/`.

      Not done: a landing **index page** for the editor. The picker covers
      switching books, which was the actual friction; revisit if the manifest
      grows past what a dropdown handles.
- [ ] **Merge/manage multi-batch OCR output for books > 500MB** — Mistral OCR
      (and the source PDF itself, e.g. `corpus/Sarada Tilaka Tantram/`, 580MB /
      1054 pages) needs the source PDF pre-split (`qpdf --split-pages=N`, kept
      under 50MB/part) before OCR can run per-batch. The app currently assumes
      one `page-metadata.json` per book; needs a way to merge multiple batches'
      output (renumbering pages, reconciling per-batch block ids) into a single
      book's data so `books.yaml`/`blocks.json` see one continuous book.
