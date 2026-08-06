from __future__ import annotations
import json
from ocrapp.blocks import mint_id, build_registry, write_registry


def test_mint_id_format():
    assert mint_id("kalikapurana", 1, 0) == "kalikapurana-p1-000"
    assert mint_id("kalikapurana", 3, 7) == "kalikapurana-p3-007"


def test_build_registry_shape(repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    assert reg["book"] == "kalikapurana"
    p1 = reg["pages"]["1"]
    assert p1["width"] == 788 and p1["height"] == 1019
    first = p1["blocks"][0]
    assert first["id"] == "kalikapurana-p1-000"
    assert first["type"] == "title"
    assert first["content"].startswith("# INTRODUCTION")
    # reading_order is a permutation of 0..N-1
    orders = sorted(b["reading_order"] for b in p1["blocks"])
    assert orders == list(range(len(p1["blocks"])))
    # script is one of the two allowed values
    assert {b["script"] for b in p1["blocks"]} <= {"devanagari", "iast-latin"}


def test_confidence_captured_for_garbled_footnote(repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    # source_index 8 on page 1 is the low-confidence 'vedodharma-nūlam' footnote
    blk = next(b for b in reg["pages"]["1"]["blocks"] if b["source_index"] == 8)
    assert blk["confidence"] is not None
    assert 0.0 < blk["confidence"] < 1.0


def test_write_and_reload_registry(tmp_path, repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    write_registry(tmp_path, reg)
    reloaded = json.loads((tmp_path / "blocks.json").read_text(encoding="utf-8"))
    assert reloaded["pages"]["1"]["blocks"][0]["id"] == "kalikapurana-p1-000"
