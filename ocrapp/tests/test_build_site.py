from __future__ import annotations
import json

import pytest

from ocrapp.blocks import build_registry, write_registry
from ocrapp.build_site import build, reflow
from ocrapp.manual_links import apply_links

BOOK_DIR = "books/kalikapurana"


@pytest.fixture(scope="module")
def registry(repo_root):
    return build_registry(repo_root / BOOK_DIR, "kalikapurana")


def _defaults(registry):
    """Annotations as the editor would present them before any human work."""
    from ocrapp.annotations import defaults_for
    return {b["id"]: defaults_for(b)
            for p in registry["pages"].values() for b in p["blocks"]}


def test_reflow_drops_skipped_blocks(registry):
    ann = _defaults(registry)
    ids = {u["id"] for u in reflow(registry, ann)}
    headers = [b["id"] for p in registry["pages"].values()
               for b in p["blocks"] if b["type"] == "header"]
    assert headers, "fixture should have header blocks"
    assert not (ids & set(headers)), "auto-skipped headers must not be emitted"


def test_reflow_follows_reading_order_on_two_column_page(registry):
    ann = _defaults(registry)
    page1 = [u for u in reflow(registry, ann) if u["page"] == 1]
    orders = [u["reading_order"] for u in page1]
    assert orders == sorted(orders)


def test_annotation_text_overrides_ocr(registry):
    ann = _defaults(registry)
    target = "kalikapurana-p7-003"
    ann[target] = {**ann[target], "human_edited_content": "CORRECTED"}
    unit = next(u for u in reflow(registry, ann) if u["id"] == target)
    assert unit["text"] == "CORRECTED"


def test_reflow_preserves_manual_refs_from_overlaid_blocks(registry):
    """Documents that reflow() carries footnote_refs straight off the block --
    it does not itself apply the overlay. See test_build_applies_manual_links
    below for the regression guard on build()'s own overlay call.
    """
    body, note = "kalikapurana-p6-002", "kalikapurana-p1-011"
    stored = {body: {"footnote_links": [{"target": note, "n": 5}]}}
    linked = {"pages": {
        num: {**page, "blocks": apply_links(page["blocks"], stored)}
        for num, page in registry["pages"].items()
    }}
    unit = next(u for u in reflow(linked, _defaults(registry)) if u["id"] == body)
    assert any(r.get("target") == note and r.get("manual")
               for r in unit["footnote_refs"] or [])


def test_hyphen_rejoins_across_the_real_page_boundary(registry):
    """Page 1 '...produced the purāṇa-' + page 2 'saṃhitā out of...'.

    Run against the real registry, not a two-block stub: the halves are
    separated by three `references` blocks and two `header`s, which is exactly
    what a stub would hide.
    """
    units = reflow(registry, _defaults(registry))
    joined = [u for u in units if "purāṇasaṃhitā" in u["text"]]
    assert joined, "hyphenated word split across pages was not rejoined"
    assert not any(u["text"].rstrip().endswith("purāṇa-") for u in units)


def test_reference_blocks_are_never_joined(registry):
    """Page 1's references end with entries like '5. Brahmāṇḍa-P.'.

    Citations are full of internal hyphens; joining across them would corrupt
    the reference list.
    """
    units = reflow(registry, _defaults(registry))
    refs = [u for u in units if u["type"] == "references"]
    assert refs, "fixture should have reference blocks"
    for r in refs:
        assert "Brahmāṇḍa-P.saṃhitā" not in r["text"]


def test_non_hyphenated_boundary_is_not_joined():
    """The negative case that catches an over-eager rule."""
    reg = {"book": "b", "pages": {
        "1": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p1-000", "page": 1, "type": "text", "ocr_content": "first page ends",
             "parsed_content": "first page ends", "reading_order": 0}]},
        "2": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p2-000", "page": 2, "type": "text", "ocr_content": "second page starts",
             "parsed_content": "second page starts", "reading_order": 0}]},
    }}
    ann = {i: {"skip": False} for i in ("b-p1-000", "b-p2-000")}
    units = reflow(reg, ann)
    assert len(units) == 2
    assert units[0]["text"] == "first page ends"


SENTINEL = "PRIVATE-NOTE-SHOULD-NEVER-PUBLISH"


def _publishable(tmp_path, repo_root, status="published"):
    """Copy the fixture OCR dir into a tmp data root under the given status."""
    import shutil
    src = repo_root / BOOK_DIR
    dst = tmp_path / "book.ocr"
    shutil.copytree(src, dst)
    (tmp_path / "sample.pdf").write_bytes(b"%PDF-1.4\n")
    write_registry(dst, build_registry(dst, "kalikapurana"))
    manifest = tmp_path / "books.yaml"
    manifest.write_text(
        "books:\n"
        "  - slug: kalikapurana\n"
        '    ocr_dir: "book.ocr"\n'
        '    pdf: "sample.pdf"\n'
        '    title: "Kālikāpurāṇa"\n'
        '    source_url: "https://archive.org/details/example"\n'
        '    source_note: "Tr. B.N. Śāstrī"\n'
        f"    status: {status}\n",
        encoding="utf-8",
    )
    return manifest, dst


def test_build_applies_manual_links(tmp_path, repo_root, monkeypatch):
    """Regression: build() must overlay footnote_links before reflow(), not
    just get_page()/preview_book(). Fails if the overlay call is removed from
    build() -- reflow() alone never applies stored links.

    Spies on build_site.render_book (still delegating to the real renderer,
    so the rest of build() runs unmodified) to inspect the units it actually
    fed reflow()'s output through -- render_unit() only draws a clickable
    marker when the OCR text itself still has the digit, which is not this
    fixture block's case (the marker digit is what got eaten, per the spec),
    so the HTML alone can't pin this; the unit's footnote_refs can.

    Writes to the tmp copy of annotations.json that _publishable() makes
    (tmp_path/book.ocr), never to the committed fixture.
    """
    from ocrapp import annotations as ann
    from ocrapp import build_site

    manifest, ocr = _publishable(tmp_path, repo_root)
    body, note = "kalikapurana-p6-002", "kalikapurana-p1-011"
    ann.update(ocr, body, {"footnote_links": [{"target": note, "n": 5}]})

    captured = {}
    real_render_book = build_site.render_book

    def spy(book, units):
        captured["units"] = units
        return real_render_book(book, units)

    monkeypatch.setattr(build_site, "render_book", spy)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)

    unit = next(u for u in captured["units"] if u["id"] == body)
    assert any(r.get("target") == note and r.get("manual")
               for r in unit["footnote_refs"] or []), \
        "manual link must reach the units build() renders from"


def test_fixture_book_produces_no_public_page(tmp_path, repo_root):
    manifest, _ = _publishable(tmp_path, repo_root, status="fixture")
    out = tmp_path / "site"
    built = build(tmp_path, manifest, out)
    assert built == []
    assert not (out / "kalikapurana").exists()
    assert (out / "index.html").exists()  # the (empty) book list still builds


def test_published_book_renders(tmp_path, repo_root):
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    assert build(tmp_path, manifest, out) == ["kalikapurana"]
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")
    assert "Kālikāpurāṇa" in html            # diacritics survive
    assert "purāṇasaṃhitā" in html           # reflow joined the split word
    assert 'lang="sa"' in html or 'lang="en"' in html
    assert "archive.org/details/example" in html   # attribution published


def test_publish_allowlist_leaks_nothing(tmp_path, repo_root):
    manifest, ocr = _publishable(tmp_path, repo_root)
    # Seed a private note and a low confidence score on a real block.
    from ocrapp import annotations as ann
    ann.update(ocr, "kalikapurana-p1-002", {"notes": SENTINEL})
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    assert SENTINEL not in html, "private notes must never be published"
    assert "confidence" not in html.lower()
    assert "_scan" not in html
    assert "topLeftX" not in html and '"box"' not in html
    # No scan images anywhere in the built tree.
    assert not list(out.rglob("*.jpg"))


def test_figure_is_copied_and_linked(tmp_path, repo_root):
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    assert (out / "kalikapurana" / "img-0.jpeg").exists(), \
        "the fixture's one figure (page-13/img-0.jpeg) must be copied"
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")
    assert 'src="img-0.jpeg"' in html, "figures must be relative, not /api/ URLs"
    assert "/api/books/" not in html, "editor-only routes 404 on a static host"


def test_font_is_self_hosted_not_cdn(tmp_path, repo_root):
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    css = (out / "style.css").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in css and "fonts.gstatic.com" not in css, \
        "no CDN fonts: the site must work offline and not leak reader IPs"
    assert (out / "fonts" / "NotoSerifDevanagari-Regular.woff2").exists()
    assert (out / "fonts" / "OFL.txt").exists(), "OFL requires the licence ship"
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")
    assert "http://" not in html.replace("http://www.w3.org", ""), \
        "no external assets in the published page"


def test_devanagari_font_covers_the_corpus(repo_root):
    """The font must cover every Devanagari codepoint the corpus actually uses.

    A missing glyph renders as tofu, which for a reading site is silent data
    loss -- the text looks present but is unreadable.
    """
    fonttools = pytest.importorskip("fontTools.ttLib")
    import glob
    ttf = repo_root / "ocrapp" / "static" / "fonts" / "NotoSerifDevanagari-Regular.woff2"
    font = fonttools.TTFont(str(ttf))
    cmap = set()
    for t in font["cmap"].tables:
        cmap |= set(t.cmap)
    chars = set()
    for p in glob.glob(str(repo_root / BOOK_DIR / "pages" / "page-*" / "page-metadata.json")):
        for b in json.load(open(p, encoding="utf-8"))["blocks"]:
            chars |= set(b["content"])
    used = {c for c in chars if "ऀ" <= c <= "ॿ" or (c.isalpha() and ord(c) < 0x900)}
    missing = {c for c in used if ord(c) not in cmap}
    assert not missing, f"font lacks glyphs for: {sorted(missing)}"


def test_tables_render_as_html_not_raw_pipes(tmp_path, repo_root):
    """The Śloka Index pages are almost entirely tables."""
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")
    assert "<table" in html and "<td>" in html
    assert "| ७५.५१ |" not in html, "raw markdown pipes leaked into the page"


def test_index_lists_only_published_books(tmp_path, repo_root):
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    idx = (out / "index.html").read_text(encoding="utf-8")
    assert "Kālikāpurāṇa" in idx
    assert 'href="kalikapurana/' in idx


def test_index_entry_shows_title_source_note_and_page_count(tmp_path, repo_root):
    # One index line per book is too thin to choose from once there are
    # several: the source note distinguishes editions of the same text, and
    # the page count says how much of it is actually transcribed.
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    idx = (out / "index.html").read_text(encoding="utf-8")
    assert "Tr. B.N. Śāstrī" in idx
    assert "13 pages" in idx


def test_index_omits_a_published_book_that_failed_to_build(tmp_path, repo_root):
    # build() skips a published book with no blocks.json. Listing it anyway
    # would link the index to a directory that was never written.
    manifest, dst = _publishable(tmp_path, repo_root)
    (dst / "blocks.json").unlink()
    out = tmp_path / "site"
    assert build(tmp_path, manifest, out) == []
    idx = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="kalikapurana/' not in idx


def test_skipped_block_between_halves_does_not_block_join():
    """The header auto-skip dependency, asserted directly."""
    reg = {"book": "b", "pages": {
        "1": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p1-000", "page": 1, "type": "text", "ocr_content": "a purāṇa-",
             "parsed_content": "a purāṇa-", "reading_order": 0}]},
        "2": {"width": 100, "height": 100, "blocks": [
            {"id": "b-p2-000", "page": 2, "type": "header", "ocr_content": "RunningHead",
             "parsed_content": "RunningHead", "reading_order": 0},
            {"id": "b-p2-001", "page": 2, "type": "text", "ocr_content": "saṃhitā rest",
             "parsed_content": "saṃhitā rest", "reading_order": 1}]},
    }}
    ann = {"b-p1-000": {"skip": False}, "b-p2-000": {"skip": True},
           "b-p2-001": {"skip": False}}
    units = reflow(reg, ann)
    assert units[0]["text"] == "a purāṇasaṃhitā rest"
    assert len(units) == 1


def test_footnote_markers_are_anchored_in_the_built_page(tmp_path, repo_root):
    """A marker links to its note, and the note carries the matching id.

    Also asserts the per-column result survives rendering: page 1's two "note 1"
    markers must resolve to different targets.
    """
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    assert '<sup class="fnm"><a href="#kalikapurana-p1-006">1</a></sup>' in html
    assert 'id="kalikapurana-p1-006"' in html, "the note needs the anchor id"
    # Right column's note 1 is a different block than the left column's.
    assert '<sup class="fnm"><a href="#kalikapurana-p1-017">1</a></sup>' in html


def test_unmatched_marker_renders_without_a_link(tmp_path, repo_root):
    """OCR dropped these notes; the marker offers no dead link -- and says so.

    Previously the unlinked marker was byte-identical to a working one, so a
    reader only learned it was dead by clicking it. It now carries `fnm-dead`
    and a trailing degree sign; see the reader-visible-footnote-gaps spec.
    """
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    import re
    unlinked = re.findall(r'<sup class="fnm fnm-dead"[^>]*>([^<]*)</sup>', html)
    assert len(unlinked) == 4, f"expected the 4 known orphan markers, got {unlinked}"
    assert all(m.endswith("°") for m in unlinked), \
        f"every orphan marker carries the ° convention, got {unlinked}"
    # No anchor: the "never guess" rule is unchanged by the marking.
    assert not re.search(r'<sup class="fnm fnm-dead"[^>]*><a', html)


def test_page_level_keys_never_reach_the_site(tmp_path, repo_root):
    """`page:N` records are editor bookkeeping, not blocks.

    build() indexes annotations by block id rather than iterating the file's
    keys, so these are structurally invisible to it -- this pins that, since a
    future rewrite to `for k, v in stored.items()` would silently publish them.
    """
    manifest, ocr = _publishable(tmp_path, repo_root)
    from ocrapp import annotations as ann
    ann.update(ocr, "page:1", {"reviewed": True, "notes": SENTINEL})
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")
    assert SENTINEL not in html
    assert "reviewed" not in html.lower()


# --- confirmations never reach the public site (2026-09-01 spec R7) ---
# These prove a containment guarantee that already holds by construction:
# PUBLIC_FIELDS is a closed allowlist and reflow() copies only named keys.
# They exist so a future field cannot silently start leaking.

def test_confirmed_is_not_a_public_field():
    from ocrapp.build_site import PUBLIC_FIELDS
    assert "confirmed" not in PUBLIC_FIELDS


def test_reflow_never_emits_confirmed(registry):
    """Review bookkeeping is not corpus data."""
    first = registry["pages"]["1"]["blocks"][0]["id"]
    units = reflow(registry, {first: {"unit_type": "mula",
                                      "confirmed": ["script", "unit_type"]}})
    assert units, "fixture should produce units"
    for u in units:
        assert "confirmed" not in u
    target = next(u for u in units if u["id"] == first)
    assert target["unit_type"] == "mula", "the real edit still lands"


def test_prefill_never_leaks_into_public_units(registry):
    """blocks.json now carries `prefill`; reflow() must not copy it through."""
    units = reflow(registry, {})
    for u in units:
        assert "prefill" not in u


def test_bracket_marker_renders_as_a_linked_superscript():
    from ocrapp.build_site import _with_markers
    out = _with_markers("dharma[^3] and", [{"n": 3, "target": "b-p1-019"}],
                        bracket=True)
    assert '<sup class="fnm"><a href="#b-p1-019">3</a></sup>' in out
    assert "[^3]" not in out, "the notation is editing syntax, not output"


def test_other_markers_survive_alongside_a_manual_one():
    """The regression this whole task exists to prevent.

    _with_markers() abandons the block when counts disagree, so a hand-added
    marker the refs list did not know about used to blank every marker in the
    block -- including the correct, computed ones.
    """
    from ocrapp.build_site import _with_markers
    refs = [{"n": 2, "target": "b-1"}, {"n": 4, "target": "b-2"}]
    out = _with_markers("a[^2]b[^4]c", refs, bracket=True)
    assert 'href="#b-1"' in out and 'href="#b-2"' in out


def test_unlinked_bracket_marker_renders_without_a_link():
    from ocrapp.build_site import _with_markers
    out = _with_markers("x[^9]", [{"n": 9}], bracket=True)
    assert 'class="fnm fnm-dead"' in out
    assert "9°</sup>" in out, "the ° is what a reader actually sees"
    assert "<a" not in out, "still no dead link -- 'never guess' is unchanged"


def test_dead_marker_names_the_missing_note_in_its_title():
    """The tooltip is the only explanation a reader gets on hover, so it must
    name which note is missing rather than say something generic."""
    from ocrapp.build_site import _with_markers
    out = _with_markers("x[^9]", [{"n": 9}], bracket=True)
    assert 'title="Footnote 9 is missing from the scanned page"' in out


def test_working_marker_gains_no_dead_marking():
    """The ° must not bleed onto resolved markers -- otherwise the convention
    says nothing."""
    from ocrapp.build_site import _with_markers
    out = _with_markers("dharma[^3] and", [{"n": 3, "target": "b-p1-019"}],
                        bracket=True)
    assert "fnm-dead" not in out
    assert "°" not in out


def test_superscript_path_is_untouched():
    from ocrapp.build_site import _with_markers
    out = _with_markers("dharma³", [{"n": 3, "target": "t"}])
    assert '<sup class="fnm"><a href="#t">³</a></sup>' in out


def test_reordered_manual_ref_does_not_cross_wire_with_a_geometric_one():
    """A manual ref is appended to the refs list regardless of where its token
    ends up in the text (apply_links() only ever appends). Once a human drags
    the marker ahead of a surviving geometric one, a positional zip pairs each
    token with the wrong ref -- the digit AND the href both come from the
    ref, so the mismatch is silent. Matching by number keeps each token wired
    to its own note no matter the order refs arrive in.
    """
    from ocrapp.build_site import _with_markers
    # geometric ref for note 3 built first, manual ref for note 1 appended
    # after -- but the [^1] token was dragged in front of [^3] in the text.
    refs = [{"n": 3, "target": "geo-block"}, {"n": 1, "target": "manual-block", "manual": True}]
    out = _with_markers("[^1]word[^3]", refs, bracket=True)
    assert '<a href="#manual-block">1</a>' in out
    assert '<a href="#geo-block">3</a>' in out
    # and not cross-wired
    assert '<a href="#geo-block">1</a>' not in out
    assert '<a href="#manual-block">3</a>' not in out


def test_same_number_cited_twice_consumes_refs_in_order():
    """A block can cite the same note twice ([^1] ... [^1]); matching by
    number alone must not collapse both tokens onto the same ref or drop one.
    """
    from ocrapp.build_site import _with_markers
    refs = [{"n": 1, "target": "b-a"}, {"n": 1, "target": "b-b"}]
    out = _with_markers("x[^1]y[^1]z", refs, bracket=True)
    assert out.count('<a href="#b-a">1</a>') == 1
    assert out.count('<a href="#b-b">1</a>') == 1


# --- Reader-visible footnote gaps (issue-types.md §1, §2) --------------------
# Spec: docs/superpowers/specs/2026-09-15-reader-visible-footnote-gaps-design.md


def test_uncited_notes_are_marked_for_the_reader(tmp_path, repo_root):
    """A printed note nothing points at reads as ordinary small print today.

    The fixture's 7 uncited notes are the §2 half of the broken link; the
    count is the same one test_footnotes.py locks in.
    """
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    assert html.count("u-uncited") == 7, "the 7 known uncited notes"


def test_cited_note_is_not_marked_uncited(tmp_path, repo_root):
    """The note page 1's marker 1 resolves to has a backlink, so it is fine."""
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    import re
    para = re.search(r'<p class="([^"]*)"[^>]*id="kalikapurana-p1-006"', html)
    assert para, "the cited note should still render with its anchor id"
    assert "u-uncited" not in para.group(1)


def test_cross_page_manual_link_does_not_read_as_uncited(tmp_path, repo_root):
    """Regression for the trap the whole book-wide pass exists to avoid.

    apply_links() writes the forward ref but *no backlink* when the target sits
    on another page -- normal, and the case manual linking exists for
    (manual_links.py:21-23). So `footnote_markers == []` does not mean uncited
    once a human has linked across pages. fn_counts() is still right for the
    editor, where such a note wants a look; on the reader site the note IS
    linked, and marking it would print a false claim to a reader.

    p1-011 is genuinely one of the 7 uncited notes, and p6-002 is on another
    page -- the same pairing test_build_applies_manual_links uses.
    """
    from ocrapp import annotations as ann

    manifest, ocr = _publishable(tmp_path, repo_root)
    body, note = "kalikapurana-p6-002", "kalikapurana-p1-011"
    ann.update(ocr, body, {"footnote_links": [{"target": note, "n": 5}]})

    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    import re
    para = re.search(rf'<p class="([^"]*)"[^>]*id="{note}"', html)
    assert para, f"{note} should still render with its anchor id"
    assert "u-uncited" not in para.group(1), (
        "a note linked from another page is cited, not uncited -- marking it "
        "tells the reader something untrue"
    )
    # And the count drops by exactly that one.
    assert html.count("u-uncited") == 6


def test_editorial_note_documents_the_convention(tmp_path, repo_root):
    """Without this line the ° reads as a typo rather than a convention."""
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    assert "could not be recovered from the scan" in html
    assert "°" in html


def test_a_clean_book_carries_no_editorial_note(tmp_path, repo_root):
    """A book with no footnote gaps must look exactly as it does today."""
    from ocrapp.build_site import render_book
    from ocrapp.config import load_books

    manifest, _ = _publishable(tmp_path, repo_root)
    book = load_books(manifest, tmp_path)[0]
    units = [{"id": "b-1", "page": 1, "type": "text", "reading_order": 0,
              "text": "clean prose", "unit_type": None, "language": None,
              "script": "iast-latin", "footnote_refs": None,
              "footnote_n": None, "footnote_markers": None}]
    html = render_book(book, units)
    assert "could not be recovered" not in html
    assert "°" not in html


def test_uncited_marking_publishes_no_block_ids(tmp_path, repo_root):
    """`footnote_markers` newly reaches reflow()'s units, so pin that it only
    ever decides a CSS class -- the backlink ids themselves stay private.

    A note's *own* id is already published as its anchor; a citing body block's
    id has no reason to be.
    """
    manifest, _ = _publishable(tmp_path, repo_root)
    out = tmp_path / "site"
    build(tmp_path, manifest, out)
    html = (out / "kalikapurana" / "index.html").read_text(encoding="utf-8")

    assert "footnote_markers" not in html
    # p1-002 cites note p1-006; it is a body block, so its id must not appear.
    assert "kalikapurana-p1-002" not in html
