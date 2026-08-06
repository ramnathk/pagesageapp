from __future__ import annotations
from ocrapp.config import load_books


def test_load_books_resolves_paths(repo_root):
    books = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
    assert len(books) == 1
    b = books[0]
    assert b.slug == "kalikapurana"
    assert b.ocr_dir.name == "kalika few pgs.pdf.misrtalocr.withannotations"
    assert b.ocr_dir.is_dir()
    assert b.pdf.is_file()
