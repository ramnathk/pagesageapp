"""Self-check for ocr_pdf.py's splitting/reassembly logic -- no API calls.

Run: python3 scripts/test_ocr_pdf.py
"""
import json
import shutil
import tempfile
from pathlib import Path

from pypdf import PdfReader, PdfWriter

import ocr_pdf


def make_pdf(path: Path, pages: int):
    w = PdfWriter()
    for _ in range(pages):
        w.add_page_size = None  # noop, just clarity
        w.add_blank_page(width=200, height=200)
    with open(path, "wb") as f:
        w.write(f)


def test_no_split_needed():
    tmp = Path(tempfile.mkdtemp())
    try:
        pdf = tmp / "small.pdf"
        make_pdf(pdf, 3)
        chunks = ocr_pdf.chunk_pdf(pdf, tmp)
        assert chunks == [pdf], chunks
    finally:
        shutil.rmtree(tmp)


def test_split_forced_by_page_limit():
    tmp = Path(tempfile.mkdtemp())
    try:
        pdf = tmp / "big.pdf"
        make_pdf(pdf, 10)
        orig_max = ocr_pdf.MAX_PAGES_PER_REQUEST
        ocr_pdf.MAX_PAGES_PER_REQUEST = 4
        try:
            chunks = ocr_pdf.chunk_pdf(pdf, tmp)
        finally:
            ocr_pdf.MAX_PAGES_PER_REQUEST = orig_max
        assert len(chunks) > 1, "expected a split"
        total = sum(len(PdfReader(c).pages) for c in chunks)
        assert total == 10, total
    finally:
        shutil.rmtree(tmp)


def test_write_page_and_verify():
    tmp = Path(tempfile.mkdtemp())
    try:
        fixture = json.loads(ocr_pdf.FIXTURE.read_text())
        block = dict(fixture["blocks"][0])
        page = {
            "index": 0,
            "dimensions": fixture["dimensions"],
            "confidenceScores": fixture["confidenceScores"],
            "blocks": [block],
            "markdown": "# hi",
        }
        out_dir = tmp / "book"
        ocr_pdf.write_page(out_dir, 1, page)
        ocr_pdf.write_page(out_dir, 2, page)
        ocr_pdf.verify(out_dir, 2)  # raises on mismatch
    finally:
        shutil.rmtree(tmp)


def test_to_camel_matches_sdk_shape():
    """Guards the exact bug the advisor flagged: does to_camel(model_dump())
    actually reproduce the fixture's camelCase keys from a real SDK object,
    not just from hand-written camelCase test data?"""
    from mistralai.client.models.ocrtextblock import OCRTextBlock
    from mistralai.client.models.ocrblockconfidencescores import OCRBlockConfidenceScores

    block = OCRTextBlock(
        top_left_x=1, top_left_y=2, bottom_right_x=3, bottom_right_y=4,
        content="hi",
        confidence_scores=OCRBlockConfidenceScores(
            average_content_confidence_score=0.9,
            minimum_content_confidence_score=0.8,
            block_type_confidence_score=0.7,
        ),
    )
    dumped = ocr_pdf.to_camel(block.model_dump(mode="json"))
    fixture_block = json.loads(ocr_pdf.FIXTURE.read_text())["blocks"][0]
    assert set(dumped.keys()) == set(fixture_block.keys()), dumped.keys()
    assert set(dumped["confidenceScores"].keys()) == set(fixture_block["confidenceScores"].keys())


def test_parse_page_spec():
    assert ocr_pdf._parse_page_spec("0,2-4", 10) == [0, 2, 3, 4]
    assert ocr_pdf._parse_page_spec("5-100", 10) == [5, 6, 7, 8, 9]  # clamped


if __name__ == "__main__":
    test_no_split_needed()
    test_split_forced_by_page_limit()
    test_write_page_and_verify()
    test_to_camel_matches_sdk_shape()
    test_parse_page_spec()
    print("all ok")
