from __future__ import annotations
from pathlib import Path
import pytest

from ocrapp.config import load_books

# The fixture book's location, in one place. Tests used to hardcode the OCR
# export's folder name ~30 times over, so relocating the book meant editing
# nine files; import these instead.
FIXTURE_SLUG = "kalikapurana"
FIXTURE_DIR = f"books/{FIXTURE_SLUG}"


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def book_dir(repo_root) -> Path:
    """The fixture book's directory: pages/, source.pdf, annotations.json."""
    return repo_root / FIXTURE_DIR


@pytest.fixture(scope="session")
def test_books(repo_root):
    """Only books flagged `test: true` in the manifest.

    Real books and test samples share books/<slug>/, so nothing about a path
    keeps a test run off a real book's annotations.json -- this filter does.
    Tests that need *a* book should take this fixture rather than reaching
    into the manifest themselves.
    """
    books = [b for b in load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
             if b.test]
    if not books:
        pytest.skip("no `test: true` books in the manifest")
    return books
