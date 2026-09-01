from __future__ import annotations
import subprocess
from pathlib import Path


def scan_path(ocr_dir, page_num: int) -> Path:
    """Locate a rendered page scan, whatever width pdftoppm padded it to.

    pdftoppm pads the page number to the width of the *total* page count, so
    the same page 3 is page-3.jpg in a 9-page book, page-03.jpg at 13 pages
    and page-003.jpg at 105. Hardcoding two digits matched the 13-page fixture
    and nothing longer, so every book of 100+ pages served 404s for its scans.

    Globbing on the digits (rather than a `page-*3.jpg` prefix match, which
    would also catch page-13 and page-103) keeps the lookup exact.
    """
    scan_dir = Path(ocr_dir) / "_scan"
    for p in sorted(scan_dir.glob(f"page-*{page_num}.jpg")):
        if p.stem[len("page-"):].lstrip("0") == str(page_num):
            return p
    # Nothing rendered yet, or no such page: hand back a well-formed path so
    # callers can .exists() it and 404. Two digits is only a display default.
    return scan_dir / f"page-{page_num:02d}.jpg"


def render_scans(pdf_path, out_dir, dpi: int = 150) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    existing = sorted(out.glob("page-*.jpg"))
    if existing:
        return existing
    subprocess.run(
        ["pdftoppm", "-jpeg", "-r", str(dpi), str(pdf_path), str(out / "page")],
        check=True,
    )
    return sorted(out.glob("page-*.jpg"))
