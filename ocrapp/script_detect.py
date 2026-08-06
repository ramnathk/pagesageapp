from __future__ import annotations

_DEVANAGARI_START = 0x0900
_DEVANAGARI_END = 0x097F


def detect_script(text: str) -> str:
    for ch in text:
        if _DEVANAGARI_START <= ord(ch) <= _DEVANAGARI_END:
            return "devanagari"
    return "iast-latin"
