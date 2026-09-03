from __future__ import annotations
import json
from fastapi.testclient import TestClient
from ocrapp import server
from ocrapp.blocks import build_registry, write_registry
from ocrapp.server import app

client = TestClient(app)


def test_list_books():
    r = client.get("/api/books")
    assert r.status_code == 200
    assert any(b["slug"] == "kalikapurana" for b in r.json())


def test_list_books_carries_title_and_health():
    # The picker needs all three: the slug to route on, the title to show, and
    # the problem to decide whether the option is selectable.
    books = {b["slug"]: b for b in client.get("/api/books").json()}
    assert books["kalikapurana"]["title"] == "Kālikāpurāṇa"
    assert books["kalikapurana"]["problem"] is None


def test_list_books_reports_every_manifest_entry():
    # Including a broken one: hiding it makes a typo'd slug look like a book
    # that was simply never added.
    slugs = [b["slug"] for b in client.get("/api/books").json()]
    assert "kalikapurana" in slugs and "kalikapurana-noconf" in slugs


def test_list_books_reports_a_problem_for_a_broken_book(tmp_path, monkeypatch):
    m = tmp_path / "b.yaml"
    m.write_text("books:\n  - slug: ghost\n", encoding="utf-8")
    monkeypatch.setattr(server, "MANIFEST", m)
    monkeypatch.setattr(server, "DATA_ROOT", tmp_path)
    assert client.get("/api/books").json() == [
        {"slug": "ghost", "title": "ghost", "problem": "no books/ghost/"}]


def test_pages_before_import_is_409(tmp_path, monkeypatch):
    # An isolated book whose OCR dir has no blocks.json, so "not imported" is a
    # real state rather than an assumption.
    ocr = _isolated_book(tmp_path, monkeypatch, [])
    assert not (ocr / "blocks.json").exists()
    assert client.get("/api/books/tmpbook/pages/1").status_code == 409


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
    assert {"type", "box", "ocr_content", "reading_order", "script",
            "confidence"} <= set(first)

    scan = client.get("/api/books/kalikapurana/scan/1")
    assert scan.status_code == 200
    assert scan.headers["content-type"].startswith("image/")


def test_unknown_book_404():
    assert client.get("/api/books/nope/pages/1").status_code == 404


def _isolated_book(tmp_path, monkeypatch, blocks):
    """A one-page book in its own data root.

    Annotation tests MUST use this rather than the real fixture: annotations.json
    is committed, so writing into the fixture book would dirty the working tree.
    """
    ocr = tmp_path / "book.mistralOCR" / "pages" / "page-1"
    ocr.mkdir(parents=True)
    (ocr / "page-metadata.json").write_text(
        json.dumps({"index": 0,
                    "dimensions": {"dpi": 121, "width": 788, "height": 1019},
                    "blocks": blocks}),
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
    return tmp_path / "book.mistralOCR"


def _block(i, type_="text", content="hello"):
    return {"type": type_, "content": content,
            "topLeftX": 10, "topLeftY": 10 + i * 50,
            "bottomRightX": 700, "bottomRightY": 40 + i * 50}


def test_thresholds_put_persists_and_reaches_page_payload(tmp_path, monkeypatch):
    # Isolated book: this endpoint writes books.yaml, which is committed.
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    r = client.put("/api/books/tmpbook/thresholds",
                   json={"lowconf_avg": 0.9, "lowconf_min": 0.5})
    assert r.status_code == 200
    assert r.json() == {"lowconf_avg": 0.9, "lowconf_min": 0.5}
    # Survives a reload and is what the editor will actually flag against.
    # Registry built directly: /import also rasterizes the PDF, and the stub
    # here is not a real one.
    ocr = tmp_path / "book.mistralOCR"
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    page = client.get("/api/books/tmpbook/pages/1").json()
    assert page["lowconf_avg"] == 0.9 and page["lowconf_min"] == 0.5


def test_thresholds_put_rejects_out_of_range(tmp_path, monkeypatch):
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    before = (tmp_path / "books.yaml").read_text(encoding="utf-8")
    r = client.put("/api/books/tmpbook/thresholds", json={"lowconf_avg": 1.5})
    assert r.status_code == 422
    assert (tmp_path / "books.yaml").read_text(encoding="utf-8") == before


def test_thresholds_put_unknown_book_404(tmp_path, monkeypatch):
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    assert client.put("/api/books/nope/thresholds",
                      json={"lowconf_avg": 0.9}).status_code == 404


def test_annotation_put_then_get(tmp_path, monkeypatch):
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    r = client.put("/api/books/tmpbook/blocks/tmpbook-p1-000",
                   json={"unit_type": "mula"})
    assert r.status_code == 200
    assert r.json()["unit_type"] == "mula"

    got = client.get("/api/books/tmpbook/annotations").json()
    assert got["tmpbook-p1-000"]["unit_type"] == "mula"


def test_annotation_put_merges(tmp_path, monkeypatch):
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    client.put("/api/books/tmpbook/blocks/tmpbook-p1-000",
               json={"unit_type": "mula"})
    r = client.put("/api/books/tmpbook/blocks/tmpbook-p1-000",
                   json={"language": "sa"})
    assert r.json() == {"unit_type": "mula", "language": "sa"}


def test_annotation_survives_diacritics(tmp_path, monkeypatch):
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0)])
    client.put("/api/books/tmpbook/blocks/tmpbook-p1-000",
               json={"human_edited_content": "पठन्ति स्यात्"})
    raw = (ocr / "annotations.json").read_text(encoding="utf-8")
    assert "पठन्ति" in raw


def test_page_json_merges_annotations_and_defaults(tmp_path, monkeypatch):
    ocr = _isolated_book(tmp_path, monkeypatch,
                         [_block(0, "header", "Kālikāpurāṇa"), _block(1, "text")])
    # Build the registry directly rather than via POST /import: import also
    # renders scans, and the stub PDF here is not a real document.
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    client.put("/api/books/tmpbook/blocks/tmpbook-p1-001",
               json={"unit_type": "mula"})

    blocks = client.get("/api/books/tmpbook/pages/1").json()["blocks"]
    by_id = {b["id"]: b for b in blocks}
    # header auto-skips by default...
    assert by_id["tmpbook-p1-000"]["annotation"]["skip"] is True
    # ...and a stored value wins over the default.
    assert by_id["tmpbook-p1-001"]["annotation"]["unit_type"] == "mula"
    assert by_id["tmpbook-p1-001"]["annotation"]["skip"] is False


def test_annotation_unknown_book_404():
    assert client.put("/api/books/nope/blocks/x", json={}).status_code == 404
    assert client.get("/api/books/nope/annotations").status_code == 404


def test_frontend_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "PageSage" in r.text


def test_preview_builds_book_view_on_demand(tmp_path, monkeypatch):
    """The header link renders the reading view without a manual build step."""
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0, content="preview me")])
    write_registry(ocr, build_registry(ocr, "tmpbook"))

    r = client.get("/preview/tmpbook/")
    assert r.status_code == 200
    assert "preview me" in r.text


def test_preview_reflects_saved_annotations(tmp_path, monkeypatch):
    """Built on demand, so an edit made in the editor shows up immediately."""
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0, content="raw ocr")])
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    client.put("/api/books/tmpbook/blocks/tmpbook-p1-000",
               json={"human_edited_content": "corrected text"})

    r = client.get("/preview/tmpbook/")
    assert "corrected text" in r.text
    assert "raw ocr" not in r.text


def test_preview_works_for_unpublished_book(tmp_path, monkeypatch):
    """A fixture book previews locally; publication still gates the real build.

    The preview is a local editor affordance, so it must not require flipping
    `status: published` -- that flag guards what reaches the public site.
    """
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0)])
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    assert server._books()[0].published is False
    assert client.get("/preview/tmpbook/").status_code == 200


def test_preview_rewrites_built_site_links(tmp_path, monkeypatch):
    """render_book() emits paths relative to a built site/; neither exists here."""
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0)])
    write_registry(ocr, build_registry(ocr, "tmpbook"))

    html = client.get("/preview/tmpbook/").text
    assert '"../style.css"' not in html and '"/site.css"' in html
    # "../" is relative to a built site/ tree; locally the index lives at
    # /preview/, so the "all texts" link has to point there instead.
    assert '"../"' not in html
    assert '"/preview/"' in html


def test_preview_index_lists_every_book(tmp_path, monkeypatch):
    # The local mirror of site/index.html. Unlike the built site it ignores
    # `published`, matching /preview/{slug}/ -- previewing a fixture must not
    # require flipping the publication flag.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: alpha\n    title: "Alpha"\n'
                 '  - slug: beta\n    title: "Beta"\n    status: published\n',
                 encoding="utf-8")
    monkeypatch.setattr(server, "MANIFEST", m)
    monkeypatch.setattr(server, "DATA_ROOT", tmp_path)

    r = client.get("/preview/")
    assert r.status_code == 200
    assert "Alpha" in r.text and "Beta" in r.text
    assert 'href="alpha/"' in r.text and 'href="beta/"' in r.text


def test_preview_index_uses_the_served_stylesheet(tmp_path, monkeypatch):
    # render_index() links "style.css", a sibling that only exists in a built
    # site/. Under /preview/ the served copy is /site.css.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: alpha\n', encoding="utf-8")
    monkeypatch.setattr(server, "MANIFEST", m)
    monkeypatch.setattr(server, "DATA_ROOT", tmp_path)

    html = client.get("/preview/").text
    assert '"style.css"' not in html and '"/site.css"' in html


def test_preview_unknown_book_404():
    assert client.get("/preview/nope/").status_code == 404


def test_preview_before_import_is_409(tmp_path, monkeypatch):
    """No registry yet -- same contract as the pages route."""
    _isolated_book(tmp_path, monkeypatch, [_block(0)])
    assert client.get("/preview/tmpbook/").status_code == 409


def test_prefilled_blocks_are_absent_from_the_stored_layer(tmp_path, monkeypatch):
    """R1: prefills must not reach annotations.json.

    The bug this pins: page 1 of the fixture showed "12 / 22 blocks edited" on
    a book nobody had annotated, because every `references` block carries a
    prefilled unit_type and the frontend counted the server's merged record.
    The endpoint the rail reads must return only human work.
    """
    ocr = _isolated_book(tmp_path, monkeypatch,
                         [_block(0, "references"), _block(1, "header")])
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    blocks = client.get("/api/books/tmpbook/pages/1").json()["blocks"]
    # The prefill path is still live: the form gets its suggestions...
    assert blocks[0]["annotation"]["unit_type"] == "reference"
    assert blocks[1]["annotation"]["skip"] is True
    # ...but nothing was stored, so nothing counts as an edit.
    assert client.get("/api/books/tmpbook/annotations").json() == {}


def test_accepting_a_prefill_leaves_the_file_untouched(tmp_path, monkeypatch):
    """R4/R8: agreeing with the machine writes nothing."""
    ocr = _isolated_book(tmp_path, monkeypatch, [_block(0, "header")])
    write_registry(ocr, build_registry(ocr, "tmpbook"))
    bid = client.get("/api/books/tmpbook/pages/1").json()["blocks"][0]["id"]
    assert client.put(f"/api/books/tmpbook/blocks/{bid}",
                      json={"skip": True}).json() == {}
    assert client.get("/api/books/tmpbook/annotations").json() == {}
    # Diverging from it is a real edit and is kept.
    assert client.put(f"/api/books/tmpbook/blocks/{bid}",
                      json={"skip": False}).json() == {"skip": False}


def test_summary_returns_every_page_and_book_totals():
    r = client.get("/api/books/kalikapurana/summary")
    assert r.status_code == 200
    body = r.json()
    assert len(body["pages"]) == 13
    assert body["totals"]["total"] == 261
    assert body["totals"]["fn"] == 11


def test_summary_404s_on_an_unknown_book():
    assert client.get("/api/books/nope/summary").status_code == 404


def test_issues_returns_one_row_per_issue_not_per_page():
    """A page with three orphans is three rows -- that is the whole point.

    The old rail could only jump to a page's *first* match, so a page with
    several issues needed several visits.
    """
    rows = client.get("/api/books/kalikapurana/issues?kind=fn").json()["rows"]
    assert len(rows) == 11
    assert all(set(r) == {"id", "page", "kind", "detail", "preview"} for r in rows)


def test_issues_rows_carry_a_preview_for_judging_without_navigating():
    rows = client.get("/api/books/kalikapurana/issues?kind=fn").json()["rows"]
    assert any(r["preview"].strip() for r in rows)


def test_issues_rejects_an_unknown_kind():
    assert client.get("/api/books/kalikapurana/issues?kind=bogus").status_code == 422


def test_get_page_applies_manual_links(book_dir, tmp_path):
    """A hand-made link must reach the editor the same way a computed one does."""
    from ocrapp import annotations as ann
    body, note = "kalikapurana-p6-002", "kalikapurana-p1-011"
    # Write to the real fixture dir, then restore -- the module-level `client`
    # reads books.yaml, and annotations.json is the committed artifact.
    before = ann.load(book_dir)
    try:
        ann.save(book_dir, {body: {"footnote_links": [{"target": note, "n": 5}]}})
        r = client.get("/api/books/kalikapurana/pages/6")
    finally:
        ann.save(book_dir, before)
    assert r.status_code == 200
    blk = next(b for b in r.json()["blocks"] if b["id"] == body)
    assert any(x.get("target") == note for x in blk["footnote_refs"])
