"""Static guards on the editor frontend.

No browser in CI, so these check the two failure modes that are invisible
until someone is actually typing into the editor:

1. `SLUG` was declared and never assigned, so every autosave PUT went to
   /api/books/null/... and 404'd.
2. An unguarded keydown handler makes `s` toggle skip while you are typing
   an `s` into the text area.
"""
from __future__ import annotations
import json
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
    assert re.search(r"\bSLUG\s*=\s*pickBook\(|slug\s*=\s*SLUG\s*=", js), (
        "SLUG must be assigned from the book list; otherwise every autosave "
        "PUTs to /api/books/null/blocks/..."
    )


def _html(repo_root) -> str:
    return (repo_root / "ocrapp" / "static" / "index.html").read_text(
        encoding="utf-8")


def test_picker_exists_in_the_toolbar(repo_root):
    html = _html(repo_root)
    assert 'id="bookPick"' in html, "the toolbar needs a book <select>"
    assert 'id="bookTitle"' in html, (
        "the editor must name the book it is editing; the picker's own value "
        "is easy to miss while reading a page")


def test_editor_links_out_to_the_book_index(repo_root):
    assert '"/preview/"' in _html(repo_root), (
        "the editor needs a way back to the list of books")


def test_picker_selects_the_book_from_the_url(repo_root):
    js = _js(repo_root)
    assert "URLSearchParams" in js and '"book"' in js, (
        "?book=<slug> must choose the book, or switching cannot be "
        "bookmarked and the back button does nothing")


def test_picker_falls_back_to_the_first_book(repo_root):
    # An unknown or absent ?book= must not leave SLUG null and 404 every save.
    fn = _block_at(_js(repo_root), "function pickBook(")
    assert "books[0]" in fn


def test_picker_change_reloads_rather_than_swapping_in_place(repo_root):
    # Module-level state (ANN, PRE, LOWCONF, rail, panes) is built once at
    # boot. A reload rebuilds all of it; an in-place swap would have to reset
    # each by hand and leaks the previous book's annotations when it misses one.
    js = _js(repo_root)
    fn = _block_at(js, "function wirePicker(")
    assert "location.search" in fn or "location.href" in fn


def test_broken_books_are_listed_but_not_selectable(repo_root):
    fn = _block_at(_js(repo_root), "function wirePicker(")
    assert "disabled" in fn and "problem" in fn, (
        "a book whose folder is missing must show greyed-out with its reason, "
        "not vanish from the list")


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
    fn = _block_at(_js(repo_root), "function openEditor(id)")
    assert "F.text.value" in fn
    assert "innerHTML" not in fn, "annotation text is user-controlled"


def test_editor_replaces_the_ocr_pane_not_the_whole_page(repo_root):
    """The scan must stay on screen while you annotate against it.

    Regression: `body.editing .pg { display: none }` hid every page section, so
    opening the editor blanked both panes. The editor now takes over only the
    OCR column of the page it belongs to.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    # No rule may take the page sections out of the document: that blanks the
    # scans, which are the whole point of keeping the left column up.
    assert "body.editing .pg {" not in css and "body.editing .pg{" not in css, (
        "editing must not hide the page sections -- that blanks the scans too")
    assert "body.editing .pg:not(.editing)" not in css, (
        "hiding the other pages stops you reading the book while editing")
    assert "body.editing .ocr" in css, "the editor replaces the OCR columns"
    assert ".cols.editing > .ed" in css, "the editor shows while editing"

    fn = _block_at(_js(repo_root), "function mountEditor(id)")
    assert 'closest(".cols")' in fn, "the editor mounts into the block's own grid"
    assert "appendChild(ed)" in fn, "one editor node, moved -- not one per page"


def test_the_editor_keeps_a_usable_width(repo_root):
    """The editor is fixed-width form controls and cannot reflow.

    Regression from when it was a grid track: --scanw is a remembered drag
    clamping at 85%, and a wide saved split squeezed the editor to 143px --
    present, reported visible, unusable. It is out of the grid now, so --edminw
    sets its width outright, and the same value pads #app so the scans do not
    run underneath it.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index(".cols.editing > .ed")
    rule = css[i:css.index("}", i) + 1]
    assert "width: var(--edminw)" in rule, "the editor's width must not depend on --scanw"
    assert "--edminw:" in css, "--edminw must be defined"
    assert "body.editing #app" in css, (
        "a fixed editor is out of flow; #app needs padding or the scans "
        "scroll underneath it")


def test_the_hidden_ocr_pane_does_not_drive_the_scroll(repo_root):
    """No OCR column may sit in layout while the editor is open.

    Kept from a superseded design, because the failure is easy to reintroduce:
    the pane was once `visibility: hidden` to preserve the page height, which
    left an invisible 3151px column setting the scroll. The document offered
    2599px of travel against 43px of actual scan movement, so the wheel drove a
    pane nobody could see while the PDF barely moved. Out of layout, always.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index("body.editing .ocr")
    rule = css[i:css.index("}", i) + 1]
    assert "display: none" in rule, (
        "visibility:hidden keeps the column's height and it drives the scroll")


def test_opening_the_editor_lands_on_the_right_scan(repo_root):
    """Opening must show the scan of the block being edited.

    Hiding the OCR columns collapses the document -- 34521px to 11175px -- and
    the scroll offset survives that, so the content underneath it changes
    completely. Measured: opening kalikapurana-p1-013 from scrollY 1815 (deep
    in page 1's *text* column) landed on **page 4's scan**, because 1815px into
    a scans-only document is page 4. It drifts further the lower the block:
    p1-000 at scrollY 0 was fine, p3-004 was also a page off.

    Same class as the earlier collapse bug, and the same lesson: a preserved
    scroll offset means nothing once the layout under it changes. mountEditor()
    has to put the right scan back under the viewport itself.
    """
    fn = _block_at(_js(repo_root), "function mountEditor(id)")
    assert "scrollIntoView" in fn, (
        "mountEditor must bring the edited block's scan into view; the "
        "pre-collapse scroll offset points somewhere else entirely")


def test_every_scan_stays_readable_while_editing(repo_root):
    """The PDF column is a continuous reader across the whole book.

    With the editor open you must still be able to scroll from one page's
    scan into the next, to read ahead or check a following page without
    closing the editor. So the *scans* all stay; only the OCR columns (and
    their drag grips) leave, which is what stops the hidden text pane from
    driving the scroll.

    Superseded: an earlier pass hid every .pg except the one being edited, to
    stop the document scrolling past a sticky editor. That also made the book
    unreadable while annotating. The editor is pinned instead -- position:fixed
    -- so it no longer depends on its own .pg staying under the viewport.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert "body.editing .pg:not(.editing)" not in css, (
        "hiding the other pages stops you reading the book while editing")
    assert "body.editing .ocr" in css, "the OCR columns come out while editing"
    assert "body.editing .grip" in css, (
        "the scan/text drag grip is meaningless with no text column")

    js = _js(repo_root)
    fn = _block_at(js, "function mountEditor(id)")
    assert 'closest(".pg")' in fn, "mountEditor must mark the page being edited"
    close = _block_at(js, "function closeEditor()")
    assert ".pg.editing" in close, "closeEditor must unmark it"


def test_the_editor_is_pinned_while_open(repo_root):
    """Sticky was only ever as good as its containing block: once its own .pg
    scrolled past, the editor went with it. Scrolling the scans across pages
    means the editor must not be tied to any one .pg at all."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index(".cols.editing > .ed")
    rule = css[i:css.index("}", i) + 1]
    assert "position: fixed" in rule, (
        "a sticky editor scrolls away with its page; fixed stays put")


def test_the_scans_flow_normally_while_editing(repo_root):
    """The scan column must not trap the scroll inside one page.

    An earlier pass gave .scan its own scroll region, to reach the bottom of a
    scan taller than the viewport when the document was only one page tall.
    With the whole book's scans in one column that is backwards: a private
    scroller would stop the wheel ever reaching the next page. Normal flow, and
    the document scroll carries you through the book.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index("body.editing .scan")
    rule = css[i:css.index("}", i) + 1]
    assert "position: static" in rule, (
        "a sticky scan pins to its own page and cannot scroll into the next")
    assert "overflow-y: visible" in rule, (
        "a private scroller traps the wheel inside one page")


def test_current_page_ignores_hidden_pages(repo_root):
    """A hidden page is a zero-height box at the origin, so `top <= 47` is true
    for every one of them and the loop's last match wins. While editing, where
    all pages but one are display:none, any scroll reported the *last page in
    the book*: editing page 1 and scrolling 400px showed "13 / 13" in the nav
    box and highlighted page 13 in the rail."""
    fn = _block_at(_js(repo_root), "const current = ()")
    assert "r.height === 0" in fn, (
        "current() must skip pages that are not rendered")


def test_navigating_does_not_close_the_editor(repo_root):
    """Scrolling or jumping to another page is reading, not leaving.

    Superseded guard: when every page but the edited one was display:none, a
    jump elsewhere scrolled to an element with no box, so select(), go() and
    jumpToBlock() each closed the editor first. Every page is rendered now --
    the scans scroll under a pinned editor -- so closing on navigation would
    just throw away the form you are working in.
    """
    js = _js(repo_root)
    for fn_name in ("function select(id)", "function jumpToBlock(id)",
                    "function wireNav(n)"):
        fn = _block_at(js, fn_name)
        assert "closeEditor" not in fn, (
            f"{fn_name} must not close the editor -- navigation is reading now")


def test_close_buttons_are_wrapped_not_passed_by_reference(repo_root):
    """Assigned by reference these hand closeEditor a click event as its first
    argument. Harmless while it takes none, and a live bug the moment one is
    added -- which is exactly how `keepScroll` broke the scroll-back before."""
    js = _js(repo_root)
    for btn in ("edClose", "edBack"):
        assert f'getElementById("{btn}").onclick = () => closeEditor()' in js, (
            f"#{btn} must wrap closeEditor, not pass it by reference")


def test_closing_the_editor_unmounts_it(repo_root):
    """A stale .cols.editing would keep an OCR pane hidden after Esc."""
    fn = _block_at(_js(repo_root), "function closeEditor()")
    assert '.cols.editing' in fn, "closeEditor must clear the per-page editing flag"


def test_leaving_the_editor_keeps_the_block_selected(repo_root):
    """Back must return you to the block you were editing, still marked.

    Regression: closeEditor() set SEL = null and stripped every .sel, so
    "back to blocks" dropped you into an unmarked pane with no sign of where
    you had been -- and Enter-to-reopen, which reads SEL, silently could not
    work. The editor is sticky and the document keeps its full height while
    the OCR pane is hidden, so the page really can scroll during editing;
    the block is scrolled back only when it is off-screen, matching the
    counterpart-scroll rule in wire().
    """
    fn = _block_at(_js(repo_root), "function closeEditor()")
    assert "SEL = null" not in fn, (
        "closeEditor must keep the selection -- Back returns you to the block")
    assert 'classList.remove("sel")' not in fn, (
        "the .sel highlight must survive, or you cannot see where you were")
    assert "onScreen(" in fn, "scroll the block back only when it is off-screen"
    assert "scrollIntoView" in fn, "an off-screen block must be scrolled back"


def test_returning_uses_overlap_not_containment(repo_root):
    """inView() demands the whole element fit the viewport. The tallest blocks
    in the fixture are ~912px against a 900px window, so it is false for them
    however well placed they are -- closing would scroll every single time."""
    fn = _block_at(_js(repo_root), "function onScreen(el)")
    assert "r.bottom > 0 && r.top < innerHeight" in fn, (
        "onScreen must test overlap, so a block taller than the window counts")


def test_selecting_a_block_does_not_open_the_editor(repo_root):
    """Reading the book must not be interrupted by the editor.

    Regression: select() both highlighted a block and opened the editor, so
    every click in either pane threw you into the form. Opening is explicit
    now -- the hover Edit button, or Enter on a selection -- so select() must
    never *open* the editor or touch the form. It may still close one, which
    is how crossing onto another page leaves the editor behind.
    """
    sel = _block_at(_js(repo_root), "function select(id)")
    assert 'classList.add("editing")' not in sel, "select() must not open the editor"
    assert "F.text" not in sel, "select() must not touch the editor form"


def test_edit_button_is_the_click_path_into_the_editor(repo_root):
    src = _js(repo_root)
    assert "data-edit=" in src, "each block needs an Edit button carrying its id"
    fn = _block_at(src, "function wire()")
    assert "openEditor(el.dataset.edit)" in fn, "the Edit button must open the editor"
    assert "stopPropagation" in fn, (
        "the Edit button must not also fire the block's select handler")


def test_form_writing_shortcuts_require_an_open_editor(repo_root):
    """s and 1-5 save through the form fields, so with the editor closed they
    would persist whatever the form last held instead of the selection."""
    src = _js(repo_root)
    for key in ('e.key === "s"', '/^[1-5]$/.test(e.key)'):
        i = src.index(key)
        assert "editing()" in src[i:i + 120], f"{key} must be gated on editing()"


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


# --- inferred-value provenance (2026-09-01-persisted-prefills-design.md) ---
# These EXECUTE the real functions under node rather than grepping for them,
# so the vetting rules are actually exercised, not just asserted to exist.


def _node_env() -> dict:
    """Environment for a node subprocess whose stdout gets string-compared.

    node colourises non-string values -- `console.log(false)` prints
    `\\x1b[33mfalse\\x1b[39m` -- whenever FORCE_COLOR is set in the
    environment, which some terminals and CI runners do. Every assertion here
    compares against plain text, so the colour has to be off at the source
    rather than stripped from each result.
    """
    import os
    return {**os.environ, "FORCE_COLOR": "0", "NO_COLOR": "1"}


def _run_js(repo_root, snippet: str) -> str:
    """Evaluate a snippet against the real app.js helper definitions."""
    import subprocess
    src = _js(repo_root)
    # Pull the provenance helpers plus annotated(); they are pure and need no DOM.
    parts = [_block_at(src, "const GUESSABLE"), _block_at(src, "function confirmedOf"),
             _block_at(src, "function vetted"), _block_at(src, "function prefilledFields"),
             _block_at(src, "function assertedFields"),
             _block_at(src, "function unvettedCount"), _block_at(src, "function annotated")]
    prog = ("const ANN = {}, PRE = {};\n" + "\n".join(parts) + "\n" + snippet)
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True,
                       env=_node_env())
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_confirmation_alone_is_not_an_edit(repo_root):
    """R6: a record holding only `confirmed` must not light the pencil, or the
    rail counter regresses to counting machine output as human work (ad8ead5)."""
    out = _run_js(repo_root, """
      ANN['b1'] = { confirmed: ['unit_type', 'script'] };
      console.log(annotated(ANN['b1']));
    """)
    assert out == "false"


def test_confirming_vets_a_field_and_overriding_does_too(repo_root):
    out = _run_js(repo_root, """
      PRE['b1'] = { unit_type: 'reference', script: 'iast-latin', skip: false };
      ANN['b1'] = { confirmed: ['unit_type'], script: 'devanagari' };
      console.log([vetted('b1','unit_type'), vetted('b1','script'),
                   vetted('b1','skip')].join(','));
    """)
    # unit_type confirmed, script overridden -> both vetted; skip untouched.
    assert out == "true,true,false"


def test_unvetted_count_clears_when_every_guess_is_signed_off(repo_root):
    out = _run_js(repo_root, """
      PRE['b1'] = { unit_type: 'reference', script: 'iast-latin', skip: false };
      ANN['b1'] = { confirmed: ['unit_type'] };
      console.log(unvettedCount('b1'));
    """)
    assert out == "0"


def test_block_with_no_prefill_shows_no_marker(repo_root):
    out = _run_js(repo_root, """
      PRE['b1'] = {}; ANN['b1'] = { unit_type: 'mula' };
      console.log(prefilledFields('b1').length);
    """)
    assert out == "0"


def test_field_icons_are_wired_for_all_three_guessable_fields(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    for el in ("infType", "infScript", "infSkip"):
        assert el in html, f"{el} icon slot missing from the editor pane"
    # The skip icon must sit outside its <label>, or clicking it toggles skip.
    assert '<button type="button" class="infb" id="infSkip"' in html
    assert 'id="edSkip"> skip (exclude from site)</label>' in html


def test_confirming_sends_one_put_for_the_whole_list(repo_root):
    """Confirming three fields must not cost three round trips."""
    blk = _block_at(_js(repo_root), "  INF_BTN.forEach")
    assert "confirmed: next" in blk
    assert blk.count("saveField") == 1


def test_inferred_marker_does_not_reuse_the_low_confidence_colour(repo_root):
    """#b45309 means "low OCR confidence" in .conf.bad / .cmin. The inference
    marker must stay neutral, or two unrelated signals look identical."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    for rule in (".blk.inf::before", ".infb"):
        i = css.index(rule)
        block = css[i:css.index("}", i)]
        assert "#b45309" not in block, f"{rule} reuses the low-confidence amber"


def test_inferred_icon_carries_a_text_label(repo_root):
    """The glyph is an emoji; state must not rest on appearance alone."""
    js = _js(repo_root)
    blk = _block_at(js, "function paintInfIcons")
    assert "aria-label" in blk and "el.title" in blk


# --- icon system (2026-09-01-icon-and-colour-system-design.md) ---

def test_no_ad_hoc_glyphs_at_use_sites(repo_root):
    """R5: icons come from --icon-* tokens, never a literal glyph inline.

    Guards the erosion this system exists to stop -- one stray ✎ or emoji in a
    template literal and the vocabulary is back to being ad hoc.
    """
    banned = "✎⚠↓◆◇🧠✨⚙"
    for name in ("app.js", "app.css"):
        src = (repo_root / "ocrapp" / "static" / name).read_text(encoding="utf-8")
        for line in src.splitlines():
            code = line.split("//")[0] if name == "app.js" else line
            if "/*" in code or "*" == code.strip()[:1]:
                continue          # comments may name a glyph in prose
            hit = [g for g in banned if g in code]
            assert not hit, f"{name}: ad-hoc glyph {hit} in: {line.strip()[:70]}"


def test_icon_tokens_are_defined_for_every_use(repo_root):
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    import re
    # [a-z-]+ not [a-z]+: token names mirror Lucide filenames, which are
    # hyphenated (triangle-alert, arrow-down). A too-narrow class silently
    # skips exactly the tokens most likely to be mistyped.
    used = set(re.findall(r"var\((--icon-[a-z-]+)\)", css))
    defined = set(re.findall(r"^\s*(--icon-[a-z-]+):", css, re.M))
    assert used <= defined, f"undefined icon tokens: {used - defined}"
    assert used, "no icon tokens in use"
    assert any("-" in t.removeprefix("--icon-") for t in defined), \
        "expected at least one hyphenated Lucide name; regex may be too narrow"


def test_icons_inherit_colour_via_mask(repo_root):
    """R3: mask + currentColor, never background-image -- otherwise an icon
    cannot serve the teal, green and amber states from one definition."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index(".ico {")
    block = css[i:css.index("}", i)]
    assert "background-color: currentColor" in block
    assert "mask-repeat" in block


def test_ordinary_block_carries_no_middle_pane_marker(repo_root):
    """Every block gets a `script` and a `skip:false` prefill, so keying the
    marker on "has any prefill" flags 100% of blocks and signals nothing.
    Only asserted guesses -- skip:true and unit_type -- earn a marker."""
    out = _run_js(repo_root, """
      PRE['plain'] = { script: 'devanagari', skip: false };
      PRE['header'] = { script: 'iast-latin', skip: true };
      PRE['refs'] = { unit_type: 'reference', script: 'iast-latin', skip: false };
      console.log([assertedFields('plain').length,
                   assertedFields('header').length,
                   assertedFields('refs').length].join(','));
    """)
    assert out == "0,1,1"


def test_marker_clears_once_the_asserted_guess_is_vetted(repo_root):
    out = _run_js(repo_root, """
      PRE['h'] = { script: 'iast-latin', skip: true };
      console.log(unvettedCount('h'));
      ANN['h'] = { confirmed: ['skip'] };
      console.log(unvettedCount('h'));
    """)
    assert out.split() == ["1", "0"]


def test_linked_ids_reads_footnote_chips_off_the_selected_block(repo_root):
    """Selecting a block must highlight its footnote counterparts. The link
    index is the rendered .fnl chips, so this checks linkedIds() reads them
    and ignores the unlinked .fnx spans (a marker with no note found)."""
    import subprocess
    src = _js(repo_root)
    prog = """
      const CSS = { escape: s => s };
      const chips = { 'p1-003': [{ dataset: { fn: 'p1-018' } },
                                 { dataset: { fn: 'p1-019' } }],
                      'p1-018': [{ dataset: { fn: 'p1-003' } }],
                      'p1-042': [] };
      const document = { querySelector: s => {
        const id = s.match(/"(.*)"/)[1];
        return chips[id] ? { querySelectorAll: sel => {
          if (sel !== '.fnl') throw new Error('linkedIds must read .fnl chips, got ' + sel);
          return chips[id]; } } : null; } };
    """ + _block_at(src, "function linkedIds") + """
      console.log(linkedIds('p1-003').join(','));
      console.log(linkedIds('p1-018').join(','));
      console.log(linkedIds('p1-042').length, linkedIds('nosuch').length);
    """
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True,
                       env=_node_env())
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["p1-018,p1-019", "p1-003", "0", "0"]


def test_link_highlight_is_cleared_on_every_select_and_close(repo_root):
    """A stale .lnk ring left over from the previous selection points at the
    wrong footnote, which is worse than no highlight at all."""
    src = _js(repo_root)
    for fn in ("function select(", "function closeEditor("):
        assert '.lnk").forEach(e => e.classList.remove("lnk", "flash")' in _block_at(src, fn), (
            f"{fn} must clear the previous link highlight *and* its flash class; "
            "a leftover .flash blocks the animation from replaying")


def test_flash_is_retriggered_by_a_forced_reflow(repo_root):
    """A CSS animation replays only if the class comes off, the style is
    recomputed, and it goes back on. Without the offsetWidth read the browser
    coalesces both class changes into one frame and nothing animates."""
    sel = _block_at(_js(repo_root), "function select(")
    i, j = sel.index('remove("flash")'), sel.index('add("flash")')
    assert "offsetWidth" in sel[i:j], (
        "select() must force a reflow between removing and re-adding .flash")


def test_flash_respects_reduced_motion(repo_root):
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    i = css.index("prefers-reduced-motion")
    assert ".flash { animation: none" in css[i:i + 200], (
        "the link flash must be disabled under prefers-reduced-motion")


def _css(repo_root) -> str:
    return (repo_root / "ocrapp" / "static" / "app.css").read_text(
        encoding="utf-8")


def test_rail_toggle_is_a_real_button_outside_the_rail(repo_root):
    """The toggle collapses the rail to 0 and is the only way back, so it must
    not live inside nav#rail -- it would collapse with it and strand the user.
    """
    html = _html(repo_root)
    i, j = html.index('id="railTog"'), html.index('<nav id="rail"')
    assert i < j, "the toggle must be declared outside (before) nav#rail"
    assert "<button" in html[html.rindex("<", 0, i):i + 20], (
        "the toggle must be a <button>, so it is keyboard-focusable")
    assert 'aria-expanded' in html[i:i + 220], (
        "a disclosure control needs aria-expanded for screen readers")


def test_rail_width_drives_both_its_consumers(repo_root):
    """--railw sets the rail's width *and* #app's left padding. Zeroing only one
    is the --edw bug B7 documents: the column stays reserved and the content
    runs underneath a pane that looks gone.
    """
    css = _css(repo_root)
    assert "--railw:" in css, "--railw must be declared on :root"
    # Skip the @media block: it overrides both rules with display:none /
    # padding-left:0, and matching there would test the override, not the rule.
    body = css[css.index("/* ── page rail"):]
    rail = body[body.index(".rail {"):][:220]
    assert "width: var(--railw)" in rail, ".rail width must come from --railw"
    app = css[css.rindex("#app {"):][:160]
    assert "padding-left: var(--railw)" in app, (
        "#app padding-left must come from --railw, or a collapsed rail leaves "
        "a dead strip the content runs underneath")


def test_collapsing_the_rail_does_not_reset_a_dragged_width(repo_root):
    """Hiding writes the flag but must leave localStorage.railw alone, so
    showing again returns the width you dragged to, not the 164px default.
    """
    fn = _block_at(_js(repo_root), "function setRailHidden(")
    assert "localStorage.railw" in fn and "localStorage.railw =" not in fn, (
        "setRailHidden must read the remembered width, never overwrite it")


def test_rail_drag_cannot_collapse_the_rail(repo_root):
    """Drag and collapse stay separate: a 120px floor means the grip can never
    be dragged somewhere it cannot be grabbed back from.
    """
    fn = _block_at(_js(repo_root), "function setRail(")
    assert "Math.max(120" in fn, "setRail must floor the rail at 120px"


def test_rail_width_is_restored_before_the_hidden_flag(repo_root):
    """setRailHidden(false) reads localStorage.railw to decide what to reopen
    to, so restoring the flag first reopens at the default and drops the drag.
    """
    fn = _block_at(_js(repo_root), "function wirePanes(")
    # rindex for the call: setRailHidden also appears in the onclick handler
    # above it, which is a binding, not the restore.
    assert fn.index("setRail(+localStorage.railw)") < fn.rindex("setRailHidden("), (
        "wirePanes must apply the remembered width before the hidden flag")


def test_narrow_screens_hide_the_rail_toggle(repo_root):
    """Below 900px the rail is display:none, so a floating button that reopens
    an unreachable pane would just cover the text.
    """
    css = _css(repo_root)
    # Slice to the media query's own closing brace rather than a fixed window,
    # which silently truncates as the block grows.
    start = css.index("@media (max-width: 900px)")
    block = css[start:css.index("\n/*", start)]
    assert ".railtog { display: none" in block, (
        "the rail toggle must be hidden alongside the rail under 900px")
    # !important is load-bearing: wirePanes() writes --railw inline on :root,
    # which outranks any stylesheet rule, so neither re-declaring padding-left
    # nor zeroing --railw in this block is enough on its own. Without it a
    # 164px gutter survives where the hidden rail used to be.
    assert "padding-left: 0 !important" in block, (
        "the narrow layout must force #app's padding to 0; an inline --railw "
        "from wirePanes() beats a plain rule here")


def test_editor_self_hosts_the_devanagari_face(repo_root):
    """app.css once asked for 'Noto Serif' -- a family nothing here loads -- so
    Devanagari fell through to whatever face the OS happened to substitute
    (ITF Devanagari on macOS, tofu elsewhere). The corpus font must be declared
    in the stylesheet that uses it; site.css's @font-face does not reach the
    editor, which loads app.css alone.
    """
    css = _css(repo_root)
    assert "@font-face" in css, "the editor must self-host its own face"
    assert "'Noto Serif'," not in css, (
        "'Noto Serif' is not self-hosted anywhere; asking for it silently "
        "falls back per-machine. Use 'Noto Serif Devanagari'.")
    for weight in ("Regular", "SemiBold"):
        assert f"NotoSerifDevanagari-{weight}.woff2" in css, (
            f"app.css must declare the {weight} face it uses")


def test_correction_textarea_uses_the_devanagari_face(repo_root):
    """The textarea is the one place Devanagari is actually typed, so it is the
    field that must not fall back."""
    css = _css(repo_root)
    ta = css[css.index(".edf textarea"):][:260]
    assert "'Noto Serif Devanagari'" in ta, (
        "the correction textarea must use the self-hosted corpus face")


def test_link_list_markup_exists(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="edLinks"' in html
    assert 'id="edLinkAdd"' in html


def test_link_row_never_interpolates_the_pasted_id(repo_root):
    """A block id is user-controlled: it arrives by paste.

    Every other field in this editor assigns via .value/.textContent for the
    same reason; a row built with innerHTML would be the one hole.
    """
    body = _block_at(_js(repo_root), "function addLinkRow")
    assert "innerHTML" not in body, "build the row with createElement, not innerHTML"


def test_number_is_rendered_not_typed(repo_root):
    """N comes from the pasted note, never from the human."""
    body = _block_at(_js(repo_root), "function addLinkRow")
    assert "edlink-n" in body
    assert 'createElement("span")' in body, "the number is a label, not an input"


def test_removing_a_link_strips_only_that_rows_token(repo_root):
    """Two links can legitimately share the same N (apply_links appends one
    ref per link with no dedup), so removal must target the token belonging
    to THIS row -- the k-th "[^n]" for the k-th same-numbered row -- not just
    the first match. Getting this wrong desyncs the marker count from the
    refs list, and _with_markers() responds by blanking every marker in the
    block, correct ones included.
    """
    import subprocess
    src = _js(repo_root)
    prog = _block_at(src, "function stripNthToken") + """
      const cases = [
        // two [^3]s, remove the second row (occurrence 1) -> second token gone
        [stripNthToken("a[^3]b[^3]c", "3", 1), "a[^3]bc"],
        // two [^3]s, remove the first row (occurrence 0) -> first token gone
        [stripNthToken("a[^3]b[^3]c", "3", 0), "ab[^3]c"],
        // token already hand-deleted: no match at that occurrence -> unchanged
        [stripNthToken("ab[^3]c", "3", 1), "ab[^3]c"],
        // mixed numbers: stripping [^3] must not touch [^12] (substring guard)
        [stripNthToken("a[^3]b[^12]c", "3", 0), "ab[^12]c"],
      ];
      for (const [got, want] of cases) console.log(got === want ? "ok" : "FAIL:" + got);
    """
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True,
                       env=_node_env())
    assert r.returncode == 0, r.stderr
    lines = r.stdout.split("\n")
    lines = [l for l in lines if l.strip()]
    assert lines == ["ok"] * 4, lines


def test_flagged_checkbox_exists(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="edFlagged"' in html


def test_flagged_stays_out_of_the_machine_attention_rule(repo_root):
    """`needsWork()` is machine-found problems only, by design.

    A human's own follow-up entering that rule would put personal todos in the
    same n/N cursor as OCR defects, which is the distinction this flag exists
    to preserve.
    """
    assert "flagged" not in _block_at(_js(repo_root), "function needsWork")


def test_resolve_link_defaults_flagged_true(repo_root):
    """A newly-linked marker lands at the end of the text, not yet in place.

    resolveLink() must default `flagged` to true so the human sees a
    follow-up reminder to drag the token into position -- but it must stay a
    plain, clearable toggle, not a second machine flag.
    """
    body = _block_at(_js(repo_root), "function resolveLink(row)")
    assert "flagged" in body
    assert "F.flagged.checked = true" in body
    assert "saveField({ flagged: true })" in body


# --- Task 4: two-row header with the scoreboard ------------------------------

def test_header_is_two_rows(repo_root):
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="score"' in html, "row 2 (the scoreboard) is missing"
    assert 'id="menu"' in html, "the overflow menu is missing"


def test_view_toggles_moved_into_the_menu(repo_root):
    """Set-once-per-session preferences do not earn permanent header pixels."""
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    menu = html[html.index('id="menu"'):]
    menu = menu[:menu.index("</div>", menu.index("</div>") + 1) + 6]
    for control in ("tgBoxes", "tgLabels", "tgLowconf"):
        assert control in menu, f"{control} should live in the overflow menu"


def test_scoreboard_counts_are_clickable_filters(repo_root):
    """The count and the filter are one control, not two halves.

    Before this, the rail filtered without counting and the header counted
    without filtering.
    """
    js = _js(repo_root)
    assert "SCORE_FILTER" in js
    assert "paintScore" in js


def test_cleared_categories_stay_visible(repo_root):
    """A category that vanishes at zero destroys the evidence of progress."""
    js = _js(repo_root)
    block = _block_at(js, "function paintScore")
    assert "zero" in block, "a cleared count needs a done-state class, not removal"


def test_threshold_popover_ids_survive_the_move_into_the_menu(repo_root):
    """The ⚙ popover's four ids are wired by wireThresholds() and the legend
    painter; moving them into #menu must not drop or rename any of them, or
    per-book confidence cutoffs (config.py, test_config.py) silently break."""
    html = (repo_root / "ocrapp" / "static" / "index.html").read_text(encoding="utf-8")
    # #menu is the last thing in .bar; id="railTog" is the next id in the
    # document, so slicing up to it reliably bounds the whole menu element.
    menu = html[html.index('id="menu"'):html.index('id="railTog"')]
    for control in ("thrAvg", "thrMin", "thrSave", "legend"):
        assert control in menu, f"{control} must survive the move into #menu"


def test_editor_is_not_a_fourth_pane(repo_root):
    """The editor is a state of the right pane, not a pane competing for width.

    Removing --edw also removes the layout bugs it caused: the 8px floor, the
    reopen-a-collapsed-rail special case, and the fixed-position overlay.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert "--edw" not in css, "--edw should be gone with the editor pane"
    assert ".edgrip" not in css, "the editor's drag handle has nothing left to drag"


def test_moving_while_editing_keeps_the_editor_open(repo_root):
    """j/k during an edit is the cheap half of batch editing: one keystroke
    per block through a repetitive sweep."""
    js = _js(repo_root)
    block = _block_at(js, "function move(")
    assert "closeEditor" not in block, "moving must not drop you out of the editor"


# --- Task 6: blocks show OCR and correction together ------------------------

def test_an_edited_block_shows_both_versions(repo_root):
    """The block list is the verification surface: the correction is visible
    in place, against the scan, without changing views. This is why the design
    has no reading tab."""
    js = _js(repo_root)
    assert "bd-ocr" in js and "bd-fix" in js


def test_ocr_is_muted_not_struck_through(repo_root):
    """Devanagari carries matras above and below the baseline; a line through
    the middle is genuinely hard to read."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    ocr_rule = re.search(r"\.bd-ocr\s*\{[^}]*\}", css)
    assert ocr_rule, ".bd-ocr needs a rule"
    assert "line-through" not in ocr_rule.group(0)


def test_paint_block_does_not_clobber_the_ocr_original(repo_root):
    """paintBlock() used to overwrite the sole `.bd` with the correction,
    destroying the original -- that destructive write is exactly what this
    task removes. It must fill/update `.bd-fix` and leave `.bd-ocr` alone."""
    fn = _block_at(_js(repo_root), "function paintBlock(id)")
    assert ".bd-fix" in fn
    assert 'querySelector(".bd").textContent = a.human_edited_content' not in fn


def test_ocr_text_of_is_pinned_to_the_ocr_half(repo_root):
    """With two `.bd` elements once a correction exists, a generic
    `.blk .bd` lookup returns whichever is first in the DOM -- if that is
    ever the correction, the editor's placeholder silently shows the fix as
    if it were the OCR original. ocrTextOf() must select `.bd-ocr` explicitly."""
    fn = _block_at(_js(repo_root), "function ocrTextOf(id)")
    assert ".bd-ocr" in fn


def test_paint_block_renders_a_first_time_correction_live(repo_root):
    """Round-1 review finding: blockContent() only builds the .bd-ocr/.bd-fix
    pair from ANN at initial page load; paintBlock() ran on every save but
    could only *patch* an already-existing .bd-fix. A block with no prior
    correction therefore had no .bd-fix in the DOM, so saveField()'s first
    edit was written to annotations.json but never appeared until a manual
    reload -- exactly the bug the block-list-as-verification-surface design
    exists to prevent.

    This drives the real blockContent()/paintBlock() against a minimal fake
    DOM (no jsdom in this repo) through three real transitions: no-fix ->
    first fix, fix -> edited fix, fix -> cleared back to no-fix. A source
    grep cannot see any of this; it has to actually run.
    """
    import subprocess
    src = _js(repo_root)
    parts = [_block_at(src, "function esc"), _block_at(src, "function renderTable"),
             _block_at(src, "function blockContent"),
             _block_at(src, "function annotated"),
             _block_at(src, "const GUESSABLE"), _block_at(src, "function confirmedOf"),
             _block_at(src, "function vetted"), _block_at(src, "function prefilledFields"),
             _block_at(src, "function assertedFields"),
             _block_at(src, "function unvettedCount"),
             _block_at(src, "function view"),
             _block_at(src, "function paintBlock")]
    prog = """
      // A minimal fake DOM: just enough of Element/Template for paintBlock()
      // to run its real regeneration path (querySelectorAll, classList,
      // <template> parsing, before(), remove()) against plain objects.
      class Fake {
        constructor(tag) { this.tag = tag; this.className = ''; this.children = []; }
        get classList() {
          const self = this;
          return { toggle(name, on) {
            const set = new Set(self.className.split(' ').filter(Boolean));
            on ? set.add(name) : set.delete(name);
            self.className = [...set].join(' ');
          } };
        }
        matches(sel) {
          return sel.split(',').map(s => s.trim()).some(s =>
            s.startsWith('.') && this.className.split(' ').includes(s.slice(1)));
        }
        querySelectorAll(sel) {
          const out = [];
          const walk = n => n.children.forEach(c => { if (c.matches(sel)) out.push(c); walk(c); });
          walk(this);
          return out;
        }
        before(...nodes) {
          const p = this.parent, i = p.children.indexOf(this);
          p.children.splice(i, 0, ...nodes);
          nodes.forEach(n => n.parent = p);
        }
        remove() {
          const p = this.parent;
          p.children.splice(p.children.indexOf(this), 1);
        }
        set innerHTML(html) {
          // blockContent()'s text branch only ever emits <div class='...'>text</div>
          // pairs; that is the only shape this fake template parser needs to cover.
          this.children = [...html.matchAll(/<div class='([^']*)'[^>]*>([\\s\\S]*?)<\\/div>/g)]
            .map(m => { const d = new Fake('div'); d.className = m[1]; d.text = m[2]; return d; });
          this.children.forEach(c => c.parent = this);
        }
        get content() { return this; }
        get childNodes() { return this.children; }
      }
      const document = { createElement: tag => new Fake(tag),
        querySelectorAll: sel => ROOT.querySelectorAll(sel) };
      const CSS = { escape: s => s };
      const q = (s, r = document) => r.querySelectorAll(s);

      const ANN = {}, PRE = {}, SCORES = {};
      let SLUG = null;
      const ROOT = new Fake('root');
      function mkBlock(id) {
        const blk = new Fake('div'); blk.className = 'blk'; blk.dataset = { id };
        blk.matches = sel => sel.split(',').map(s => s.trim()).some(s =>
          s === `.blk[data-id="${id}"]` || (s.startsWith('.') && blk.className.split(' ').includes(s.slice(1))));
        blk.parent = ROOT; ROOT.children.push(blk);
        return blk;
      }
      const serialize = blk => blk.querySelectorAll('.bd, .bd-ocr, .bd-fix')
        .map(n => n.className + ':' + n.text).join('|');
    """ + "\n".join(parts) + """
      const b = { id: 'x1', type: 'text', ocr_content: 'raw ocr' };
      SCORES['x1'] = b;
      SLUG = 'book';
      const blk = mkBlock('x1');
      blk.innerHTML = blockContent(b, SLUG);   // page-load render, no correction yet

      console.log('before:', serialize(blk));
      ANN['x1'] = { human_edited_content: 'fixed text' };
      paintBlock('x1');
      console.log('first-edit:', serialize(blk));

      ANN['x1'] = { human_edited_content: 'fixed text v2' };
      paintBlock('x1');
      console.log('re-edit:', serialize(blk));

      ANN['x1'] = { human_edited_content: null };
      paintBlock('x1');
      console.log('cleared:', serialize(blk));
    """
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True,
                       env=_node_env())
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    assert lines[0] == "before: bd:raw ocr"
    assert lines[1] == "first-edit: bd bd-ocr:raw ocr|bd bd-fix:fixed text", (
        "a first-time correction must render .bd-fix immediately, not wait for reload"
    )
    assert lines[2] == "re-edit: bd bd-ocr:raw ocr|bd bd-fix:fixed text v2"
    assert lines[3] == "cleared: bd:raw ocr", (
        "clearing a correction back to nothing must remove the stale .bd-fix"
    )


# --- Task 7: the rail lists issues, not pages --------------------------------

def test_rail_filter_chips_moved_to_the_scoreboard(repo_root):
    """The chips filtered without counting; the header counted without
    filtering. They were one control split in half."""
    html = _html(repo_root)
    rail = html[html.index('id="rail"'):html.index("</nav>", html.index('id="rail"'))]
    assert 'class="rf' not in rail, "the rail's own filter chips should be gone"


def test_an_issue_row_jumps_to_its_own_block(repo_root):
    """Not to the page's first match -- a page with four orphans was four
    visits under railJump()."""
    js = _js(repo_root)
    assert "paintIssueRows" in js
    block = _block_at(js, "function paintIssueRows")
    assert "data-id" in block, "a row must carry its own block id"


def test_rail_is_wide_enough_for_a_preview(repo_root):
    """A preview at 164px is about fifteen characters."""
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    m = re.search(r"--railw:\s*(\d+)px", css)
    assert m and int(m.group(1)) >= 280


def test_issue_rows_derive_client_side_from_scores(repo_root):
    """The book already fetched every page into SCORES/ANN (main() ~line 1285);
    fetching /api/books/{slug}/issues here would be a second source of truth
    that can disagree with the frontend's own predicates -- the endpoint
    applies the manual-link overlay server-side while the rail has fnCounts().
    """
    js = _js(repo_root)
    assert "/issues" not in js, "issue rows must be derived client-side from SCORES, not fetched"
    fn = _block_at(js, "function issueRows(")
    for helper in ("isLow(b)", "fnCounts(b)", "annotated(ANN[b.id])"):
        assert helper in fn, f"issueRows must reuse {helper}, not restate it"


def test_issue_row_click_jumps_without_the_row_handler(repo_root):
    """Clicking an issue row must resolve straight to its own block id -- it
    must not fall through to the page-row handler (`.rr`), which would land on
    the page top instead of the block."""
    fn = _block_at(_js(repo_root), "function buildRail(n, go)")
    assert 'closest(".ir")' in fn, "buildRail must handle issue-row clicks"
    assert fn.index('closest(".ir")') < fn.index('closest(".rr")'), (
        "issue-row clicks must be handled before the page-row (.rr) branch"
    )


def test_attn_button_removed_in_favour_of_the_scoreboard(repo_root):
    """The book-wide attention counter is now redundant with the scoreboard's
    `unreviewed`/per-kind counts (Task 4); only the n/N keyboard jump survives."""
    html = _html(repo_root)
    assert 'id="attnCount"' not in html, "the standalone attention button should be gone"
    js = _js(repo_root)
    assert "paintAttn" not in js, "paintAttn() painted the now-removed button"
    assert "function workIds()" in js, "the n/N jump must still walk workIds()"
    assert "function moveWork(" in js, "the n/N jump must still exist"


def test_edited_scoreboard_filter_selects_edited_rows_not_needs_work(repo_root):
    """Override: `edited` (a human touched this block) and `attn`/needsWork()
    ("still outstanding") are different sets. The old bridge mapped
    edited -> attn, which is wrong -- a block can be edited and still need
    work, or edited and fine. wireScore() must not contain that mapping."""
    js = _js(repo_root)
    fn = _block_at(js, "function wireScore(")
    assert "RAIL_FILTER" not in fn, "the old rail-filter-vocabulary bridge must be gone"
    assert 'edited: "attn"' not in js and "edited: 'attn'" not in js


def test_score_filter_selects_matching_issue_rows(repo_root):
    """Each of the four scoreboard kinds selects its own issue rows directly,
    replacing the SCORE_FILTER -> RAIL_FILTER vocabulary bridge: wireScore
    sets SCORE_FILTER and repaints through paintRail(), which must itself
    branch straight to issueRows()/paintIssueRows() -- not through a second
    filter vocabulary."""
    js = _js(repo_root)
    assert "SCORE_FILTER" in _block_at(js, "function wireScore(")
    rail = _block_at(js, "function paintRail(")
    assert "issueRows(SCORE_FILTER)" in rail or "issueRows(SCORE_FILTER" in rail
    assert "paintIssueRows(" in rail


def test_compute_totals_reflects_an_edit_made_after_load(repo_root):
    """Blocking finding from the whole-branch review: TOTALS was fetched once
    from /summary in main() and never recomputed, so the header scoreboard
    went stale the instant saveField()/saveReviewed() changed what `edited`
    or `unreviewed` count -- while the rail, which derives its rows from
    SCORES/ANN on every repaint, updated live. This drives the real
    computeTotals() (pure over SCORES/ANN/RAIL_N, no DOM needed) through an
    edit added after the initial load and asserts the `edited` total actually
    moves, not just that the function exists."""
    src = _js(repo_root)
    parts = [_block_at(src, "function isLow"), _block_at(src, "function fnCounts"),
              _block_at(src, "function annotated"),
              _block_at(src, "function reviewKey"), _block_at(src, "function isReviewed"),
              _block_at(src, "function computeTotals")]
    prog = ("let RAIL_N = 2;\n"
            "let LOWCONF = 0.85, LOWCONF_MIN = 0.60;\n"
            "const SCORES = {\n"
            "  b1: { id: 'b1', page: 1, confidence: 0.99 },\n"
            "  b2: { id: 'b2', page: 1, confidence: 0.99 },\n"
            "  b3: { id: 'b3', page: 2, confidence: 0.99 },\n"
            "};\n"
            "const ANN = { 'page:1': { reviewed: true } };\n"
            + "\n".join(parts) + "\n"
            "console.log('before', JSON.stringify(computeTotals()));\n"
            "ANN['b1'] = { human_edited_content: 'a fix' };\n"
            "console.log('after', JSON.stringify(computeTotals()));\n")
    import subprocess
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True,
                       env=_node_env())
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    before = json.loads(lines[0].split(" ", 1)[1])
    after = json.loads(lines[1].split(" ", 1)[1])
    assert before["edited"] == 0, before
    assert after["edited"] == 1, after
    assert before["total"] == 3 and after["total"] == 3
    assert before["unreviewed"] == 1 and after["unreviewed"] == 1, (
        "page 1 was already stamped reviewed; page 2 was not and neither edit "
        "touched review state"
    )


def test_every_mutation_path_repaints_the_scoreboard(repo_root):
    """The companion to the test above, and the half it cannot cover.

    That one drives computeTotals() directly in node, so it proves the
    function is right -- but it never touches saveField(), which means
    deleting the recompute *call* leaves it passing. Verified: reverting the
    saveField call site alone kept the whole suite green. Function correct,
    never called is precisely the shape of the bug this pair exists to stop,
    so the wiring needs its own guard.

    Source-level rather than behavioural on purpose: reaching saveField()
    means a fetch, a DOM and an await, which is a large fake-harness for a
    fact a substring settles. The cost is that renaming computeTotals()
    silently voids this -- hence asserting the name exists first, so a rename
    fails loudly here instead of passing vacuously.

    COUNTS the pairing rather than checking mere presence. Both savers repaint
    twice -- once optimistically, once from the server's response, which is the
    truth about what was stored -- so `computeTotals() in body` is satisfied by
    either one alone and would miss a half-reverted wiring. The invariant that
    actually holds is that every paintRail() in a save path has a scoreboard
    recompute beside it: the rail and the scoreboard read the same data, and
    the whole bug was one updating without the other.
    """
    src = _js(repo_root)
    assert "function computeTotals(" in src, (
        "computeTotals() was renamed or removed; the assertions below match on "
        "its name and would silently pass against nothing")
    for fn in ("function saveField", "async function saveReviewed",
               "function saveReviewed"):
        try:
            body = _block_at(src, fn)
        except ValueError:
            continue
        rails, totals = body.count("paintRail()"), body.count("computeTotals()")
        assert rails and totals >= rails, (
            f"{fn} repaints the rail {rails}x but recomputes the scoreboard "
            f"{totals}x. Both read the same data, so a rail repaint without a "
            "scoreboard recompute is the stale-header bug: the rail updates "
            "live while the count sits at its load-time value.")
        assert "paintScore" in body, (
            f"{fn} recomputes TOTALS but never repaints the scoreboard with it")
