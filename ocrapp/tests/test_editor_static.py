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


def test_rail_reuses_the_existing_flag_rules(repo_root):
    """The rail must derive from isLow/annotated/fnCounts, not restate them.

    A second copy of the low-confidence rule drifts the moment a threshold
    changes: the block goes red and its rail row does not.
    """
    fn = _block_at(_js(repo_root), "function pageStats()")
    for helper in ("isLow(b)", "annotated(ANN[b.id])", "fnCounts(b)"):
        assert helper in fn, f"pageStats must reuse {helper}"
    assert "LOWCONF" not in fn, "thresholds belong to isLow(), not the rail"
    assert "footnote_refs" not in fn, "orphan/uncited belong to fnCounts()"


def test_fnbadge_and_rail_share_one_footnote_rule(repo_root):
    """fnBadge must delegate to fnCounts, not keep its own copy -- otherwise the
    badge and the rail counter can disagree about the same block."""
    fn = _block_at(_js(repo_root), "function fnBadge(b)")
    assert "fnCounts(b)" in fn, "fnBadge must derive from fnCounts"


def test_rail_is_not_rebuilt_on_scroll(repo_root):
    """sync() runs per animation frame; a full innerHTML rebuild there drops
    frames on an 868-page book. It may only move the .cur class."""
    fn = _block_at(_js(repo_root), "function wireNav(n)")
    assert "paintRail()" not in fn, "rail rebuild must not sit on the scroll path"
    assert ".rr.cur" in fn, "sync must move the .cur marker"


def test_rail_repaints_where_its_counts_can_change(repo_root):
    """The three events that invalidate a count: an edit, a threshold change,
    and a filter click. Miss one and the rail silently goes stale."""
    js = _js(repo_root)
    assert "paintRail()" in _block_at(js, "async function saveField(patch)")
    assert "paintRail()" in _block_at(js, "function repaintConfidence()")
    assert "paintRail()" in _block_at(js, "function buildRail(n, go)")


def test_counter_click_is_handled_before_the_row(repo_root):
    """A counter sits inside .rr, so the row handler must not shadow it.

    If the .rr branch ran first, clicking `low=7` would scroll to the top of the
    page instead of the block you aimed at -- the counters would look clickable
    and silently do the wrong thing.
    """
    fn = _block_at(_js(repo_root), "function buildRail(n, go)")
    assert fn.index('closest(".rc")') < fn.index('closest(".rr")'), (
        "the .rc branch must precede the .rr branch"
    )


def test_rail_jump_uses_reading_order(repo_root):
    """"First matching block" means first as read, not first in the OCR array.

    Mistral emits blocks in detection order; reading_order is the reconstructed
    one. Sorting by the wrong key lands you mid-page on a two-column spread.
    """
    fn = _block_at(_js(repo_root), "function railJump(p, kind)")
    assert "reading_order" in fn, "jump must resolve by reading order"
    for helper in ("isLow(b)", "annotated(ANN[b.id])", "fnCounts(b)"):
        assert helper in fn, f"railJump must reuse {helper}"


def test_reviewed_control_is_a_toggle_not_a_checkbox(repo_root):
    """A column of checkboxes reads as row-selection for a bulk action.

    There are no bulk operations, so the reviewed flag renders as a per-page
    state toggle instead. Guarded because a checkbox is the obvious thing to
    reach for and would silently reintroduce the wrong affordance.
    """
    fn = _block_at(_js(repo_root), "function railRow(p, s, cur)")
    assert "type='checkbox'" not in fn, "reviewed must not render as a checkbox"
    assert "aria-pressed" in fn, "the toggle must expose its pressed state"
    # Markup alone was not enough: a tick rendered on every unreviewed row still
    # read as a checklist awaiting ticks, which is the affordance being avoided.
    # The resting state must therefore carry no mark at all.
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    rest = re.search(r"\n\.rv \{[^}]*\}", css).group(0)
    assert "opacity: 0" in rest, (
        "the unreviewed control must be invisible at rest, not a grey tick"
    )
