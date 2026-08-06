from __future__ import annotations
import json
from fastapi.testclient import TestClient
from ocrapp import server
from ocrapp.server import app

client = TestClient(app)


def test_list_books():
    r = client.get("/api/books")
    assert r.status_code == 200
    assert any(b["slug"] == "kalikapurana" for b in r.json())


def test_pages_before_import_is_409(tmp_path, monkeypatch, repo_root):
    # Build an isolated data root holding a book whose OCR dir has no
    # blocks.json, so "not imported" is a real state rather than an assumption.
    ocr = tmp_path / "book.mistralOCR" / "pages" / "page-1"
    ocr.mkdir(parents=True)
    (ocr / "page-metadata.json").write_text(
        json.dumps({"index": 0,
                    "dimensions": {"dpi": 121, "width": 788, "height": 1019},
                    "blocks": []}),
        encoding="utf-8",
    )
    (tmp_path / "sample.pdf").write_bytes(b"%PDF-1.4\n")
    manifest = tmp_path / "books.yaml"
    manifest.write_text(
        'books:\n  - slug: tmpbook\n'
        '    ocr_dir: "book.mistralOCR"\n'
        '    pdf: "sample.pdf"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(server, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(server, "MANIFEST", manifest)

    assert not (tmp_path / "book.mistralOCR" / "blocks.json").exists()
    r = client.get("/api/books/tmpbook/pages/1")
    assert r.status_code == 409


def test_import_then_get_page_and_scan():
    imp = client.post("/api/books/kalikapurana/import")
    assert imp.status_code == 200
    assert imp.json()["pages"] == 13

    r = client.get("/api/books/kalikapurana/pages/1")
    assert r.status_code == 200
    data = r.json()
    assert data["page"] == 1
    assert data["width"] == 788
    assert data["scan_url"] == "/api/books/kalikapurana/scan/1"
    first = data["blocks"][0]
    assert first["id"] == "kalikapurana-p1-000"
    assert {"type", "box", "content", "reading_order", "script",
            "confidence"} <= set(first)

    scan = client.get("/api/books/kalikapurana/scan/1")
    assert scan.status_code == 200
    assert scan.headers["content-type"].startswith("image/")


def test_unknown_book_404():
    assert client.get("/api/books/nope/pages/1").status_code == 404


def test_frontend_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "PageSage" in r.text
