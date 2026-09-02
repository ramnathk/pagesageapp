"""Footnote linking, asserted against the real committed fixture.

The numbers here were measured off the fixture, not invented: the algorithm
links 20 markers, leaves 4 markers without a note and 7 notes without a marker.
Those gaps are OCR losses, not bugs -- see the module docstring.
"""
from __future__ import annotations
import glob
import json
import re

from ocrapp.blocks import build_registry
from ocrapp.footnotes import (footnote_number, link_page, marker_digits,
                               to_bracket_notation, bracket_markers, _SUP)

OCR_DIR = "books/kalikapurana"


def _page(repo_root, n):
    meta = json.loads(
        (repo_root / OCR_DIR / "pages" / f"page-{n}" / "page-metadata.json")
        .read_text(encoding="utf-8"))
    blocks = meta["blocks"]
    ids = [f"kalikapurana-p{n}-{i:03d}" for i in range(len(blocks))]
    return blocks, ids, link_page(blocks, ids, meta["dimensions"]["width"])


def test_markers_are_found_with_offsets():
    assert marker_digits("teachers)¹ are religion.²") == [(9, 1), (24, 2)]
    assert marker_digits("no markers") == []


def test_numbering_is_scoped_per_column_not_per_page(repo_root):
    """The load-bearing case: page 1 has two independent 1..5 runs.

    Fails if scoping ever regresses to per-page -- both columns' markers would
    collapse onto whichever note 1 came first.
    """
    _, _, (refs, _, _) = _page(repo_root, 1)
    left = [r for r in refs[2] if r["n"] == 1]
    right = [r for r in refs[13] if r["n"] == 1]
    assert left[0]["target"] == "kalikapurana-p1-006"
    assert right[0]["target"] == "kalikapurana-p1-017"
    assert left[0]["target"] != right[0]["target"]


def test_matching_is_by_number_not_sequence_position(repo_root):
    """p1 blk16 carries 2,4,5 -- not 1,2,3, which pairing-by-position would give."""
    _, _, (refs, _, _) = _page(repo_root, 1)
    got = [(r["n"], r["target"]) for r in refs[16]]
    assert got == [(2, "kalikapurana-p1-018"),
                   (4, "kalikapurana-p1-020"),
                   (5, "kalikapurana-p1-021")]
    positions = [r["pos"] for r in refs[16]]
    assert positions == sorted(positions), "offsets must ascend for the renderer"


def test_repeated_marker_resolves_to_one_note(repo_root):
    """Page 1's left column cites note 2 twice; both are real links."""
    _, _, (refs, _, notes_back) = _page(repo_root, 1)
    twos = [r for blk in refs.values() for r in blk
            if r["n"] == 2 and r.get("target") == "kalikapurana-p1-008"]
    assert len(twos) == 2
    assert notes_back[8] == ["kalikapurana-p1-002", "kalikapurana-p1-005"]


def test_unmatched_marker_gets_no_target(repo_root):
    """Page 5's lone marker has no references block at all on the page."""
    _, _, (refs, notes, _) = _page(repo_root, 5)
    orphans = [r for blk in refs.values() for r in blk if "target" not in r]
    assert orphans and all("target" not in r for r in orphans)


def test_unmatched_note_is_kept_with_no_backlinks(repo_root):
    """Page 2's note 3 exists but nothing cites it -- recorded, not dropped."""
    _, _, (_, notes, back) = _page(repo_root, 2)
    assert notes[8] == 3
    assert back[8] == []


def test_prose_starting_with_a_number_is_not_a_footnote(repo_root):
    """`text` blocks beginning "1. " are prose; only `references` can be notes."""
    for page, idx in ((5, 8), (6, 4)):
        blocks, _, (_, notes, _) = _page(repo_root, page)
        assert blocks[idx]["type"] == "text"
        assert blocks[idx]["content"].startswith("1. ")
        assert idx not in notes
    blocks, _, (_, notes, _) = _page(repo_root, 1)
    assert blocks[2]["content"].startswith("1.1 ")
    assert 2 not in notes, "a 1.1 section number is not a footnote"


def test_note_whose_body_is_a_numbered_list_yields_one_note(repo_root):
    """p4 blk14 is footnote 1 listing "1. Brahma ... 18. Brahmanda"."""
    blocks, _, (_, notes, _) = _page(repo_root, 4)
    assert notes[14] == 1
    assert "18. Brahm" in blocks[14]["content"]


def test_unnumbered_reference_block_is_a_continuation(repo_root):
    """p1 blk7 ("-Manu. - 10") continues note 1; it is not a note itself."""
    blocks, _, (_, notes, _) = _page(repo_root, 1)
    assert footnote_number(blocks[7]) is None
    assert 7 not in notes


def test_whole_fixture_reconciliation(repo_root):
    """Locks in overall quality: 20 linked, 4 orphan markers, 7 orphan notes."""
    registry = build_registry(repo_root / OCR_DIR, "kalikapurana")
    linked = orphan_markers = orphan_notes = 0
    for page in registry["pages"].values():
        for b in page["blocks"]:
            for r in b.get("footnote_refs", []):
                if r.get("target"):
                    linked += 1
                else:
                    orphan_markers += 1
            if b.get("footnote_n") is not None and not b["footnote_markers"]:
                orphan_notes += 1
    assert (linked, orphan_markers, orphan_notes) == (20, 4, 7)


def test_converts_a_single_marker():
    assert to_bracket_notation("dharma³ and") == "dharma[^3] and"


def test_converts_multi_digit_runs():
    # Adjacent superscripts are one marker: 1 then 2 reads as 12, not 1 and 2.
    assert to_bracket_notation("x¹²y") == "x[^12]y"


def test_leaves_unmarked_text_alone():
    assert to_bracket_notation("1.1 In the religious tradition") == \
        "1.1 In the religious tradition"


def test_bracket_markers_round_trips_marker_digits():
    src = "a³b⁵c"
    nums = [n for _, n in marker_digits(src)]
    got = [n for _, n in bracket_markers(to_bracket_notation(src))]
    assert got == nums == [3, 5]


def test_bracket_markers_ignores_ordinary_brackets():
    assert bracket_markers("see [3] and [^4]") == [(12, 4)]


def test_whole_fixture_converts_losslessly(repo_root):
    """Every marker preserved, and no other character disturbed.

    This is the guarantee the design rests on: conversion is a mechanical
    rewrite of the same scan that already drives geometric linking, not an
    inference. If this fails, parsed-content cannot be trusted as a baseline.
    """
    seen = 0
    pattern = str(repo_root / OCR_DIR / "pages" / "page-*" / "page-metadata.json")
    for p in sorted(glob.glob(pattern)):
        for b in json.loads(open(p, encoding="utf-8").read())["blocks"]:
            src = b["content"]
            found = marker_digits(src)
            if not found:
                assert to_bracket_notation(src) == src
                continue
            seen += len(found)
            out = to_bracket_notation(src)
            assert [n for _, n in bracket_markers(out)] == [n for _, n in found]
            # Strip markers from both sides: the remainder must be identical.
            assert re.sub(r"\[\^\d{1,2}\]", "", out) == \
                "".join(ch for ch in src if ch not in _SUP)
    assert seen == 24, f"fixture is known to hold 24 markers, found {seen}"
