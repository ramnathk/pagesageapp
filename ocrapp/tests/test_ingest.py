from __future__ import annotations
from ocrapp.ingest import render_scans, scan_path


def test_scan_path_zero_padded(tmp_path):
    p = scan_path(tmp_path, 3)
    assert p.name == "page-03.jpg"
    assert p.parent.name == "_scan"


def test_render_scans_produces_13_pages(tmp_path, repo_root):
    pdf = repo_root / "sample files" / "kalika few pgs.pdf"
    out = tmp_path / "_scan"
    result = render_scans(pdf, out, dpi=100)
    assert len(result) == 13
    assert (out / "page-01.jpg").is_file()
    assert (out / "page-13.jpg").is_file()


def test_render_scans_is_idempotent(tmp_path, repo_root):
    pdf = repo_root / "sample files" / "kalika few pgs.pdf"
    out = tmp_path / "_scan"
    render_scans(pdf, out, dpi=100)
    mtime = (out / "page-01.jpg").stat().st_mtime
    render_scans(pdf, out, dpi=100)  # second call must not re-render
    assert (out / "page-01.jpg").stat().st_mtime == mtime
