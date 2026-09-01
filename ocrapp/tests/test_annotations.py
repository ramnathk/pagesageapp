from __future__ import annotations
import json

from ocrapp import annotations as ann


def test_load_missing_file_is_empty(tmp_path):
    assert ann.load(tmp_path) == {}


def test_save_load_roundtrip_keeps_diacritics(tmp_path):
    ann.save(tmp_path, {"b-p1-000": {"text": "पठन्ति स्यात् स हीनायुः"}})
    assert ann.load(tmp_path)["b-p1-000"]["text"] == "पठन्ति स्यात् स हीनायुः"
    # Read the raw bytes: json.load() would happily decode \u-escapes, so only
    # inspecting the file itself proves ensure_ascii=False actually held.
    raw = (tmp_path / "annotations.json").read_text(encoding="utf-8")
    assert "पठन्ति" in raw
    assert "\\u" not in raw


def test_update_merges_rather_than_replaces(tmp_path):
    ann.update(tmp_path, "b-p1-000", {"unit_type": "mula"})
    merged = ann.update(tmp_path, "b-p1-000", {"language": "sa"})
    assert merged["unit_type"] == "mula"
    assert merged["language"] == "sa"
    assert ann.load(tmp_path)["b-p1-000"]["unit_type"] == "mula"


def test_update_creates_unknown_id(tmp_path):
    assert ann.update(tmp_path, "b-p9-007", {"skip": True}) == {"skip": True}


def test_saved_keys_are_sorted(tmp_path):
    ann.update(tmp_path, "b-p2-000", {"skip": True})
    ann.update(tmp_path, "b-p1-000", {"skip": True})
    raw = (tmp_path / "annotations.json").read_text(encoding="utf-8")
    assert list(json.loads(raw)) == ["b-p1-000", "b-p2-000"]


def test_defaults_skip_header_but_not_text():
    header = {"type": "header", "script": "iast-latin"}
    body = {"type": "text", "script": "devanagari"}
    assert ann.defaults_for(header)["skip"] is True
    assert ann.defaults_for(body)["skip"] is False


def test_defaults_prefill_script_and_reference_type():
    d = ann.defaults_for({"type": "references", "script": "iast-latin"})
    assert d["script"] == "iast-latin"
    assert d["unit_type"] == "reference"
    # language is human judgment: Devanagari carries both Sanskrit and Hindi,
    # so it must never be guessed.
    assert d["language"] is None


def test_defaults_leave_unit_type_null_for_plain_text():
    assert ann.defaults_for({"type": "text", "script": "devanagari"})["unit_type"] is None


def test_page_reviewed_flag_roundtrips(tmp_path):
    """"Reviewed" is a page-level human judgment with no block to attach to.

    A page read carefully and found clean is indistinguishable from one never
    opened -- both have zero block annotations -- so the flag has to be stored.
    It rides the existing flat map under a reserved `page:N` key; block ids are
    `<book>-p<n>-<seq>`, so the two can never collide.
    """
    ann.update(tmp_path, "page:7", {"reviewed": True})
    assert ann.load(tmp_path)["page:7"]["reviewed"] is True
    # Merge semantics hold for these keys too, as for any other record.
    merged = ann.update(tmp_path, "page:7", {"reviewed": False})
    assert merged == {"reviewed": False}


# ── provenance: prefills are suggestions, not human work ────────────────────
# See docs/superpowers/specs/2026-08-31-annotation-provenance-design.md.
# `defaults_for()` guesses `unit_type` for `references` blocks and `skip` for
# headers. Those guesses must never reach annotations.json, or the rail counts
# machine output as human edits (the 12/22-on-an-unedited-page bug).

REFS = {"type": "references", "script": "iast-latin"}
HEADER = {"type": "header", "script": "iast-latin"}


def test_accepting_a_prefill_writes_nothing(tmp_path):
    """R4/R8: agreeing with the machine is a no-op, not an edit."""
    ann.update(tmp_path, "b-p1-004", {"unit_type": "reference"},
               prefill=ann.defaults_for(REFS))
    assert ann.load(tmp_path) == {}


def test_empty_patch_creates_no_record(tmp_path):
    """R4: focus-then-blur on the text field must not leave `{"text": null}`."""
    ann.update(tmp_path, "b-p1-012", {"text": None},
               prefill=ann.defaults_for({"type": "text", "script": "devanagari"}))
    assert ann.load(tmp_path) == {}


def test_clearing_back_to_prefill_removes_the_record(tmp_path):
    """R5: undoing an edit fully undoes it, leaving no empty husk behind."""
    pre = ann.defaults_for(REFS)
    ann.update(tmp_path, "b-p1-004", {"unit_type": "mula"}, prefill=pre)
    assert ann.load(tmp_path)["b-p1-004"] == {"unit_type": "mula"}
    ann.update(tmp_path, "b-p1-004", {"unit_type": "reference"}, prefill=pre)
    assert "b-p1-004" not in ann.load(tmp_path)


def test_diverging_from_a_prefill_is_stored(tmp_path):
    """R1: only disagreement with the machine counts."""
    merged = ann.update(tmp_path, "b-p1-004", {"unit_type": "commentary"},
                        prefill=ann.defaults_for(REFS))
    assert merged == {"unit_type": "commentary"}


def test_explicit_false_against_a_true_prefill_survives(tmp_path):
    """R3: un-skipping a header is a real edit, even though `false` is falsy.

    The trap: stripping "empty" values by falsiness would silently discard
    this, and the header would spring back to skipped on reload. The rule is
    equality with the prefill, not falsiness.
    """
    ann.update(tmp_path, "b-p1-000", {"skip": False},
               prefill=ann.defaults_for(HEADER))
    assert ann.load(tmp_path)["b-p1-000"] == {"skip": False}


def test_update_without_prefill_still_stores_everything(tmp_path):
    """Page-level `page:N` records have no block and so no prefill."""
    ann.update(tmp_path, "page:7", {"reviewed": False})
    assert ann.load(tmp_path)["page:7"] == {"reviewed": False}
