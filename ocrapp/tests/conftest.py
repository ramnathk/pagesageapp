from __future__ import annotations
from pathlib import Path
import pytest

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
