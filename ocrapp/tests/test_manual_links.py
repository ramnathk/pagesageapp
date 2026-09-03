"""The overlay: human links applied at read time, never baked into blocks.json.

The registry is rebuilt at every ingest, so a link written into it would be
destroyed. These tests pin both that it is applied and that it is reciprocal.
"""
from ocrapp.manual_links import apply_links


def _blocks():
    return [
        {"id": "b-p1-003", "type": "text", "parsed_content": "dharma and"},
        {"id": "b-p1-019", "type": "references", "parsed_content": "3. Visnu-P 2.",
         "footnote_n": 3},
    ]


def test_link_adds_a_ref_to_the_body_block():
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    refs = out[0]["footnote_refs"]
    assert refs == [{"n": 3, "target": "b-p1-019", "manual": True}]


def test_link_adds_the_backlink_to_the_note():
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    assert out[1]["footnote_markers"] == ["b-p1-003"]


def test_overlay_does_not_mutate_the_registry_blocks():
    src = _blocks()
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    apply_links(src, stored)
    assert "footnote_refs" not in src[0], "the registry must stay pristine"


def test_manual_links_extend_rather_than_replace_computed_ones():
    blocks = _blocks()
    blocks[0]["footnote_refs"] = [{"n": 1, "pos": 4, "target": "b-p1-011"}]
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(blocks, stored)
    assert len(out[0]["footnote_refs"]) == 2
    assert out[0]["footnote_refs"][0]["n"] == 1


def test_a_moved_target_is_flagged_stale_not_dropped():
    """A re-OCR can shift source_index, so an id can come to name a new block.

    The link is the human's judgment; the app detects that it no longer lands
    where it was made, and says so. Dropping it on a heuristic would discard
    work nobody can reconstruct.
    """
    blocks = _blocks()
    blocks[1]["content_hash"] = "sha1:ffffffffffff"
    stored = {"b-p1-003": {"footnote_links": [
        {"target": "b-p1-019", "n": 3, "target_hash": "sha1:000000000000"}]}}
    out = apply_links(blocks, stored)
    ref = out[0]["footnote_refs"][0]
    assert ref["target"] == "b-p1-019", "still linked"
    assert ref["stale"] is True


def test_a_matching_hash_is_not_stale():
    blocks = _blocks()
    blocks[1]["content_hash"] = "sha1:abc123abc123"
    stored = {"b-p1-003": {"footnote_links": [
        {"target": "b-p1-019", "n": 3, "target_hash": "sha1:abc123abc123"}]}}
    out = apply_links(blocks, stored)
    assert "stale" not in out[0]["footnote_refs"][0]


def test_a_link_without_a_hash_is_never_stale():
    """Links written before target_hash existed must not all light up."""
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(_blocks(), stored)
    assert "stale" not in out[0]["footnote_refs"][0]


def test_a_target_on_another_page_is_left_for_the_caller():
    """Cross-page is the normal case, so a missing target is not an error.

    Page 6's orphan marker has no uncited note on page 6 at all. The backlink
    simply cannot be written when the note is not in this page's block list.
    """
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p9-001", "n": 7}]}}
    out = apply_links(_blocks(), stored)
    assert out[0]["footnote_refs"] == [{"n": 7, "target": "b-p9-001", "manual": True}]


def test_linking_makes_a_note_cited():
    """The whole point: an uncited note stops being flagged once linked.

    `footnote_markers` is what the frontend's uncited rule reads, so the
    overlay writing it is what clears the flag -- no second rule to drift.
    """
    blocks = [
        {"id": "b-p1-003", "type": "text", "parsed_content": "x"},
        {"id": "b-p1-019", "type": "references", "parsed_content": "3. y",
         "footnote_n": 3, "footnote_markers": []},
    ]
    stored = {"b-p1-003": {"footnote_links": [{"target": "b-p1-019", "n": 3}]}}
    out = apply_links(blocks, stored)
    assert out[1]["footnote_markers"] == ["b-p1-003"], "note is now cited"
