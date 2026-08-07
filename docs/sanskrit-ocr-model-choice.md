# Which OCR model for Sanskrit? — evidence and decision

**Decision: stay on Mistral OCR.** A frontier VLM (Claude Opus or Gemini) is a
candidate for a *second pass* on low-confidence blocks only — never for minting
blocks.

Written 2026-08-07, prompted by a fair question: Mistral advertises Hindi, and
Hindi is not Sanskrit. Does that transfer?

---

## 1. It does not transfer — and that is the headline finding

Singh, *"Can OCR-VLMs Read Devanagari? A Stress-Test Benchmark and
Post-Correction Study"* ([arXiv:2606.29213](https://arxiv.org/html/2606.29213v1),
Jun 2026) benchmarks 10 systems. Its 300 real printed scans are sampled from the
**"Sanskrit-OCR-Typed"** corpus of historical typeset scans — close to our actual
use case, not modern Hindi newsprint.

On **clean synthetic** Devanagari all ten systems cluster within chrF++ 91–98.
On **real printed scans** the field spreads across **76 chrF++ points**.

Any vendor's clean-document Devanagari number has no predictive power for
scanned critical editions. That is the whole finding, and it is why "good at
Hindi" answered nothing.

### Measured chrF++ on real printed Sanskrit-typeset scans

| System | Clean synthetic | **Real scans** |
|---|---|---|
| Gemini 2.5 Flash | — | **86.3** |
| Claude Opus 4.7 | 98.0 | **82.2** |
| **Mistral OCR** | 97.6 | **77.6** |
| Qwen3-VL-8B | 95.9 | 75.2 |
| GPT-5.5 | 96.5 | 58.5 |
| EasyOCR | 93.6 | 58.3 |
| olmOCR-7B | — | 40.5 |
| DeepSeek-OCR | 93.8 | **10.4** |

DeepSeek-OCR degenerates into repetition loops under blur (corpus CER 111.8%,
outputs up to 71.6× reference length) — disqualifying for any unattended run.

**Caveats on this benchmark:** single-author, peer-review status unconfirmed,
and its CER metric is code-point-based, which the author concedes understates
structural Devanagari errors. Treat gaps under ~5 points as noise.

## 2. Why Mistral, when two models score higher

The ranking above measures **transcription only**. It does not measure layout,
because the benchmark did not test layout.

Our pipeline needs two separate things, and only one of them is on that table:

- **Where blocks are** — detected geometry. Block ids are minted as
  `<book>-p<page>-<seq>`; footnote-marker→footnote links and per-column footnote
  numbering are both reconstructed from bounding boxes.
- **What the text says** — transcription. This is what chrF++ scores.

Mistral OCR is a **layout-detection pipeline** that also reads. Claude, Gemini,
GPT and Qwen are **VLMs**: they emit coordinates as *generated tokens*,
predicting plausible numbers conditioned on the image in the same forward pass
that produces text. Often close, sometimes off, with no signal saying which.

This is the same failure already documented in spec §6a, where Mistral's own
`document_annotation` was rejected as ground truth: *"it ignores geometry,
mis-attributes columns to pages."* Same root cause — an LLM reasoning about
layout instead of measuring it.

If boxes drift, sequence order shuffles, block ids move, and `annotations.json`
— the one irreplaceable hand-made artifact — points at the wrong blocks.

So: Mistral places 3rd of 10 on real Sanskrit scans, ~9 points off the leader,
and is the only top-3 finisher that natively emits typed blocks **plus**
geometry **plus** confidence. Nothing here justifies rebuilding the pipeline.

## 3. The second pass — deferred, not rejected

For blocks Mistral flags below 0.85: crop to Mistral's box, ask a VLM to re-read
*that crop only*. Geometry stays fixed; the VLM contributes characters into a
slot whose identity is already settled.

Candidates, honestly close:

- **Claude Opus 4.7 (82.2)** — no new vendor, key, or billing; we already work
  in Claude Code.
- **Gemini 2.5 Flash (86.3)** — highest measured, free via
  [Dharmamitra](https://dharmamitra.org), but another dependency. Its 4.1-point
  edge is inside the noise of a single-author benchmark.

**Decide on our own 13-page Kālikāpurāṇa fixture, not on the paper.** Caveat
worth testing first: the 0.83 `vedodharma-nūlam` footnote on page 1 is genuine
print degradation, so a better reader may not rescue it. If a second pass can't
fix that block, it may not pay for itself at all.

## 4. Also evaluated

- **Google Cloud Vision** — the Sanskritist community's long-standing pick.
  Tyler Neill ([OCR Options](https://tylerneill.info/blog/ocr-options), 2024,
  upd. 2025) rates it 97%, "state of the art", vs Google Drive 93% and
  **Tesseract 4 at ~78% — "pretty close to unusable"** for Sanskrit. Its
  `DOCUMENT_TEXT_DETECTION` returns page→block→paragraph→word with bounding
  polys and confidence at every level — richer than Mistral's. But 97% is an
  author figure, not a controlled benchmark. The strongest fallback if Mistral
  ever fails us.
- **Sarvam Vision** — 3B Indic VLM (Feb 2026), reportedly 84.3% on olmOCR-Bench.
  General document benchmarks; Sanskrit coverage unconfirmed; no confirmation it
  emits boxes or confidence. Unproven here.
- **Surya (datalab)** — best open-source fallback. Devanagari supported, emits
  boxes and per-block confidence as mean per-token probability — semantically
  close to what we already consume. Free, self-hostable. No Sanskrit-specific
  accuracy evidence found.
- **Tesseract `san`** — don't. Published CER (11.55% → 3.73% improved) is on
  clean data, the traineddata is missing Devanagari characters.

## 5. What no engine solves

Independently confirmed across three papers. These are review burden, not a
shopping problem — see `docs/ocr-run-settings.md` §1b for the operational list.

- **Vedic accents.** Off-the-shelf TrOCR scored CER 0.9872 — total failure.
  After fine-tuning on 11,740 line images from the Maitrāyaṇī Saṁhitā, CER fell
  to 0.0737, but **accent recognition only reached F1 0.6879**; the authors
  stripped accents and anusvāra entirely before alignment.
  ([ACL 2025](https://aclanthology.org/2025.wsc-csdh.5.pdf))
- **Footnote markers.** The 2026 Rāmāyaṇamañjarī digitization reports superscript
  footnote numbers *"either omitted from the output or erroneously interpreted as
  an ascending vowel sign (mātrā),"* forcing full manual restoration. Independent
  validation of our geometry-based reconstruction (spec §6a).
  ([ISCLS 2026](https://aclanthology.org/2026.iscls-1.10.pdf))
- **Multi-column with per-column footnote runs.** No engine advertises it;
  Mistral OCR 4 has no dedicated multi-column mode. Our per-column geometric
  reconstruction stays necessary.
- **Post-OCR correction models are engine-specific.** A ByT5 corrector
  fine-tuned on EasyOCR output helped there (+1.2–1.5 chrF++) but was "neutral or
  harmful" on other engines. A corrector trained on one OCR's errors won't
  transfer to Mistral's. ([arXiv:2211.07980](https://arxiv.org/pdf/2211.07980))
