"""Human footnote links, applied over the computed ones at read time.

Geometry recovers most marker/note pairs, but not all: OCR drops a marker when
it sits over a Devanagari matra, and no amount of matching recovers a character
that was never transcribed. Those pairs are made by hand, stored in
annotations.json, and merged in here.

They are never written into blocks.json. That file is rebuilt at every ingest,
so a link baked into it would be destroyed by the next run.
"""
from __future__ import annotations
import copy


def apply_links(blocks: list[dict], stored: dict) -> list[dict]:
    """`blocks` with human links merged into both directions of the relation.

    Pure: the registry's own dicts are copied, never mutated, so a caller that
    holds the parsed registry is unaffected.

    A target that is not in `blocks` is normal, not an error -- the note often
    sits on another page, which is exactly the case manual linking exists for.
    The forward ref is still written; only the backlink has nowhere to go.
    """
    out = [copy.deepcopy(b) for b in blocks]
    by_id = {b["id"]: b for b in out}
    for block_id, rec in stored.items():
        src = by_id.get(block_id)
        if src is None:
            continue
        for link in rec.get("footnote_links") or []:
            target, n = link.get("target"), link.get("n")
            if not target or n is None:
                continue
            # `manual: True` so the UI can distinguish a hand-made pairing from
            # a geometric one; downstream logic treats them identically.
            entry = {"n": n, "target": target, "manual": True}
            note = by_id.get(target)
            # A hash mismatch means the id now names a different block than the
            # one that was linked -- a re-OCR shifted source_index. Flag it for
            # a human; never drop the link, which is a judgment we cannot redo.
            want = link.get("target_hash")
            if want and note is not None and note.get("content_hash") != want:
                entry["stale"] = True
            src.setdefault("footnote_refs", []).append(entry)
            if note is not None:
                note.setdefault("footnote_markers", []).append(block_id)
    return out
