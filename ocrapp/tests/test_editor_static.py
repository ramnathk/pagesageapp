"""Static guards on the editor frontend.

No browser in CI, so these check the two failure modes that are invisible
until someone is actually typing into the editor:

1. `SLUG` was declared and never assigned, so every autosave PUT went to
   /api/books/null/... and 404'd.
2. An unguarded keydown handler makes `s` toggle skip while you are typing
   an `s` into the text area.
"""
from __future__ import annotations
import re


def _js(repo_root) -> str:
    return (repo_root / "ocrapp" / "static" / "app.js").read_text(encoding="utf-8")


def _block_at(src: str, needle: str) -> str:
    """Source from `needle` to its matching close brace.

    A non-greedy regex is wrong here: it stops at the first `\\n}`, which inside
    these functions is an inner arrow function, not the function's own end.
    """
    start = src.index(needle)
    depth, i = 0, src.index("{", start)
    for j in range(i, len(src)):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[start:j + 1]
    raise AssertionError(f"unbalanced braces after {needle!r}")


def test_slug_is_assigned_before_use(repo_root):
    js = _js(repo_root)
    assert re.search(r"\bSLUG\s*=\s*books\[0\]\.slug|slug\s*=\s*SLUG\s*=", js), (
        "SLUG must be assigned from the book list; otherwise every autosave "
        "PUTs to /api/books/null/blocks/..."
    )


def test_keyboard_shortcuts_are_guarded_while_typing(repo_root):
    body = _block_at(_js(repo_root), 'addEventListener("keydown"')
    # The bare `return` guard must precede every single-letter shortcut.
    guard = body.index("if (typing(e)")
    for key in ('e.key === "s"', 'e.key === "j"', 'e.key === "k"'):
        assert body.index(key) > guard, f"{key} dispatched before typing() guard"


def test_typing_guard_covers_all_editable_targets(repo_root):
    fn = _block_at(_js(repo_root), "function typing(e)")
    for tag in ("TEXTAREA", "INPUT", "SELECT"):
        assert tag in fn, f"typing() must treat <{tag.lower()}> as typing"


def test_annotation_text_uses_value_not_innerhtml(repo_root):
    fn = _block_at(_js(repo_root), "function select(id)")
    assert "F.text.value" in fn
    assert "innerHTML" not in fn, "annotation text is user-controlled"


def test_editor_pane_markup_present(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    for el in ("edText", "edType", "edLang", "edScript", "edSkip", "edNotes"):
        assert f'id="{el}"' in html, f"missing editor field {el}"
    # unit_type options must match the corpus vocabulary exactly.
    for v in ("mula", "commentary", "translation", "transcription", "reference"):
        assert f'value="{v}"' in html


def test_only_the_counterpart_pane_scrolls(repo_root):
    """Clicking scrolls the other pane, never the element clicked.

    Regression: select() centered the clicked .blk *and* the handler centered
    its counterpart .bx. Both panes share one scroller, so the second scroll
    won and displaced the block under the cursor. select() must stay
    scroll-free; only the counterpart moves, and only when off-screen.
    """
    src = _js(repo_root)
    assert "scrollIntoView" not in _block_at(src, "function select(id)"), \
        "select() must not scroll -- it runs for the clicked element too"
    fn = _block_at(src, "function wire()")
    assert "inView(other)" in fn, "counterpart scrolls only when off-screen"


def test_footnote_badge_only_fires_on_unreconciled_blocks(repo_root):
    """A cited note and a linked marker must stay silent, or every block warns."""
    js = _js(repo_root)
    assert "function fnBadge(b)" in js
    assert "${conf}${fnBadge(b)}" in js, "badge must render beside the confidence chip"
    # Both arms are gated: orphan count non-zero, or a note with no backlinks.
    assert "filter(r => !r.target)" in js
    assert "footnote_markers || []).length === 0" in js


def test_footnote_map_is_rendered_and_wired(repo_root):
    """Both directions of the link list, and a jump that does not self-select."""
    js = _js(repo_root)
    assert "function fnLinks(b)" in js
    assert "${fnLinks(b)}" in js, "the map must be emitted into the block"
    # Body blocks list notes; note blocks list citing blocks.
    assert "footnote_refs" in js and "cited by" in js
    # The chip must not reuse data-id: wire() binds every [data-id], and these
    # sit inside a .blk that already has one.
    assert "data-fn=" in js
    click = _block_at(js, "function wireFnLinks(root)")
    assert "stopPropagation" in click, "parent .blk would otherwise select itself"
    assert "CSS.escape" in click, "ids reach a selector, so they must be escaped"


def test_footnote_panel_in_editor_rail_is_read_only(repo_root):
    """The rail shows derived footnote data; it must never save it back."""
    js = _js(repo_root)
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="edFn"' in html and 'id="edFnWrap"' in html
    assert "paintFnPanel(id)" in js, "the panel must repaint on selection"
    panel = _block_at(js, "function paintFnPanel(id)")
    assert "saveField" not in panel, "derived data must not be written to annotations"
    # Rail links reuse the pane's wiring rather than duplicating it.
    assert "wireFnLinks(F.fn)" in panel


def test_footnote_numbers_are_escaped_into_markup(repo_root):
    """Every value interpolated into footnote markup goes through esc().

    footnote_n is app-minted from a regex today, so this is defence in depth --
    but the rule in this file is that nothing reaches markup unescaped.
    """
    js = _js(repo_root)
    for fn in ("function fnLinks(b)", "function paintFnPanel(id)"):
        block = _block_at(js, fn)
        assert "${b.footnote_n}" not in block, f"{fn}: unescaped footnote_n"
        assert "${r.n}" not in block, f"{fn}: unescaped marker number"
