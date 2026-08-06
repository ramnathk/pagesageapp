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
| **2** | Private editor (correct text; label `unit_type`/`language`/`script`) + public static reading site | 📋 designed + planned, not started |
| **3** | Semantic layer: block merge/split, verse↔translation links, `canonical_id`, corpus export | 🔮 deferred |

- Phase 1 plan: [`superpowers/plans/2026-08-06-ocr-viewer-phase1.md`](superpowers/plans/2026-08-06-ocr-viewer-phase1.md)
- Phase 2 design: [`superpowers/specs/2026-08-06-ocr-editor-public-site-design.md`](superpowers/specs/2026-08-06-ocr-editor-public-site-design.md)
- Phase 2 plan: [`superpowers/plans/2026-08-06-ocr-editor-phase2.md`](superpowers/plans/2026-08-06-ocr-editor-phase2.md)
- Overall design: [`superpowers/specs/2026-08-06-ocr-annotation-webapp-design.md`](superpowers/specs/2026-08-06-ocr-annotation-webapp-design.md)
- OCR run settings: [`ocr-run-settings.md`](ocr-run-settings.md)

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

- [ ] **Manual browser verification of Phase 1's interactive behaviour** —
      hover-linking, click-to-scroll, the labels/copy toast, and the
      low-confidence filter were never checked in a browser (Task 7 Step 5 of the
      Phase 1 plan is unticked). Everything server-side was verified via `curl`.
- [ ] **OCR the Mahānirvāṇa extracts** — three PDFs sit in `sample files/` with no
      OCR output. `books.yaml` has a commented block noting their Internet
      Archive ids; `source_url`s still need confirming.
- [ ] **Full-length book** — the Kālikāpurāṇa fixture is a 13-page extract, so
      page-count-sensitive decisions (one long page vs. per-page HTML) are
      deliberately unresolved until a real volume exists.
- [ ] **Multi-book index/navigation** in the editor — currently the frontend just
      loads the first book in the manifest.
