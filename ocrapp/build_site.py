"""Static site generator: registry + annotations -> readable HTML.

Nothing here touches the OCR input or the annotation layer; the whole
`site/` tree is disposable and regenerated from those two.
"""
from __future__ import annotations

# Only these unit fields ever reach the public site. This is an allowlist, not
# a denylist: adding a field to the annotation record must not be able to leak
# it (notes, confidence, and bounding boxes are private by construction).
PUBLIC_FIELDS = ("text", "unit_type", "language", "script")

# Joining is confined to running prose. Citations are full of internal hyphens
# ("Brahmāṇḍa-P."), and titles/tables/images are not continuations.
_JOINABLE = {"text"}


def reflow(registry, annotations) -> list[dict]:
    """Ordered renderable units for a whole book. Pure: no I/O, no HTML.

    Pages ascend; within a page Phase 1's `reading_order` already handles the
    two-column layout. Skipped blocks are dropped *before* hyphen joining --
    the running heads that sit between the two halves of a split word are
    auto-skipped, so this ordering is what makes the join reachable at all.
    """
    units: list[dict] = []
    for n in sorted(registry["pages"], key=int):
        page = registry["pages"][n]
        blocks = sorted(page["blocks"], key=lambda b: b["reading_order"])
        for b in blocks:
            a = annotations.get(b["id"], {})
            if a.get("skip"):
                continue
            text = a.get("text") or b["content"]
            unit = {
                "id": b["id"],
                "page": b["page"],
                "type": b["type"],
                "reading_order": b["reading_order"],
                "text": text,
                "unit_type": a.get("unit_type"),
                "language": a.get("language"),
                "script": a.get("script") or b.get("script"),
            }
            if _join_into(units, unit):
                continue
            units.append(unit)
    return units


def _join_into(units, unit) -> bool:
    """Fold `unit` into the last prose unit if a hyphenated word spans them.

    The target is the last *prose* unit, not simply the previous one: on the
    real page 1 the hyphenated block is followed by three `references` blocks
    (footnotes print below the body), so "previous unit" is a footnote and the
    join never fires. Verified against the fixture -- page 1's "...produced the
    purāṇa-" must reach page 2's "saṃhitā out of the materials...".

    Both sides must be prose, and the halves must sit on different pages --
    within a page a line break is already inside a single block.
    """
    if unit["type"] not in _JOINABLE:
        return False
    prev = next((u for u in reversed(units) if u["type"] in _JOINABLE), None)
    if prev is None or prev["page"] == unit["page"]:
        return False
    if not prev["text"].rstrip().endswith("-"):
        return False
    prev["text"] = prev["text"].rstrip()[:-1] + unit["text"].lstrip()
    return True
