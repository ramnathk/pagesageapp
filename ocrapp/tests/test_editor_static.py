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
