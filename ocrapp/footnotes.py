"""Footnote marker <-> footnote-text linking, reconstructed from geometry.

Mistral emits no linkage: a body block carries a literal superscript glyph and
the note lands in a separate `references` block starting "N. ". Both halves
survive OCR, so the link is recoverable without an LLM -- see spec section 6a,
which evaluated `document_annotation` for this and rejected it for ignoring
geometry.

The one non-obvious rule: **numbering resets per column, not per page.**
Physical page 1 of the Kalikapurana fixture has two independent 1..5 runs, one
per column, so a marker binds only to a note in its own column.
"""
from __future__ import annotations
import re

from .layout import assign_columns

# Superscript numerals, indexed by the digit they denote. Not a contiguous
# Unicode range: 1,2,3 are Latin-1 (U+00B9/B2/B3), the rest are U+2070/2074+.
_SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹"

# A note's own text can itself be a numbered list (p4 blk14 is footnote 1 whose
# body runs "1. Brahma, 10,000; 2. Padma 55,000; ... 18. ..."), so only the
# leading number is ever read.
_NUMBERED = re.compile(r"^\s*(\d{1,2})\.\s")

# The human-editable spelling of a marker. Superscripts cannot be typed on an
# ordinary keyboard, and a human has to be able to place these by hand; `[^3]`
# is also Pandoc/Obsidian footnote syntax, so the Markdown corpus renders it.
_BRACKET = re.compile(r"\[\^(\d{1,2})\]")


def marker_digits(content: str) -> list[tuple[int, int]]:
    """[(char_offset, n)] per superscript marker, in text order.

    Runs of adjacent superscripts read as one multi-digit marker, so a future
    book's superscript-10 parses correctly even though this fixture has none.
    """
    out: list[tuple[int, int]] = []
    i = 0
    while i < len(content):
        if content[i] in _SUP:
            start = i
            digits = ""
            while i < len(content) and content[i] in _SUP:
                digits += str(_SUP.index(content[i]))
                i += 1
            out.append((start, int(digits)))
        else:
            i += 1
    return out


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


def footnote_number(block) -> int | None:
    """Leading footnote number of a note block, else None.

    Type-gated on purpose: `text` blocks also begin "1. " (p5 blk8 "1. There is
    dispute...", p6 blk4 "1. Hemadri...") and body prose begins "1.1 In the
    religious tradition", none of which are footnotes.
    """
    if block["type"] != "references":
        return None
    m = _NUMBERED.match(block["content"])
    return int(m.group(1)) if m else None


def link_page(blocks, ids, page_width) -> tuple[dict, dict, dict]:
    """(refs, notes, backlinks), each keyed by block index, for one page.

    refs[i]      -> [{"n", "pos", "target"?}]  markers found in block i
    notes[i]     -> N                          block i is note N
    backlinks[i] -> [block_id, ...]            blocks citing note i (may be [])

    Matching is by number *within column*, never by sequence position: the
    fixture's markers arrive out of order and with gaps (page 1's right column
    emits 1,5,2,4,5 against notes 1..5). A marker whose number has no note in
    its column yields an entry with no "target" -- rendered but unlinked, per
    the design's "degrade gracefully rather than guess".
    """
    cols = assign_columns(blocks, page_width)
    targets: dict[tuple[int, int], str] = {}
    fn_by_index: dict[int, int] = {}
    for i, b in enumerate(blocks):
        n = footnote_number(b)
        if n is None:
            continue
        fn_by_index[i] = n
        # First occurrence wins, so a duplicated note number degrades instead of
        # raising. ponytail: one block can also hold two notes inline (p8 blk42
        # "1. ... 2. ..."), registered as note 1 only; split intra-block if a
        # real book ever puts a marker on the second one.
        targets.setdefault((cols[i], n), ids[i])
    note_index = {ids[i]: i for i in fn_by_index}

    refs_by_index: dict[int, list[dict]] = {}
    markers_by_index: dict[int, list[str]] = {i: [] for i in fn_by_index}
    for i, b in enumerate(blocks):
        # A note's own body carries superscripts; it is not a marker source.
        if b["type"] == "references":
            continue
        for pos, n in marker_digits(b["content"]):
            entry = {"n": n, "pos": pos}
            tid = targets.get((cols[i], n))
            if tid is not None:
                entry["target"] = tid
                markers_by_index[note_index[tid]].append(ids[i])
            refs_by_index.setdefault(i, []).append(entry)
    return refs_by_index, fn_by_index, markers_by_index
