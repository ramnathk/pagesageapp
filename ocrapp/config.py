from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass
class Book:
    slug: str
    ocr_dir: Path
    pdf: Path


def load_books(manifest_path, data_root) -> list[Book]:
    data = yaml.safe_load(Path(manifest_path).read_text(encoding="utf-8"))
    root = Path(data_root)
    return [
        Book(slug=b["slug"], ocr_dir=root / b["ocr_dir"], pdf=root / b["pdf"])
        for b in data["books"]
    ]
