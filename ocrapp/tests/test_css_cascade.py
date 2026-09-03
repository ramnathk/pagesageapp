"""Guards the hover-highlight cascade.

Regression: `.blk.hl` and `.blk.lowconf` have equal specificity (0,2,0), so
source order decides the winner. With `.lowconf` last, hovering a
low-confidence box highlighted nothing in the text pane — the amber background
overpainted the highlight. Hovering a normal block worked, which made the bug
look like a broken event listener rather than a CSS conflict.

The amber background is gone (it collided with the `references` type colour, and
striped/dashed borders and grey fills were both rejected as visually noisy). Low
confidence is now a second red bar to the right of the type bar. `.lowconf` sets
no `background`, so the ordering guard is not load-bearing today — it is kept so
a future background-based flag cannot silently swallow the hover highlight
again.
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
    # A hovered low-confidence block must still read as low-confidence, so .hl
    # may not reset whatever carries the flag -- today the inset `box-shadow`.
    css = _css(repo_root)
    rule = re.search(r"\.blk\.hl\s*\{([^}]*)\}", css, re.S).group(1)
    assert "box-shadow" not in rule, ".blk.hl must not clear the red flag bar"


def test_lowconf_is_a_second_red_bar_and_nothing_else(repo_root):
    """A red bar beside the type bar -- no fill, no dimming, no restyled type bar.

    Red specifically because it can never be mistaken for a type colour, the way
    amber was against `references` (whose own type colour is orange).
    """
    css = _css(repo_root)
    rule = re.search(r"\.blk\.lowconf\s*\{(.*?)\}", css, re.S).group(1)
    assert "inset" in rule and "#dc2626" in rule, "flag is an inset red bar"
    # The spacer must be declared BEFORE the red bar: box-shadows paint
    # first-on-top, so the reverse order buries the gap and the bars merge.
    assert rule.index("#f4f2ee") < rule.index("#dc2626"), (
        "the background-coloured spacer must precede the red bar or the 2px gap "
        "is painted over"
    )
    assert "-2px" not in rule, (
        "no negative spread -- it shrinks the shadow on every side and halves "
        "the visible bar width"
    )
    assert "background" not in rule, "no fill -- rejected"
    assert "opacity" not in rule, "flagged text must stay full-contrast"
    assert "border-left-color" not in rule, "the type bar keeps its own colour"
    assert "dashed" not in rule and "repeating-linear-gradient" not in rule, (
        "no dashed or striped border -- rejected as visually noisy"
    )
    assert not re.search(r"\.blk\.lowconf\s+\.bd\s*\{", css), \
        "the body text of a flagged block must not be restyled"


def test_no_pane_hardcodes_the_header_height(repo_root):
    """Panes must track --barh, not a magic 46px or 52px.

    Bug B10: the header wrapped to 71px while .ed stayed pinned at 44px, so
    the header overlapped the editor. Any pane that hardcodes the height
    reintroduces it the moment the bar's height changes. Derived offsets
    (.scan +10px, .railtog +6px) must also use calc() so they stay in sync.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert "--barh:" in css, "--barh must be declared on :root"
    # Catch the base height and any derived offsets that should use calc()
    offenders = re.findall(r"top:\s*(?:46|52)px", css)
    assert offenders == [], f"{len(offenders)} selector(s) hardcode bar-coupled heights"
    # Verify the derived offsets use calc()
    assert "calc(var(--barh) + 10px)" in css, ".scan must use calc(var(--barh) + 10px)"
    assert "calc(var(--barh) + 6px)" in css, ".railtog must use calc(var(--barh) + 6px)"


def test_popover_is_not_nested_in_an_overflow_hidden_container(repo_root):
    """`.tgs` is `overflow: hidden` to clip the segmented control's corners.

    A popover nested inside it is clipped to the ~26px control and becomes
    invisible -- which silently took the legend and the confidence cutoffs with
    it. Both the settings popover and its trigger must sit outside `.tgs`.
    """
    import re
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    # Guard only holds while .tgs actually clips; if that changes, so can this.
    tgs = re.search(r"\.tgs \{[^}]*\}", css).group(0)
    assert "overflow: hidden" in tgs, "premise changed: .tgs no longer clips"
    for group in re.findall(r'<div class="tgs">(.*?)</div>', html, re.S):
        assert "keypop" not in group, "popover clipped inside .tgs"
        assert "<details" not in group, "<details> clipped inside .tgs"
    assert 'id="legend"' in html, "legend target must exist for main() to fill"
