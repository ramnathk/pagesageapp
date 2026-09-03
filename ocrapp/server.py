from __future__ import annotations
import json
import os
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from . import annotations as ann
from .build_site import reflow, render_book, render_index
from .config import load_books, save_thresholds
from .blocks import build_registry, write_registry
from .ingest import render_scans, scan_path
from .manual_links import apply_links
from .summary import edited, fn_counts, is_low, page_counts

DATA_ROOT = Path(os.environ.get("PAGESAGE_DATA_ROOT", "."))
MANIFEST = Path(os.environ.get("PAGESAGE_BOOKS", "ocrapp/books.yaml"))

app = FastAPI(title="PageSage OCR Viewer")


def _books():
    # Read the module globals at call time so tests can monkeypatch them.
    return load_books(MANIFEST, DATA_ROOT)


def _book_or_404(slug: str):
    for b in _books():
        if b.slug == slug:
            return b
    raise HTTPException(status_code=404, detail=f"unknown book: {slug}")


@app.get("/api/books")
def list_books():
    # `problem` travels with every entry so the picker can list a broken book
    # greyed-out with its reason. Dropping it from the list instead would make
    # a mistyped slug look identical to a book nobody has added yet.
    return [{"slug": b.slug, "title": b.title, "problem": b.problem}
            for b in _books()]


@app.post("/api/books/{slug}/import")
def import_book(slug: str):
    b = _book_or_404(slug)
    render_scans(b.pdf, b.ocr_dir / "_scan")
    registry = build_registry(b.ocr_dir, slug)
    write_registry(b.ocr_dir, registry)
    return {"pages": len(registry["pages"])}


@app.get("/api/books/{slug}/pages/{n}")
def get_page(slug: str, n: int):
    b = _book_or_404(slug)
    reg_path = b.ocr_dir / "blocks.json"
    if not reg_path.exists():
        raise HTTPException(status_code=409, detail="not imported; POST /import first")
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    page = registry["pages"].get(str(n))
    if page is None:
        raise HTTPException(status_code=404, detail=f"no page {n}")
    # Merge the annotation layer in here so the editor renders current state
    # from one request instead of a second round-trip per page.
    stored = ann.load(b.ocr_dir)
    linked = apply_links(page["blocks"], stored)
    blocks = [
        {**blk, "annotation": {**ann.prefill_of(blk),
                               **stored.get(blk["id"], {})}}
        for blk in linked
    ]
    return {
        "book": slug,
        "page": n,
        "width": page["width"],
        "height": page["height"],
        "scan_url": f"/api/books/{slug}/scan/{n}",
        # Thresholds travel with the page so the frontend has no cutoff of its
        # own to drift out of sync with the manifest.
        "lowconf_avg": b.lowconf_avg,
        "lowconf_min": b.lowconf_min,
        "blocks": blocks,
    }


@app.put("/api/books/{slug}/thresholds")
def put_thresholds(slug: str, patch: dict = Body(...)):
    b = _book_or_404(slug)
    try:
        save_thresholds(MANIFEST, slug,
                        float(patch.get("lowconf_avg", b.lowconf_avg)),
                        float(patch.get("lowconf_min", b.lowconf_min)))
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    updated = _book_or_404(slug)
    return {"lowconf_avg": updated.lowconf_avg,
            "lowconf_min": updated.lowconf_min}


@app.get("/api/books/{slug}/annotations")
def get_annotations(slug: str):
    return ann.load(_book_or_404(slug).ocr_dir)


def _prefill_for(book, block_id: str) -> dict | None:
    """The machine's guess for one block, or None if it has no block.

    Read from the block's persisted `prefill`, with a recompute fallback for a
    registry written before prefills were frozen at ingest. Page-level `page:N`
    keys have no block and get None, which makes update() keep every key.
    """
    reg_path = book.ocr_dir / "blocks.json"
    if block_id.startswith("page:") or not reg_path.exists():
        return None
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    for page in registry["pages"].values():
        for blk in page["blocks"]:
            if blk["id"] == block_id:
                return ann.prefill_of(blk)
    return None


@app.put("/api/books/{slug}/blocks/{block_id}")
def put_annotation(slug: str, block_id: str, patch: dict = Body(...)):
    b = _book_or_404(slug)
    return ann.update(b.ocr_dir, block_id, patch, prefill=_prefill_for(b, block_id))


@app.get("/api/books/{slug}/scan/{n}")
def get_scan(slug: str, n: int):
    b = _book_or_404(slug)
    p = scan_path(b.ocr_dir, n)
    if not p.exists():
        raise HTTPException(status_code=404, detail="scan not rendered")
    return FileResponse(p)


@app.get("/api/books/{slug}/img/{n}/{name}")
def get_image(slug: str, n: int, name: str):
    b = _book_or_404(slug)
    p = b.ocr_dir / "pages" / f"page-{n}" / name
    if ".." in name or not p.exists():
        raise HTTPException(status_code=404, detail="image not found")
    return FileResponse(p)


ISSUE_KINDS = ("low", "fn", "edited")


def _registry_and_annotations(b):
    """Both stores for a book, with the manual-link overlay already applied.

    apply_links() must run here. Skipping it is exactly the bug recorded as
    finding #2 in the manual-footnote-linking spec: a read path that omits the
    overlay reports links that the editor shows as resolved.
    """
    reg_path = b.ocr_dir / "blocks.json"
    if not reg_path.exists():
        raise HTTPException(status_code=409, detail="not imported; POST /import first")
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    records = ann.load(b.ocr_dir)
    for page in registry.get("pages", {}).values():
        page["blocks"] = apply_links(page.get("blocks", []), records)
    return registry, records


@app.get("/api/books/{slug}/summary")
def get_summary(slug: str):
    b = _book_or_404(slug)
    registry, records = _registry_and_annotations(b)
    pages = page_counts(registry, records, b.lowconf_avg, b.lowconf_min)
    totals = {k: sum(p[k] for p in pages.values())
              for k in ("total", "low", "fn", "edited")}
    totals["unreviewed"] = sum(1 for p in pages.values() if not p["reviewed"])
    return {"pages": pages, "totals": totals}


@app.get("/api/books/{slug}/issues")
def get_issues(slug: str, kind: str):
    if kind not in ISSUE_KINDS:
        raise HTTPException(status_code=422, detail=f"kind must be one of {ISSUE_KINDS}")
    b = _book_or_404(slug)
    registry, records = _registry_and_annotations(b)
    rows = []
    for page_no, page in registry.get("pages", {}).items():
        for blk in page.get("blocks", []):
            for detail in _issue_details(blk, records, kind, b):
                rows.append({
                    "id": blk["id"], "page": int(page_no), "kind": kind,
                    "detail": detail,
                    # Enough to judge a row without navigating; the block's own
                    # pane shows the rest.
                    "preview": (blk.get("ocr_content") or "")[:80],
                })
    return {"rows": rows}


def _issue_details(blk, records, kind, b):
    """Zero or more human-readable issue descriptions for one block.

    A list, not a scalar: one block can hold both an orphaned marker and an
    uncited note, and each deserves its own row.
    """
    if kind == "low":
        return (["low confidence"]
                if is_low(blk, b.lowconf_avg, b.lowconf_min) else [])
    if kind == "fn":
        orphan, uncited = fn_counts(blk)
        out = []
        if orphan:
            out.append(f"{orphan} marker(s) with no note")
        if uncited:
            out.append("note nothing cites")
        return out
    rec = records.get(blk["id"])
    return ["edited"] if edited(rec) else []


@app.get("/preview/")
def preview_index():
    """The local mirror of site/index.html: every book, not just published ones.

    Same reasoning as preview_book() below -- the built site is what
    publication gates, and a local index that hid fixtures would leave the
    "all texts" link on a fixture's own preview pointing at a page it isn't on.
    """
    return HTMLResponse(
        render_index(_books()).replace('href="style.css"', 'href="/site.css"'))


@app.get("/preview/{slug}/")
def preview_book(slug: str):
    """The reading view for one book, rendered fresh on each request.

    Deliberately *not* build_site.build(): that filters to `published` books,
    and this is a local editor affordance that must work on a fixture without
    anyone flipping the publication flag. The allowlist in build_site still
    decides what reaches the real site.
    """
    b = _book_or_404(slug)
    reg_path = b.ocr_dir / "blocks.json"
    if not reg_path.exists():
        raise HTTPException(status_code=409, detail="import the book first")
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    stored = ann.load(b.ocr_dir)
    for page in registry["pages"].values():
        page["blocks"] = apply_links(page["blocks"], stored)
    merged = {}
    for page in registry["pages"].values():
        for blk in page["blocks"]:
            merged[blk["id"]] = {**ann.prefill_of(blk), **stored.get(blk["id"], {})}
    html = render_book(b, reflow(registry, merged))
    # Rewrite the two links that assume a built site/ tree: the stylesheet
    # sibling, and the "all texts" index, which lives at /preview/ locally.
    html = html.replace('href="../style.css"', 'href="/site.css"')
    html = html.replace('href="../"', 'href="/preview/"')
    return HTMLResponse(html)


# Serve the frontend at "/" (mounted last so /api/* wins).
_STATIC = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=str(_STATIC), html=True), name="static")
