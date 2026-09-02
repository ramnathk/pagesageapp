from __future__ import annotations
import hashlib
import json
from pathlib import Path

from .annotations import defaults_for
from .footnotes import link_page, to_bracket_notation
from .layout import reading_order
from .script_detect import detect_script


def mint_id(book: str, page: int, seq: int) -> str:
    return f"{book}-p{page}-{seq:03d}"


def _content_hash(text: str) -> str:
    return "sha1:" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _confidence(block) -> float | None:
    scores = block.get("confidenceScores") or {}
    return scores.get("averageContentConfidenceScore")


def _confidence_min(block) -> float | None:
    """Worst per-token score in the block.

    Kept alongside the average because the average hides localized damage: a
    long block with one destroyed word still averages high. Flagging on both
    catches the single garbled verse the mean smooths over.
    """
    scores = block.get("confidenceScores") or {}
    return scores.get("minimumContentConfidenceScore")


def build_page_records(book: str, page_num: int, meta) -> list[dict]:
    blocks = meta["blocks"]
    width = meta["dimensions"]["width"]
    order = reading_order(blocks, width)
    order_pos = {idx: pos for pos, idx in enumerate(order)}
    ids = [mint_id(book, page_num, i) for i in range(len(blocks))]
    refs, notes, backlinks = link_page(blocks, ids, width)
    records: list[dict] = []
    for i, b in enumerate(blocks):
        records.append({
            "id": ids[i],
            "page": page_num,
            "source_index": i,
            "type": b["type"],
            "box": [b["topLeftX"], b["topLeftY"],
                    b["bottomRightX"], b["bottomRightY"]],
            "ocr_content": b["content"],
            # The machine-normalized baseline a human edit forks from: same
            # text, markers in a notation a keyboard can produce. Derived, so
            # it is rebuilt at every ingest -- but committed, so a rebuild that
            # changes it is a reviewable diff rather than a silent mutation.
            "parsed_content": to_bracket_notation(b["content"]),
            "content_hash": _content_hash(b["content"]),
            "reading_order": order_pos[i],
            "script": detect_script(b["content"]),
            "confidence": _confidence(b),
            "confidence_min": _confidence_min(b),
        })
        # The machine's guess, frozen at ingest so the server never recomputes
        # it -- one object-store fetch instead of two on serverless.
        # `v is not None and v != ""` and NOT truthiness: `skip: False` is falsy
        # but is a real guess, and update() strips against `k not in prefill`,
        # so dropping the key would change what a save stores.
        records[-1]["prefill"] = {k: v for k, v in defaults_for(records[-1]).items()
                                  if v is not None and v != ""}
        # Omitted when absent, so a footnote-free page is unchanged on disk.
        if i in refs:
            records[-1]["footnote_refs"] = refs[i]
        if i in notes:
            records[-1]["footnote_n"] = notes[i]
            records[-1]["footnote_markers"] = backlinks[i]
    return records


def _page_number(meta_path: Path) -> int:
    # meta_path is .../pages/page-N/page-metadata.json, so .parent is page-N
    return int(meta_path.parent.name.split("-")[1])


def build_registry(ocr_dir, book: str) -> dict:
    ocr_dir = Path(ocr_dir)
    metas = sorted(
        ocr_dir.glob("pages/page-*/page-metadata.json"),
        key=_page_number,
    )
    registry: dict = {"book": book, "pages": {}}
    for meta_path in metas:
        n = _page_number(meta_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        registry["pages"][str(n)] = {
            "width": meta["dimensions"]["width"],
            "height": meta["dimensions"]["height"],
            "blocks": build_page_records(book, n, meta),
        }
    return registry


def write_registry(ocr_dir, registry) -> None:
    out = Path(ocr_dir) / "blocks.json"
    out.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
