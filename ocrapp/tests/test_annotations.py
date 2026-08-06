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
