from __future__ import annotations
import json
from ocrapp.layout import assign_columns, reading_order


def _blocks(*specs):
    # spec: (x0, y0, x1, y1, type)
    return [
        {"topLeftX": x0, "topLeftY": y0, "bottomRightX": x1,
         "bottomRightY": y1, "type": t}
        for (x0, y0, x1, y1, t) in specs
    ]


def test_two_columns_split_by_x():
    blocks = _blocks(
        (62, 205, 380, 348, "text"),   # left
        (63, 361, 380, 430, "text"),   # left
        (417, 108, 732, 244, "text"),  # right
        (416, 251, 732, 517, "text"),  # right
    )
    cols = assign_columns(blocks, page_width=788)
    assert cols == [0, 0, 1, 1]


def test_full_width_block_stays_column_zero():
    blocks = _blocks(
        (62, 205, 380, 348, "text"),   # left, narrow
        (60, 618, 700, 664, "text"),   # full-width (>55% of 788) -> col 0
    )
    cols = assign_columns(blocks, page_width=788)
    assert cols == [0, 0]


def test_single_column_page_has_no_right():
    blocks = _blocks(
        (63, 124, 374, 378, "table"),
        (52, 77, 84, 95, "header"),
    )
    cols = assign_columns(blocks, page_width=762)
    assert set(cols) == {0}


def test_reading_order_headers_first_then_column_major():
    blocks = _blocks(
        (417, 108, 732, 244, "text"),  # 0: right col, top
        (62, 361, 380, 430, "text"),   # 1: left col, lower
        (62, 205, 380, 348, "text"),   # 2: left col, top
        (623, 75, 722, 100, "header"), # 3: header
    )
    order = reading_order(blocks, page_width=788)
    # header(3) first, then left col top->bottom (2,1), then right col (0)
    assert order == [3, 2, 1, 0]


def test_reading_order_on_real_page_1(repo_root):
    meta = json.loads(
        (repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
         / "pages" / "page-1" / "page-metadata.json").read_text(encoding="utf-8")
    )
    blocks = meta["blocks"]
    width = meta["dimensions"]["width"]
    cols = assign_columns(blocks, width)
    # page 1 is two-column: some blocks must land in column 1
    assert 1 in cols
    order = reading_order(blocks, width)
    assert sorted(order) == list(range(len(blocks)))  # a permutation
    # first body block in reading order is the top-left title "# INTRODUCTION"
    assert blocks[order[0]]["content"].startswith("# INTRODUCTION")
