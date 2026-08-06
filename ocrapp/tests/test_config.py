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


def test_book_carries_publication_metadata(repo_root):
    b = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)[0]
    assert b.title == "Kālikāpurāṇa"
    assert b.source_url.startswith("https://archive.org/")
    assert b.source_note
    assert b.status == "fixture"


def test_status_defaults_to_fixture(tmp_path):
    # A book must be opted *in* to publication. Defaulting the other way
    # would publish by omission the moment someone adds a manifest entry.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: x\n    ocr_dir: "o"\n    pdf: "p.pdf"\n',
                 encoding="utf-8")
    b = load_books(m, tmp_path)[0]
    assert b.status == "fixture"
    assert b.title == "x"  # falls back to slug
    assert b.source_url is None
