from __future__ import annotations
import json
from ocrapp.blocks import mint_id, build_registry, write_registry


def test_mint_id_format():
    assert mint_id("kalikapurana", 1, 0) == "kalikapurana-p1-000"
    assert mint_id("kalikapurana", 3, 7) == "kalikapurana-p3-007"


def test_build_registry_shape(repo_root):
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    assert reg["book"] == "kalikapurana"
    p1 = reg["pages"]["1"]
    assert p1["width"] == 788 and p1["height"] == 1019
    first = p1["blocks"][0]
    assert first["id"] == "kalikapurana-p1-000"
    assert first["type"] == "title"
    assert first["ocr_content"].startswith("# INTRODUCTION")
    # reading_order is a permutation of 0..N-1
    orders = sorted(b["reading_order"] for b in p1["blocks"])
    assert orders == list(range(len(p1["blocks"])))
    # script is one of the two allowed values
    assert {b["script"] for b in p1["blocks"]} <= {"devanagari", "iast-latin"}


def test_record_uses_ocr_content_key(book_dir):
    reg = build_registry(book_dir, "kalikapurana")
    blk = reg["pages"]["1"]["blocks"][0]
    assert "ocr_content" in blk, "registry names the OCR layer explicitly"
    assert "content" not in blk, "bare `content` is ambiguous once parsed_content exists"


def test_confidence_captured_for_garbled_footnote(repo_root):
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    # source_index 8 on page 1 is the low-confidence 'vedodharma-nūlam' footnote
    blk = next(b for b in reg["pages"]["1"]["blocks"] if b["source_index"] == 8)
    assert blk["confidence"] is not None
    assert 0.0 < blk["confidence"] < 1.0


def test_min_confidence_captured(repo_root):
    # The average score dilutes one mangled word across a long block. Page 13
    # has a table at avg ~0.863 whose worst cell scores 0.195 — the average
    # alone reads as acceptable, so the minimum is carried separately.
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    everything = [b for p in reg["pages"].values() for b in p["blocks"]]
    assert all("confidence_min" in b for b in everything)
    scored = [b for b in everything if b["confidence_min"] is not None]
    assert scored, "fixture should carry minimum scores"
    # The worst minimum is far below the worst average — the whole point.
    assert min(b["confidence_min"] for b in scored) < 0.30
    assert min(b["confidence"] for b in everything
               if b["confidence"] is not None) > 0.60
    # A block whose average looks fine but whose minimum is dire must exist,
    # else flagging on the minimum would add nothing.
    assert any(b["confidence"] > 0.85 and b["confidence_min"] < 0.60
               for b in scored if b["confidence"] is not None)


def test_write_and_reload_registry(tmp_path, repo_root):
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    write_registry(tmp_path, reg)
    reloaded = json.loads((tmp_path / "blocks.json").read_text(encoding="utf-8"))
    assert reloaded["pages"]["1"]["blocks"][0]["id"] == "kalikapurana-p1-000"


# --- persisted prefills (2026-09-01-persisted-prefills-design.md R1) ---

def _by_type(reg, t):
    for page in reg["pages"].values():
        for b in page["blocks"]:
            if b["type"] == t:
                return b
    return None


def test_prefill_persisted_for_references_block(repo_root):
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    b = _by_type(reg, "references")
    assert b is not None, "fixture should contain a references block"
    assert b["prefill"]["unit_type"] == "reference"
    assert b["prefill"]["script"] == b["script"]


def test_prefill_persisted_for_header_block(repo_root):
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    b = _by_type(reg, "header")
    assert b is not None, "fixture should contain a header block"
    assert b["prefill"]["skip"] is True


def test_prefill_keeps_false_skip_and_drops_empty_fields(repo_root):
    """The design risk: `skip: False` is falsy but MEANINGFUL and must survive,
    while text/language/notes are empty and must be dropped entirely.

    A truthiness filter would silently eat `skip: False`, making every non-header
    block look like it has no skip guess -- and `update()`'s strip pass tests
    `k not in prefill`, so a missing key changes what a save stores.
    """
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    body = _by_type(reg, "text")
    assert body is not None
    assert "skip" in body["prefill"], "falsy skip must not be filtered out"
    assert body["prefill"]["skip"] is False
    for empty in ("human_edited_content", "language", "notes"):
        assert empty not in body["prefill"], f"{empty} is always empty; omit it"


def test_parsed_content_uses_bracket_notation(book_dir):
    from ocrapp.blocks import build_registry
    reg = build_registry(book_dir, "kalikapurana")
    blocks = [b for p in reg["pages"].values() for b in p["blocks"]]
    marked = [b for b in blocks if "[^" in b["parsed_content"]]
    assert marked, "the fixture has markers; some block must carry one"
    for b in marked:
        assert "³" not in b["parsed_content"] or "[^3]" in b["parsed_content"]


def test_parsed_content_equals_ocr_content_when_unmarked(book_dir):
    from ocrapp.blocks import build_registry
    reg = build_registry(book_dir, "kalikapurana")
    for p in reg["pages"].values():
        for b in p["blocks"]:
            if "[^" not in b["parsed_content"]:
                assert b["parsed_content"] == b["ocr_content"]


def test_prefill_matches_defaults_for(repo_root):
    from ocrapp.annotations import defaults_for
    ocr = repo_root / "books/kalikapurana"
    reg = build_registry(ocr, "kalikapurana")
    for page in reg["pages"].values():
        for b in page["blocks"]:
            want = {k: v for k, v in defaults_for(b).items()
                    if v is not None and v != ""}
            assert b["prefill"] == want
