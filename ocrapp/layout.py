from __future__ import annotations

_FULL_WIDTH_RATIO = 0.55
_RIGHT_EDGE_RATIO = 0.42


def _center_x(b) -> float:
    return (b["topLeftX"] + b["bottomRightX"]) / 2.0


def _width(b) -> float:
    return b["bottomRightX"] - b["topLeftX"]


def _is_right(b, page_width: float) -> bool:
    mid = page_width / 2.0
    return (
        b["type"] != "header"
        and _width(b) <= page_width * _FULL_WIDTH_RATIO
        and _center_x(b) > mid
        and b["topLeftX"] > page_width * _RIGHT_EDGE_RATIO
    )


def assign_columns(blocks, page_width) -> list[int]:
    right_exists = any(_is_right(b, page_width) for b in blocks)
    cols: list[int] = []
    for b in blocks:
        if right_exists and _is_right(b, page_width):
            cols.append(1)
        else:
            cols.append(0)
    return cols


def reading_order(blocks, page_width) -> list[int]:
    cols = assign_columns(blocks, page_width)
    headers = [i for i, b in enumerate(blocks) if b["type"] == "header"]
    headers.sort(key=lambda i: blocks[i]["topLeftX"])
    body = [i for i, b in enumerate(blocks) if b["type"] != "header"]
    body.sort(key=lambda i: (cols[i], blocks[i]["topLeftY"]))
    return headers + body
