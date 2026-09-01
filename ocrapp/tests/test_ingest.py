from __future__ import annotations
from ocrapp.ingest import render_scans, scan_path


def _touch(scan_dir, names):
    scan_dir.mkdir(parents=True, exist_ok=True)
    for n in names:
        (scan_dir / n).write_bytes(b"")


# pdftoppm pads the page number to the width of the *total* page count, so the
# filename it writes depends on how long the book is: page-9.jpg for a 9-page
# PDF, page-09.jpg at 13 pages, page-009.jpg at 105. scan_path used to hardcode
# two digits, which happened to match the 13-page fixture and nothing else --
# every book of 100+ pages served 404s for every scan.

def test_scan_path_finds_unpadded_names(tmp_path):
    # <=9 pages: pdftoppm does not pad at all.
    _touch(tmp_path / "_scan", ["page-1.jpg", "page-3.jpg", "page-9.jpg"])
    assert scan_path(tmp_path, 3).name == "page-3.jpg"


def test_scan_path_finds_two_digit_names(tmp_path):
    # 10-99 pages: the case the old hardcoded :02d got right.
    _touch(tmp_path / "_scan", ["page-01.jpg", "page-03.jpg", "page-13.jpg"])
    assert scan_path(tmp_path, 3).name == "page-03.jpg"


def test_scan_path_finds_three_digit_names(tmp_path):
    # 100+ pages: the regression. Every real book lands here.
    _touch(tmp_path / "_scan", ["page-001.jpg", "page-042.jpg", "page-105.jpg"])
    assert scan_path(tmp_path, 42).name == "page-042.jpg"
    assert scan_path(tmp_path, 105).name == "page-105.jpg"


def test_scan_path_does_not_confuse_similar_numbers(tmp_path):
    # A prefix glob would match page-1.jpg, page-10.jpg and page-100.jpg alike.
    _touch(tmp_path / "_scan", ["page-001.jpg", "page-010.jpg", "page-100.jpg"])
    assert scan_path(tmp_path, 1).name == "page-001.jpg"
    assert scan_path(tmp_path, 10).name == "page-010.jpg"
    assert scan_path(tmp_path, 100).name == "page-100.jpg"


def test_scan_path_is_under_scan_dir(tmp_path):
    _touch(tmp_path / "_scan", ["page-01.jpg"])
    assert scan_path(tmp_path, 1).parent.name == "_scan"


def test_scan_path_missing_page_stays_under_scan_dir(tmp_path):
    # Nothing rendered yet: the server checks .exists() and returns 404, so the
    # path must still be well-formed rather than None.
    p = scan_path(tmp_path, 7)
    assert p.parent.name == "_scan"
    assert not p.exists()


def test_render_scans_produces_13_pages(tmp_path, repo_root):
    pdf = repo_root / "books/kalikapurana" / "source.pdf"
    out = tmp_path / "_scan"
    result = render_scans(pdf, out, dpi=100)
    assert len(result) == 13
    assert (out / "page-01.jpg").is_file()
    assert (out / "page-13.jpg").is_file()


def test_render_scans_is_idempotent(tmp_path, repo_root):
    pdf = repo_root / "books/kalikapurana" / "source.pdf"
    out = tmp_path / "_scan"
    render_scans(pdf, out, dpi=100)
    mtime = (out / "page-01.jpg").stat().st_mtime
    render_scans(pdf, out, dpi=100)  # second call must not re-render
    assert (out / "page-01.jpg").stat().st_mtime == mtime
