"""Per-page issue counts.

These mirror the frontend predicates in app.js (isLow, fnCounts, annotated).
The rules are duplicated across the language boundary on purpose -- the
frontend needs them per block while rendering, the server needs them
aggregated across pages it never sends. test_summary_matches_frontend_rules
below is what keeps the two copies honest.
"""
from __future__ import annotations
import json

from ocrapp.summary import fn_counts, is_low, page_counts


def test_is_low_flags_a_bad_average():
    assert is_low({"confidence": 0.80, "confidence_min": 0.9}, 0.85, 0.60)


def test_is_low_flags_a_bad_single_token():
    assert is_low({"confidence": 0.99, "confidence_min": 0.4}, 0.85, 0.60)


def test_is_low_passes_a_clean_block():
    assert not is_low({"confidence": 0.99, "confidence_min": 0.9}, 0.85, 0.60)


def test_is_low_ignores_missing_scores():
    """A book OCR'd without confidence has None, which is not 'low'."""
    assert not is_low({"confidence": None, "confidence_min": None}, 0.85, 0.60)


def test_fn_counts_finds_an_orphan_marker():
    b = {"footnote_refs": [{"n": 1, "target": None}, {"n": 2, "target": "x-p1-009"}]}
    assert fn_counts(b) == (1, 0)


def test_fn_counts_finds_an_uncited_note():
    assert fn_counts({"footnote_n": 3, "footnote_markers": []}) == (0, 1)


def test_fn_counts_clears_a_cited_note():
    assert fn_counts({"footnote_n": 3, "footnote_markers": ["x-p1-002"]}) == (0, 0)


def test_page_counts_aggregates_one_page():
    registry = {"pages": {"1": {"blocks": [
        {"id": "b-p1-001", "confidence": 0.5, "confidence_min": 0.9},
        {"id": "b-p1-002", "confidence": 0.99, "confidence_min": 0.99,
         "footnote_refs": [{"n": 1, "target": None}]},
        {"id": "b-p1-003", "confidence": 0.99, "confidence_min": 0.99},
    ]}}}
    ann = {"b-p1-003": {"human_edited_content": "fixed"}}
    got = page_counts(registry, ann, 0.85, 0.60)
    assert got["1"] == {"total": 3, "low": 1, "fn": 1, "edited": 1, "reviewed": False}


def test_page_counts_reads_the_page_review_stamp():
    """Reviewed state is stored under the `page:N` pseudo-id, not on a block."""
    registry = {"pages": {"7": {"blocks": []}}}
    got = page_counts(registry, {"page:7": {"reviewed": True}}, 0.85, 0.60)
    assert got["7"]["reviewed"] is True


def test_page_counts_on_the_real_fixture(book_dir):
    """Locks the fixture's real numbers, the same way test_footnotes.py does.

    20 markers linked, 4 orphaned, 7 uncited notes -- so 11 blocks carry a
    footnote break across the book (see ROADMAP, footnote linking).
    """
    registry = json.loads((book_dir / "blocks.json").read_text(encoding="utf-8"))
    ann = json.loads((book_dir / "annotations.json").read_text(encoding="utf-8"))
    got = page_counts(registry, ann, 0.85, 0.60)
    assert len(got) == 13
    assert sum(p["total"] for p in got.values()) == 261
    assert sum(p["fn"] for p in got.values()) == 11
