from __future__ import annotations
import json

import pytest

from ocrapp.blocks import build_registry
from ocrapp.build_site import reflow

BOOK_DIR = "kalika few pgs.pdf.misrtalocr.withannotations"


@pytest.fixture(scope="module")
def registry(repo_root):
    return build_registry(repo_root / BOOK_DIR, "kalikapurana")


def _defaults(registry):
    """Annotations as the editor would present them before any human work."""
    from ocrapp.annotations import defaults_for
    return {b["id"]: defaults_for(b)
            for p in registry["pages"].values() for b in p["blocks"]}


def test_reflow_drops_skipped_blocks(registry):
    ann = _defaults(registry)
    ids = {u["id"] for u in reflow(registry, ann)}
    headers = [b["id"] for p in registry["pages"].values()
               for b in p["blocks"] if b["type"] == "header"]
    assert headers, "fixture should have header blocks"
    assert not (ids & set(headers)), "auto-skipped headers must not be emitted"


def test_reflow_follows_reading_order_on_two_column_page(registry):
    ann = _defaults(registry)
    page1 = [u for u in reflow(registry, ann) if u["page"] == 1]
    orders = [u["reading_order"] for u in page1]
    assert orders == sorted(orders)


def test_annotation_text_overrides_ocr(registry):
    ann = _defaults(registry)
    target = "kalikapurana-p7-003"
    ann[target] = {**ann[target], "text": "CORRECTED"}
    unit = next(u for u in reflow(registry, ann) if u["id"] == target)
    assert unit["text"] == "CORRECTED"


def test_hyphen_rejoins_across_the_real_page_boundary(registry):
    """Page 1 '...produced the purāṇa-' + page 2 'saṃhitā out of...'.

    Run against the real registry, not a two-block stub: the halves are
    separated by three `references` blocks and two `header`s, which is exactly
    what a stub would hide.
    """
    units = reflow(registry, _defaults(registry))
    joined = [u for u in units if "purāṇasaṃhitā" in u["text"]]
    assert joined, "hyphenated word split across pages was not rejoined"
    assert not any(u["text"].rstrip().endswith("purāṇa-") for u in units)


def test_reference_blocks_are_never_joined(registry):
    """Page 1's references end with entries like '5. Brahmāṇḍa-P.'.

    Citations are full of internal hyphens; joining across them would corrupt
    the reference list.
    """
    units = reflow(registry, _defaults(registry))
    refs = [u for u in units if u["type"] == "references"]
    assert refs, "fixture should have reference blocks"
    for r in refs:
        assert "Brahmāṇḍa-P.saṃhitā" not in r["text"]


def test_non_hyphenated_boundary_is_not_joined():
    """The negative case that catches an over-eager rule."""
    reg = {"book": "b", "pages": {
        "1": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p1-000", "page": 1, "type": "text", "content": "first page ends",
             "reading_order": 0}]},
        "2": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p2-000", "page": 2, "type": "text", "content": "second page starts",
             "reading_order": 0}]},
    }}
    ann = {i: {"skip": False} for i in ("b-p1-000", "b-p2-000")}
    units = reflow(reg, ann)
    assert len(units) == 2
    assert units[0]["text"] == "first page ends"


def test_skipped_block_between_halves_does_not_block_join():
    """The header auto-skip dependency, asserted directly."""
    reg = {"book": "b", "pages": {
        "1": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p1-000", "page": 1, "type": "text", "content": "a purāṇa-",
             "reading_order": 0}]},
        "2": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p2-000", "page": 2, "type": "header", "content": "RunningHead",
             "reading_order": 0},
            {"id": "b-p2-001", "page": 2, "type": "text", "content": "saṃhitā rest",
             "reading_order": 1}]},
    }}
    ann = {"b-p1-000": {"skip": False}, "b-p2-000": {"skip": True},
           "b-p2-001": {"skip": False}}
    units = reflow(reg, ann)
    assert units[0]["text"] == "a purāṇasaṃhitā rest"
    assert len(units) == 1
