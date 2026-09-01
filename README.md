# PageSage — Collated Text Corpus

A personal corpus for reading ancient texts (Tantrāloka, Mahānirvāṇa, etc.) with
**every layer collated in one place**: original verses, commentaries, and their
translations — pulled from multiple printed editions and, where no English
translation exists, machine-translated.

The goal: pick a verse, see *all* of it — mūla, every commentary, every
translation — regardless of which book it came from.

---

## How it works

Every meaningful chunk of text is captured as **one small Markdown file** with
YAML frontmatter. One file = one *unit* (a verse, a commentary passage, or a
translation). Files are grouped by work under `corpus/`.

The magic is a single field: **`canonical_id`**. It is a stable, hand-assigned
identifier for a verse *in the work itself*, independent of any book's page or
numbering. Two editions of the same verse get the **same `canonical_id`** — that
is what lets everything be pulled together later ("collate by `canonical_id`").

You read the corpus directly in **Obsidian** or on **GitHub**. Both render the
Markdown and frontmatter cleanly. Obsidian's Dataview plugin can later query
across files (e.g. "show every unit with `canonical_id: 1.21`") with no code.

---

## The `canonical_id` scheme

This is the most important convention. **Decide it once, apply it everywhere.**

- Format: `chapter.verse` → `1.21` (chapter 1, verse 21).
- Sub-verses / split verses: append a letter → `1.21a`, `1.21b`.
- Non-verse structural material: use a named slot →
  - `1.intro` (chapter introduction / maṅgala)
  - `1.colophon` (end-of-chapter colophon)
- If two editions **number differently**, `canonical_id` follows *one chosen
  reference edition* (pick your most authoritative book as the spine). Every
  other edition maps onto it — capture that book's own number in
  `verse_number_in_book`.

When in doubt, the rule is: **`canonical_id` identifies the verse as an abstract
thing; `verse_number_in_book` records how a specific book printed it.**

---

## Unit types

| `unit_type`   | What it is                                    | Anchored by      |
| ------------- | --------------------------------------------- | ---------------- |
| `mula`        | The original verse (root text)                | `canonical_id`   |
| `commentary`  | A commentator's gloss on one or more verses   | `comments_on`    |
| `translation` | A standalone translation from a *human* / book | `canonical_id` (+ `translated_from`) |

A verse and its *machine* translation can share one `mula` file (translation as
a blockquote in the body). A *human* translation that came from a **different
book** is its own `translation` unit, so it keeps its own source metadata.

**`comments_on` is always a list**, even for a single verse
(`comments_on: ["1.21"]`). Commentaries often span a range; a list costs nothing
now and avoids a painful migration later.

---

## Frontmatter fields

```yaml
work: tantraloka          # slug of the work (matches folder under corpus/)
canonical_id: "1.21"      # THE join key — the verse's abstract id
book_version: sharma-1987 # slug for the physical edition this came from
unit_type: mula           # mula | commentary | translation
language: sa              # ISO 639: sa=sanskrit, hi=hindi, en=english
script: devanagari        # devanagari | iast | latin
chapter: 1
verse_number_in_book: 21  # how THIS book numbered it (may differ)
source_page: 42           # page in the physical book
translation_status: original  # original | human | machine
translated_from: null     # canonical_id or unit this translates, else null
commentator: null         # e.g. jayaratha  (commentary units only)
comments_on: null         # list of canonical_ids  (commentary units only)
```

Not every field applies to every unit — leave inapplicable ones `null`.

---

## File & folder layout

```
corpus/
  tantraloka/
    _work.md                        # work-level metadata (title, editions, notes)
    1.21--mula--sharma-1987.md      # <canonical_id>--<unit_type>--<book_version>.md
    1.21--commentary--jayaratha.md
    1.21--translation--gnoli-en.md
```

Filename convention: `<canonical_id>--<unit_type>--<book_version>.md`. This keeps
every file for a verse sorted next to its siblings and makes the source obvious
at a glance.

---

## Workflow

1. Pick your **reference edition** for a work → it defines `canonical_id`s.
2. Capture 5–10 real units, then **stop and look** — real text reveals whether
   the fields are right before you've made 200 files.
3. Add a second edition: reuse the same `canonical_id`s; only `book_version`,
   `source_page`, `verse_number_in_book`, language/translation fields change.
4. Fill missing English via machine translation → set
   `translation_status: machine` so you know to trust it less.
5. (Later) Build queries / a reading UI on top of `canonical_id`.

---

## Source material

Printed editions live in `books/<slug>/source.pdf` once set up for the OCR app;
`sample files/` stages editions that haven't been OCR'd yet.

## History

The previous incarnation of this repo (an OCR + annotation pipeline for
digitizing scanned books) is preserved on the **`archive/ocr-pipeline`** branch.
Look there for inspiration on R2/GitHub storage, Gemini layout detection, and the
annotation editor.
