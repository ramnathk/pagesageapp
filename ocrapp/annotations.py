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


def update(ocr_dir, block_id: str, patch: dict, prefill: dict | None = None) -> dict:
    """Merge `patch` into one record, keeping only what diverges from `prefill`.

    A value equal to its prefill is the machine's guess, not a human judgment,
    so it is dropped -- and a record left with nothing is removed entirely.
    Without this, `defaults_for()` output round-trips into annotations.json and
    the page rail counts machine guesses as edits.

    The test is equality with the prefill, never falsiness: un-skipping a header
    stores `{"skip": False}`, which is falsy but is a real human decision.
    `prefill=None` (page-level `page:N` records, which have no block) keeps
    every key.
    """
    data = load(ocr_dir)
    merged = {**data.get(block_id, {}), **patch}
    if prefill is not None:
        merged = {k: v for k, v in merged.items()
                  if k not in prefill or v != prefill[k]}
        # `text: None` and `notes: ""` are what an untouched field sends back;
        # they are absent from a record that means anything.
        merged = {k: v for k, v in merged.items() if v is not None and v != ""}
        # Un-confirming everything undoes fully, same as clearing a field.
        if merged.get("confirmed") == []:
            merged.pop("confirmed")
    if merged:
        data[block_id] = merged
    else:
        data.pop(block_id, None)
    save(ocr_dir, data)
    return merged


def prefill_of(block) -> dict:
    """The machine's guess for a block, read from the registry where possible.

    `build_page_records()` freezes the guess into blocks.json at ingest, so the
    common path is a dict lookup. The fallback keeps a registry written before
    that change working, so upgrading needs no re-ingest.

    An empty stored prefill recomputes to an empty dict anyway, so `or` treating
    it as missing is harmless here -- unlike the usual bug that idiom causes.
    """
    return block.get("prefill") or defaults_for(block)


def defaults_for(block) -> dict:
    """Pre-fill that removes busywork, for a block record from blocks.json.

    Every `header` block in the sample corpus is a running head or a page
    number, so they default to skipped -- 26 blocks nobody has to touch.
    """
    return {
        "human_edited_content": None,
        "unit_type": _TYPE_PREFILL.get(block["type"]),
        "language": None,
        "script": block.get("script"),
        "skip": block["type"] == "header",
        "notes": "",
    }
