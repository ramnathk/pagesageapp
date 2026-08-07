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
- OCR run settings: [`ocr-run-settings.md`](ocr-run-settings.md)

## Backlog — Phase 2.5 (editor usability)

Raised 2026-08-07 after the first real session with the shipped editor.
**Captured, not planned** — no design or sequencing decided yet. Ordered roughly
by how much friction each one causes during actual annotation work.

### Bugs / clearly wrong today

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
      Either way B3's provenance model is the real fix.

- [ ] **B10. Header bar: pin it, and stop it eating vertical space.** Reported as
      "disappears on scroll" — measured in a browser, and the bar is already
      `position: sticky; top: 0` and stays pinned at 3000px scroll. The real bug
      is different and worse: at ≤1000px wide the controls wrap to a second line,
      the bar grows 40px → 71px, and **the editor rail is hardcoded to
      `top: 44px`, so the header now overlaps the editor pane.** That overlap is
      almost certainly what read as "disappearing". Fix the height coupling (CSS
      variable or `position: sticky` on the rail too), not the pinning.

- [ ] **B11. Break the header apart — legend, toggles, filter, page nav.** Four
      unrelated control groups share one bar (6 legend swatches + 3 checkboxes +
      13 page links), which is what forces the wrap in B10. Tuck them away:
      legend → collapsed pill or a hover/click popover in a corner; the three
      toggles → a small settings menu; keep only the low-confidence filter inline,
      since it doubles as the proofreading worklist (B8).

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

- [ ] **B3. Per-field provenance indicator: manual vs. guessed.** A field should
      show which of the two states it is in — human-edited, or programmatically
      pre-filled — and never both. This is the enabling piece for B1 (pre-fill
      without faking an edit) and for the heuristics below, which must be
      visibly distinguishable from human judgment. Note the existing `script`
      pre-fill and `header` auto-skip are *already* unmarked guesses today.
- [ ] **B4. Are five `unit_type` values too many, especially crossed with
      `language`?** Question raised, not yet answered. Constraint to check
      first: the vocabulary is deliberately corpus-compatible (`README.md`
      frontmatter), so simplifying here means either diverging from the corpus
      spec or changing both together. Worth asking whether `transcription` and
      `reference` earn their place, and whether some `unit_type`×`language`
      pairs are unreachable.

### Heuristics — cost is not the reason to avoid an LLM

**Measured 2026-08-07, and it inverts the premise of B5/B6.** The no-AI
constraint was adopted on cost grounds. Priced against the actual corpus, cost
is negligible:

| Scope | Blocks | Batch API cost (Haiku 4.5) |
|---|---|---|
| 13-page fixture | 237 | **~$0.04** |
| 300-page book | ~5,500 | **~$0.89** |
| 1000-page book | ~18,000 | **~$2.95** |

Basis: 76 KB of UTF-8 across 237 non-header blocks, ~120 tokens/block of prompt
scaffolding, ~15 tokens out. Haiku 4.5 is `claude-haiku-4-5` at $1/$5 per MTok;
the **Batch API halves that** and fits perfectly here, since classifying a book
is not latency-sensitive. Prompt caching would cut it further (the instructions
and schema are identical across every block).

⚠️ **Devanagari costs ~2× Latin per character** — 2.4 UTF-8 bytes/char vs 1.1,
measured on this corpus. So Sanskrit-heavy books cost more than page count
suggests. Even doubled, a full book is under $6.

These are estimates from byte counts, not a metered run — no API credentials
were configured, so `count_tokens` was not called. Verify with one real batch
before trusting the absolute figure; the order of magnitude (dollars, not
hundreds of dollars) is what matters for the decision.

**So the real objections to an LLM here are not cost:** it's a new dependency
and network call in a repo that is deliberately offline-capable; results are
non-deterministic and need the same provenance marking as any guess (B3); and
`language` in particular is a human judgment the spec says must never be
auto-detected. Those may still be good enough reasons — but they should be
argued on their merits, not on price.

**Would an LLM actually be better? Per task, measured 2026-08-07 — not one
answer:**

| Task | Better with an LLM? | Why |
|---|---|---|
| `mula` detection (B5) | **Yes, materially** | Geometry tops out at 80% precision and the errors are categorical, not tunable — see below |
| Sanskrit vs. Hindi (B6) | **Yes, strongest case** | Language identity is a judgment about meaning; no character rule reaches it |
| `header` auto-skip | **No** | Already 100% on all 26 blocks, deterministic, free |
| Script detection | **No** | Unicode ranges are exact |

**The B5 measurement.** `width < 35%` predicts verse at **80% precision / 100%
recall** on the fixture. The 20 false positives are a *category* the geometry
cannot fix — narrow because of layout, not because they're verse:

```
p6 w=20.7%  '—Kṛtya-kalpataru, Part I, p. 30'      ← citation fragment
p6 w=21.5%  '(I) Kūrma-P. 1.1.17-20 (12th)'         ← citation fragment
p6 w=33.3%  '"aṣṭādaśabhyastu pṛthak purāṇam ...'   ← IAST śloka in English prose
```

The third is the point: that **is** Sanskrit verse, transliterated, quoted
inside English prose. Geometry sees "narrow box"; a reader sees a śloka with a
pāda break at the `/`. **The distinguishing evidence lives in the text, which
geometry structurally cannot reach.** Patching it means adding daṇḍa detection,
`॥४८॥` marker matching, and citation-shape rules — i.e. reimplementing a
language model, badly.

So the honest tradeoff is **not** accuracy-vs-cost. It's: better labels, against
a network dependency in an offline-capable repo, non-determinism, and (for
`language`) overriding the spec's own rule that it is never auto-detected.

- [ ] **B12. Test Haiku on the classification task.** Cheap enough to just try:
      run the 237 fixture blocks through `claude-haiku-4-5` via the Batch API,
      ask for `unit_type` + `language`, and measure accuracy against
      hand-labelled ground truth. That comparison — LLM vs. the 80%-precision
      geometry baseline above — is the thing worth knowing, and it costs ~$0.04.
      **B5, B6, and B12 all need the same hand-labelled set**, so build it once.

      ⚠️ **Report accuracy split by confidence band.** The classifier would run
      on raw OCR text, including garbled low-confidence blocks
      (`vedodharma-nūlam/tadvidēm smṛtiśile`). A model will confidently label
      mangled text, and that confidence is unearned. A single aggregate accuracy
      number will flatter the LLM on exactly the blocks where its guess is least
      trustworthy — and those are the blocks a human most needs to review.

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

### Ergonomics

- [ ] **B7. Resizable panes.** Three fixed columns don't fit a laptop; the
      editor pane is a fixed 320px rail and the scan/OCR split is a hard 1fr 1fr.
      Wants drag handles. Native option worth trying before any JS:
      `resize: horizontal` on a pane, or a CSS grid with draggable gutters.
- [ ] **B8. Index of all manual edits, reachable from anywhere.** A summary view
      listing every human-edited block with a jump link to its page/block.
      Depends on B3 to distinguish manual edits from pre-filled guesses —
      otherwise the index is just "every block". Should be a persistent
      affordance in the toolbar, not a separate page.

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
- [ ] **Verse ↔ translation linking** (`translated_from`) — page 7 is a
      facing-translation edition, so the pairing is recoverable but unrecorded.
- [ ] **`canonical_id` assignment** — the corpus join key; needs a UI, since it
      is a human judgment against a chosen reference edition.
- [ ] **`verse_number_in_book`** — extractable from printed markers (`॥४८॥`) but
      needs human confirmation.
- [ ] **`comments_on`** for commentary units (always a list).
- [ ] **Corpus export** — `POST /export` writing README-format `corpus/**/*.md`.
- [ ] **Footnote marker ↔ text linking** — per-column matching; numbering resets
      per column, not per page (§6a of the overall design).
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
- [ ] **Multi-book index/navigation** in the editor — currently the frontend just
      loads the first book in the manifest.
