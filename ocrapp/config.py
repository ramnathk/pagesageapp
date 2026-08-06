from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass
class Book:
    slug: str
    ocr_dir: Path
    pdf: Path
    title: str = ""
    source_url: str | None = None
    source_note: str | None = None
    # Opt *in* to publication: an entry that forgets `status` stays private.
    status: str = "fixture"

    @property
    def published(self) -> bool:
        return self.status == "published"


def load_books(manifest_path, data_root) -> list[Book]:
    data = yaml.safe_load(Path(manifest_path).read_text(encoding="utf-8"))
    root = Path(data_root)
    return [
        Book(
            slug=b["slug"],
            ocr_dir=root / b["ocr_dir"],
            pdf=root / b["pdf"],
            title=b.get("title") or b["slug"],
            source_url=b.get("source_url"),
            source_note=b.get("source_note"),
            status=b.get("status", "fixture"),
        )
        for b in data["books"]
    ]
