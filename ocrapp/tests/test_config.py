from __future__ import annotations
import pytest
from ocrapp.config import load_books, save_thresholds


def test_load_books_resolves_paths(repo_root):
    books = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
    b = books[0]
    assert b.slug == "kalikapurana"
    assert b.ocr_dir == repo_root / "books" / "kalikapurana"
    assert b.ocr_dir.is_dir()
    assert b.pdf.is_file()


def test_paths_default_from_slug(tmp_path):
    # A book lives in books/<slug>/, so a manifest entry needs metadata, not
    # paths. Both fields stay overridable below.
    m = tmp_path / "b.yaml"
    m.write_text("books:\n  - slug: netra\n", encoding="utf-8")
    b = load_books(m, tmp_path)[0]
    assert b.ocr_dir == tmp_path / "books" / "netra"
    assert b.pdf == tmp_path / "books" / "netra" / "source.pdf"


def test_test_flag_defaults_false(tmp_path):
    # A real book must never be picked up by a test run by omission.
    m = tmp_path / "b.yaml"
    m.write_text("books:\n  - slug: netra\n", encoding="utf-8")
    assert load_books(m, tmp_path)[0].test is False


def test_test_flag_is_read_and_independent_of_status(tmp_path):
    # The two flags are orthogonal: a test sample can be published, and a real
    # book can stay unpublished. Collapsing them into one field would make
    # hand-labelled ground truth impossible to show as a worked example.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n'
                 '  - slug: sample\n    test: true\n    status: published\n'
                 '  - slug: real\n    status: fixture\n', encoding="utf-8")
    books = {b.slug: b for b in load_books(m, tmp_path)}
    assert (books["sample"].test, books["sample"].published) == (True, True)
    assert (books["real"].test, books["real"].published) == (False, False)


def test_test_flag_selects_only_test_books(tmp_path):
    # The filter conftest.py applies. This is the whole safety property: a
    # test run must not be able to reach a real book's annotations.json.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n'
                 '  - slug: sample\n    test: true\n'
                 '  - slug: real-one\n'
                 '  - slug: real-two\n    status: published\n', encoding="utf-8")
    selected = [b.slug for b in load_books(m, tmp_path) if b.test]
    assert selected == ["sample"]


def test_fixture_book_is_flagged_as_a_test_sample(repo_root):
    # Guards the real manifest: if this flag goes missing, the suite would
    # silently start skipping (see the test_books fixture) rather than fail.
    books = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
    assert "kalikapurana" in [b.slug for b in books if b.test]


def test_paths_are_overridable(tmp_path):
    # For a book that legitimately sits outside the convention.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: netra\n    ocr_dir: "elsewhere/ocr"\n'
                 '    pdf: "elsewhere/scan.pdf"\n', encoding="utf-8")
    b = load_books(m, tmp_path)[0]
    assert b.ocr_dir == tmp_path / "elsewhere" / "ocr"
    assert b.pdf == tmp_path / "elsewhere" / "scan.pdf"


def test_book_carries_publication_metadata(repo_root):
    b = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)[0]
    assert b.title == "Kālikāpurāṇa"
    assert b.source_url.startswith("https://archive.org/")
    assert b.source_note
    assert b.status == "fixture"


def test_confidence_thresholds_default(tmp_path):
    # Calibrated on the Kālikāpurāṇa fixture: median avg score 0.986, p5 0.863,
    # so avg < 0.85 flags ~4% of blocks. The min score runs much lower (median
    # 0.903, p25 0.712) and needs its own, lower threshold.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: x\n    ocr_dir: "o"\n    pdf: "p.pdf"\n',
                 encoding="utf-8")
    b = load_books(m, tmp_path)[0]
    assert b.lowconf_avg == 0.85
    assert b.lowconf_min == 0.60


def test_confidence_thresholds_overridable_per_book(tmp_path):
    # Print quality varies per edition, so the cutoff is per-book config.
    m = tmp_path / "b.yaml"
    m.write_text('books:\n  - slug: x\n    ocr_dir: "o"\n    pdf: "p.pdf"\n'
                 '    lowconf_avg: 0.9\n    lowconf_min: 0.5\n', encoding="utf-8")
    b = load_books(m, tmp_path)[0]
    assert b.lowconf_avg == 0.9
    assert b.lowconf_min == 0.5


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


# ── Book.problem ────────────────────────────────────────────────────────────
# A manifest entry is a claim about the disk. When the claim is false the book
# must say why, so the picker can show it greyed-out with a reason rather than
# letting it vanish silently -- a typo'd slug is otherwise indistinguishable
# from a book nobody has added yet.


def _manifest(tmp_path, body: str = "books:\n  - slug: netra\n"):
    m = tmp_path / "b.yaml"
    m.write_text(body, encoding="utf-8")
    return m


def test_problem_reports_missing_ocr_dir(tmp_path):
    b = load_books(_manifest(tmp_path), tmp_path)[0]
    assert b.problem == "no books/netra/"


def test_problem_reports_missing_pages_dir(tmp_path):
    (tmp_path / "books" / "netra").mkdir(parents=True)
    b = load_books(_manifest(tmp_path), tmp_path)[0]
    assert b.problem == "no pages/"


def test_problem_reports_pages_dir_without_metadata(tmp_path):
    # A pages/ full of directories that carry no page-metadata.json is the
    # shape you get from an OCR export that failed halfway.
    (tmp_path / "books" / "netra" / "pages" / "page-1").mkdir(parents=True)
    b = load_books(_manifest(tmp_path), tmp_path)[0]
    assert b.problem == "no page-metadata.json"


def test_problem_reports_missing_pdf(tmp_path):
    p = tmp_path / "books" / "netra" / "pages" / "page-1"
    p.mkdir(parents=True)
    (p / "page-metadata.json").write_text("{}", encoding="utf-8")
    b = load_books(_manifest(tmp_path), tmp_path)[0]
    assert b.problem == "no source.pdf"


def test_problem_is_none_when_book_is_complete(tmp_path):
    p = tmp_path / "books" / "netra" / "pages" / "page-1"
    p.mkdir(parents=True)
    (p / "page-metadata.json").write_text("{}", encoding="utf-8")
    (tmp_path / "books" / "netra" / "source.pdf").write_bytes(b"%PDF-")
    assert load_books(_manifest(tmp_path), tmp_path)[0].problem is None


def test_real_manifest_books_are_all_healthy(repo_root):
    # Guards the actual books.yaml against drifting away from the disk.
    books = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
    assert {b.slug: b.problem for b in books} == {b.slug: None for b in books}


# ── save_thresholds ─────────────────────────────────────────────────────────
# books.yaml is documentation as much as config: a field reference, calibration
# notes, and a "Not yet OCR'd" section. A yaml.safe_dump round-trip would erase
# all of it, so saving edits the two lines in place instead.

MANIFEST = """\
# Book manifest. Keep this comment.
books:
  - slug: alpha
    ocr_dir: "a"
    pdf: "a.pdf"
    lowconf_avg: 0.85
    lowconf_min: 0.60
    status: fixture
  - slug: beta
    ocr_dir: "b"
    pdf: "b.pdf"

# Trailing note that must survive.
"""


def test_save_thresholds_updates_existing_values(tmp_path):
    m = tmp_path / "b.yaml"
    m.write_text(MANIFEST, encoding="utf-8")
    save_thresholds(m, "alpha", 0.91, 0.42)
    assert load_books(m, tmp_path)[0].lowconf_avg == 0.91
    assert load_books(m, tmp_path)[0].lowconf_min == 0.42


def test_save_thresholds_preserves_comments_and_other_books(tmp_path):
    m = tmp_path / "b.yaml"
    m.write_text(MANIFEST, encoding="utf-8")
    save_thresholds(m, "alpha", 0.91, 0.42)
    out = m.read_text(encoding="utf-8")
    assert "# Book manifest. Keep this comment." in out
    assert "# Trailing note that must survive." in out
    # Untouched fields and the sibling book stay exactly as written.
    assert "status: fixture" in out
    books = load_books(m, tmp_path)
    assert [b.slug for b in books] == ["alpha", "beta"]
    assert books[1].lowconf_avg == 0.85  # beta still on defaults


def test_save_thresholds_inserts_when_fields_absent(tmp_path):
    # beta declares neither field; saving must add them, not silently no-op.
    m = tmp_path / "b.yaml"
    m.write_text(MANIFEST, encoding="utf-8")
    save_thresholds(m, "beta", 0.7, 0.3)
    books = {b.slug: b for b in load_books(m, tmp_path)}
    assert (books["beta"].lowconf_avg, books["beta"].lowconf_min) == (0.7, 0.3)
    assert (books["alpha"].lowconf_avg, books["alpha"].lowconf_min) == (0.85, 0.60)
    assert "# Trailing note that must survive." in m.read_text(encoding="utf-8")


def test_save_thresholds_inserts_inside_last_entry_before_trailing_comments(tmp_path):
    """Regression: the real books.yaml ends with a commented-out section.

    Scanning for the end of an entry by looking for the next `- slug:` runs to
    EOF on the *last* book, so an inserted key landed after those comments —
    still YAML-parseable, but outside the entry and plainly wrong in the file.
    """
    m = tmp_path / "b.yaml"
    m.write_text(
        'books:\n'
        '  - slug: only\n'
        '    ocr_dir: "o"\n'
        '    pdf: "p.pdf"\n'
        '    status: fixture\n'
        '\n'
        '# ── Not yet OCR\'d ────────────────\n'
        '# notes about future books\n'
        '#   some-file.pdf   18pp\n',
        encoding="utf-8")
    save_thresholds(m, "only", 0.9, 0.5)
    out = m.read_text(encoding="utf-8")
    lines = out.splitlines()
    i_status = lines.index("    status: fixture")
    i_avg = next(i for i, l in enumerate(lines) if "lowconf_avg" in l)
    i_comment = next(i for i, l in enumerate(lines) if l.startswith("# ──"))
    assert i_status < i_avg < i_comment, f"key landed outside the entry:\n{out}"
    assert out.rstrip().endswith("#   some-file.pdf   18pp")
    b = load_books(m, tmp_path)[0]
    assert (b.lowconf_avg, b.lowconf_min) == (0.9, 0.5)


def test_save_thresholds_rejects_unknown_book(tmp_path):
    m = tmp_path / "b.yaml"
    m.write_text(MANIFEST, encoding="utf-8")
    with pytest.raises(KeyError):
        save_thresholds(m, "nope", 0.5, 0.5)


@pytest.mark.parametrize("avg,mn", [(-0.1, 0.5), (1.1, 0.5), (0.5, -0.1),
                                    (0.5, 1.1)])
def test_save_thresholds_rejects_out_of_range(tmp_path, avg, mn):
    # Confidence scores are probabilities; a cutoff outside 0..1 flags either
    # everything or nothing, which silently breaks review.
    m = tmp_path / "b.yaml"
    m.write_text(MANIFEST, encoding="utf-8")
    with pytest.raises(ValueError):
        save_thresholds(m, "alpha", avg, mn)
    assert m.read_text(encoding="utf-8") == MANIFEST  # unchanged on rejection
