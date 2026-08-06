from __future__ import annotations
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import load_books
from .blocks import build_registry, write_registry
from .ingest import render_scans, scan_path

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
    return [{"slug": b.slug} for b in _books()]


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
    return {
        "book": slug,
        "page": n,
        "width": page["width"],
        "height": page["height"],
        "scan_url": f"/api/books/{slug}/scan/{n}",
        "blocks": page["blocks"],
    }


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


# Serve the frontend at "/" (mounted last so /api/* wins).
_STATIC = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=str(_STATIC), html=True), name="static")
