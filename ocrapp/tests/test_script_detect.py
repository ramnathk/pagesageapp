from __future__ import annotations
from ocrapp.script_detect import detect_script


def test_pure_devanagari():
    assert detect_script("प्रकाशस्यात्मविश्रान्ति") == "devanagari"


def test_iast_latin():
    assert detect_script("śrutistu vedo vijñeyo dharma-śāstram") == "iast-latin"


def test_mixed_prefers_devanagari():
    assert detect_script("The Viṣṇu-P. उच्छिष्ट") == "devanagari"


def test_empty_defaults_latin():
    assert detect_script("") == "iast-latin"
