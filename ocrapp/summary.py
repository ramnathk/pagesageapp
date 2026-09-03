"""Per-page issue counts for the editor's scoreboard and rail.

The editor loads one page at a time, and it must not do otherwise: the
fixture's blocks.json is 317 KB for 13 pages, which extrapolates to ~21 MB
for an 868-page volume. But the scoreboard counts are book-wide. So the
counting happens here, server-side, and only the aggregate crosses the wire
(~14 KB at 868 pages).

These rules mirror isLow()/fnCounts()/annotated() in app.js. Duplication
across the language boundary is deliberate -- see test_summary.py.
"""
from __future__ import annotations


def is_low(block: dict, avg: float, minimum: float) -> bool:
    """True when a block's score, or its worst single token, is below cutoff.

    A missing score is not a low score: a book OCR'd without confidence
    enabled would otherwise report every block as needing review.
    """
    c, m = block.get("confidence"), block.get("confidence_min")
    return (c is not None and c < avg) or (m is not None and m < minimum)


def fn_counts(block: dict) -> tuple[int, int]:
    """(orphaned markers, uncited notes) for one block.

    Two halves of one broken link: a marker whose note was never found, and a
    note nothing points at. OCR eats markers printed over a Devanagari matra,
    so both occur in real output.
    """
    orphan = sum(1 for r in block.get("footnote_refs") or [] if not r.get("target"))
    uncited = 1 if (block.get("footnote_n") is not None
                    and not block.get("footnote_markers")) else 0
    return orphan, uncited


def edited(record: dict | None) -> bool:
    """Whether a human has actually touched this block.

    Mirrors annotated() in app.js (line ~404) exactly: same five fields, same
    order. Two fields are deliberately excluded, both for reasons that would
    make "edited" lie if they counted:

    - `script` is machine-guessed (one of GUESSABLE, prefilled by
      defaults_for()) -- counting it would report a machine guess as human
      work, the exact bug the provenance model shipped to prevent.
    - `flagged` means "come back to this", not "I corrected this" -- it
      inflates the count with blocks nobody has actually edited.

    `footnote_links` is arguably human work too, but app.js's annotated()
    does not count it either; the two sides must not disagree, so it stays
    out here until it is added to both at once.
    """
    if not record:
        return False
    return any(record.get(f) not in (None, "", False, [])
               for f in ("human_edited_content", "unit_type", "language",
                         "notes", "skip"))


def page_counts(registry: dict, annotations: dict,
                lowconf_avg: float, lowconf_min: float) -> dict[str, dict]:
    """Per-page issue counts, keyed by page number as a string."""
    out: dict[str, dict] = {}
    for page_no, page in registry.get("pages", {}).items():
        blocks = page.get("blocks", [])
        low = fn = ed = 0
        for b in blocks:
            if is_low(b, lowconf_avg, lowconf_min):
                low += 1
            orphan, uncited = fn_counts(b)
            if orphan or uncited:
                fn += 1
            if edited(annotations.get(b["id"])):
                ed += 1
        out[page_no] = {
            "total": len(blocks), "low": low, "fn": fn, "edited": ed,
            "reviewed": bool((annotations.get(f"page:{page_no}") or {}).get("reviewed")),
        }
    return out
