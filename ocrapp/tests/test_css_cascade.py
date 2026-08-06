"""Guards the hover-highlight cascade.

Regression: `.blk.hl` and `.blk.lowconf` have equal specificity (0,2,0), so
source order decides the winner. With `.lowconf` last, hovering a
low-confidence box highlighted nothing in the text pane — the amber background
overpainted the highlight. Hovering a normal block worked, which made the bug
look like a broken event listener rather than a CSS conflict.
"""
from __future__ import annotations
import re


def _css(repo_root) -> str:
    return (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")


def _line_of(css: str, selector: str) -> int:
    for i, line in enumerate(css.split("\n"), 1):
        if line.strip().startswith(selector + " "):
            return i
    raise AssertionError(f"selector not found: {selector}")


def test_hl_wins_over_lowconf_in_text_pane(repo_root):
    css = _css(repo_root)
    assert _line_of(css, ".blk.hl") > _line_of(css, ".blk.lowconf"), (
        ".blk.hl must come after .blk.lowconf or the hover highlight on a "
        "low-confidence block is invisible"
    )


def test_hl_highlights_via_outline_too(repo_root):
    # `outline` is set by no other .blk rule, so the highlight survives
    # regardless of which background rule wins.
    css = _css(repo_root)
    rule = re.search(r"\.blk\.hl\s*\{([^}]*)\}", css, re.S).group(1)
    assert "outline" in rule


def test_lowconf_flag_survives_hover(repo_root):
    # The amber low-confidence background must NOT be reset inside .blk.hl —
    # a hovered low-confidence block should still read as low-confidence.
    css = _css(repo_root)
    rule = re.search(r"\.blk\.hl\s*\{([^}]*)\}", css, re.S).group(1)
    assert "#fff7e6" not in rule and "box-shadow" not in rule
