from __future__ import annotations
import subprocess
from pathlib import Path


def scan_path(ocr_dir, page_num: int) -> Path:
    return Path(ocr_dir) / "_scan" / f"page-{page_num:02d}.jpg"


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
