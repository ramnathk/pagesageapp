"""The human annotation layer.

`annotations.json` is the only artifact in this app that cannot be
regenerated -- blocks.json and _scan/ are derived from the OCR input, but
these are hand-made judgments. It is committed to git, and every write
merges rather than replaces so a partial patch can never truncate a record.
"""
from __future__ import annotations
import json
from pathlib import Path

FILENAME = "annotations.json"

# Mistral block type -> corpus unit_type, where the two genuinely correspond.
# Everything else is a human judgment and stays null.
_TYPE_PREFILL = {"references": "reference"}


def path_for(ocr_dir) -> Path:
    return Path(ocr_dir) / FILENAME


def load(ocr_dir) -> dict:
    p = path_for(ocr_dir)
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def save(ocr_dir, data) -> None:
    # sort_keys keeps git diffs to the records that actually changed.
    path_for(ocr_dir).write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def update(ocr_dir, block_id: str, patch: dict) -> dict:
    data = load(ocr_dir)
    merged = {**data.get(block_id, {}), **patch}
    data[block_id] = merged
    save(ocr_dir, data)
    return merged


def defaults_for(block) -> dict:
    """Pre-fill that removes busywork, for a block record from blocks.json.

    Every `header` block in the sample corpus is a running head or a page
    number, so they default to skipped -- 26 blocks nobody has to touch.
    """
    return {
        "text": None,
        "unit_type": _TYPE_PREFILL.get(block["type"]),
        "language": None,
        "script": block.get("script"),
        "skip": block["type"] == "header",
        "notes": "",
    }
