"""The "needs attention" rule, and the guards that keep its copies in sync.

The bug this file exists for: "dim clean" dimmed
`kalikapurana-p1-011` -- a block whose footnote 5 has no marker citing it --
because the filter tested the confidence flag alone. The block scores 0.90 avg /
0.74 min, so it passes both cutoffs and read as "clean" while its own badge said
"no marker" and its rail row counted it under `refs`. Two problem signals
existed, and the filter knew about one.

There is no browser in CI, so this splits into two halves:

* the *rule* is checked against the committed fixture by mirroring it in Python
  (`_needs_work`), which pins the block counts the UI has to agree with;
* the *wiring* is checked statically -- that app.js has exactly one definition of
  the rule and that every consumer routes through it, since a second copy is how
  the original bug arrived.
"""
from __future__ import annotations
import json
import re

OCR_DIR = "books/kalikapurana"

# The cutoffs in books.yaml, mirrored: isLow() reads them from the served page.
LOWCONF_AVG = 0.85
LOWCONF_MIN = 0.60


def _js(repo_root) -> str:
    return (repo_root / "ocrapp" / "static" / "app.js").read_text(encoding="utf-8")


def _blocks(repo_root):
    """Every block of the committed registry, flattened, page number attached."""
    reg = json.loads(
        (repo_root / OCR_DIR / "blocks.json").read_text(encoding="utf-8"))
    out = []
    for page, body in reg["pages"].items():
        for b in body["blocks"]:
            out.append({**b, "page": int(page)})
    return out


def _is_low(b) -> bool:
    return ((b.get("confidence") is not None and b["confidence"] < LOWCONF_AVG)
            or (b.get("confidence_min") is not None
                and b["confidence_min"] < LOWCONF_MIN))


def _fn_broken(b) -> bool:
    """A footnote relation that never resolved, either direction."""
    orphan = any(not r.get("target") for r in b.get("footnote_refs", []))
    uncited = b.get("footnote_n") is not None and not b.get("footnote_markers")
    return orphan or uncited


def _needs_work(b) -> bool:
    """Python mirror of needsWork() in app.js."""
    return _is_low(b) or _fn_broken(b)


# ── the rule, against real data ────────────────────────────────────────────────

def test_the_reported_block_needs_attention_despite_a_passing_score(repo_root):
    """The regression, named. p1-011 is the block the old filter dimmed.

    It must come out as needing work *because of* its footnote, not its score --
    so this also asserts the score genuinely passes, or the test would still go
    green if the footnote signal were dropped again.
    """
    b = next(x for x in _blocks(repo_root) if x["id"] == "kalikapurana-p1-011")
    assert not _is_low(b), (
        "fixture drift: p1-011 must pass the confidence cutoffs, or it no "
        "longer exercises the footnote-only path"
    )
    assert b["footnote_n"] == 5 and b["footnote_markers"] == []
    assert _needs_work(b), "an uncited footnote is a reason to look at a block"


def test_attention_set_is_the_union_of_both_signals(repo_root):
    """Measured off the fixture: 33 low-confidence, 11 with a broken footnote
    relation, 1 with both -- so 43 blocks of 261 need attention.

    A confidence-only filter would find 33 and silently skip 10 blocks.
    """
    blocks = _blocks(repo_root)
    low = [b for b in blocks if _is_low(b)]
    fn = [b for b in blocks if _fn_broken(b)]
    both = [b for b in blocks if _is_low(b) and _fn_broken(b)]
    work = [b for b in blocks if _needs_work(b)]

    assert len(blocks) == 261
    assert (len(low), len(fn), len(both)) == (33, 11, 1)
    assert len(work) == 43
    assert len(work) > len(low), (
        "the union must be strictly larger than the confidence set, or this "
        "fixture cannot catch a filter that ignores footnotes"
    )


def test_every_page_with_a_problem_block_has_a_problem_page(repo_root):
    """needsAttn() is needsWork() aggregated, so the two must not disagree:
    a page holds a problem exactly when one of its blocks is one."""
    blocks = _blocks(repo_root)
    by_block = {b["page"] for b in blocks if _needs_work(b)}
    by_page = {
        p for p in {b["page"] for b in blocks}
        if any(_is_low(b) for b in blocks if b["page"] == p)
        or any(_fn_broken(b) for b in blocks if b["page"] == p)
    }
    assert by_block == by_page
    # 12 of 13 pages: only page 3 is clean. This is the density argument for the
    # n/N block cursor -- filtering the rail to "pages with problems" hides one
    # row of thirteen, so it cannot be how you find the 43 blocks.
    assert len(by_block) == 12
    assert by_page == {1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13}


# ── the wiring, statically ─────────────────────────────────────────────────────

def test_one_definition_of_the_attention_rule(repo_root):
    """The rule lives in needsWork(); nothing else may reassemble it.

    Grepping for the raw signals outside the three functions allowed to know
    them is what catches a fourth consumer quietly growing its own copy.
    """
    js = _js(repo_root)
    assert js.count("function needsWork(b)") == 1

    # Where the raw footnote fields are legitimately read.
    allowed = ("function fnCounts(b)", "function fnLinks(b)",
               "function paintFnPanel(id)", "function pageSection(data)")
    for m in re.finditer(r"footnote_refs|footnote_markers", js):
        fn = js.rfind("\nfunction ", 0, m.start())
        head = js[fn:js.index("(", fn) + 40] if fn != -1 else "<top level>"
        assert any(a in head for a in allowed), (
            f"raw footnote field read outside fnCounts(): near {head.strip()[:60]!r}"
        )


def test_dim_filter_uses_the_shared_rule_not_the_confidence_flag(repo_root):
    """The actual bug: dimming keyed on `data-low` / `.lowconf` treats a block
    with a dangling reference as clean."""
    fn = _block_at(_js(repo_root), "function applyDim()")
    assert "needsWork(" in fn, "dim clean must dim by needsWork()"
    assert "dataset.low" not in fn, (
        "dimming by the confidence flag is the bug: it hides blocks whose only "
        "problem is a broken footnote link"
    )
    assert 'classList.contains("lowconf")' not in fn


def test_dimming_is_defined_once_for_both_panes(repo_root):
    """Three copies of the dim loop existed and one of them was stale.

    Every copy must go through applyDim(), or fixing the rule in one place
    leaves the toggle and the threshold path disagreeing.
    """
    js = _js(repo_root)
    assert js.count("function applyDim()") == 1
    # No stray dim loop outside applyDim().
    for m in re.finditer(r'classList\.toggle\("dim"', js):
        fn = js.rfind("\nfunction ", 0, m.start())
        head = js[fn:js.index("(", fn) + 1] if fn != -1 else ""
        assert "applyDim" in head, "dim toggling belongs to applyDim() alone"


def test_work_cursor_skips_reviewed_pages(repo_root):
    """A rubber stamp means "I looked, it is fine" -- so n/N must honour it or
    the queue can never drain to zero."""
    fn = _block_at(_js(repo_root), "function workIds()")
    assert "needsWork(" in fn, "the cursor must use the shared rule"
    assert "isReviewed(" in fn, "the cursor must skip stamped pages"


def test_work_cursor_walks_reading_order(repo_root):
    """orderedIds() is DOM order, which pageSection() built by reading_order.
    Walking SCORES directly would land mid-page on a two-column spread."""
    fn = _block_at(_js(repo_root), "function workIds()")
    assert "orderedIds()" in fn


def test_book_counter_folded_into_the_scoreboard(repo_root):
    """The standalone book-wide attention counter (paintAttn/#attnCount) was
    redundant with the scoreboard's per-kind counts and is gone; only the n/N
    keyboard jump over workIds() survives it."""
    js = _js(repo_root)
    assert "paintAttn" not in js
    assert "function workIds()" in js
    assert "function moveWork(" in js


def test_scan_pane_shows_footnote_problems_too(repo_root):
    """The scan overlay knew only about confidence, so a dangling reference was
    invisible on the page image -- half the UI flagging half the problems."""
    fn = _block_at(_js(repo_root), "function pageSection(data)")
    # Both branches derive the marker; either helper counts, since workKind()
    # returns "" exactly when needsWork() is false.
    assert fn.count("workKind(b)") + fn.count("needsWork(b)") >= 2, (
        "both the .bx (scan) and .blk (text) branches must mark work blocks"
    )
    assert "w-${" in fn, "the kind class must reach both panes' markup"
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    assert ".bx.work" in css, "the scan overlay needs a work treatment"


def test_problem_kinds_share_one_vocabulary(repo_root):
    """workKind() and pageKind() must use the same three names, so a hue means
    the same thing in the text pane, the scan and the rail."""
    js = _js(repo_root)
    for fn_name in ("function workKind(b)", "function pageKind(s)"):
        fn = _block_at(js, fn_name)
        for kind in ("both", "low", "fn"):
            assert f'"{kind}"' in fn, f"{fn_name} must name {kind}"

    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    for sel in (".blk.w-fn", ".blk.w-both", ".bx.w-low", ".bx.w-fn",
                ".rr.k-low", ".rr.k-fn", ".rr.k-both"):
        assert sel in css, f"missing kind treatment: {sel}"


def test_both_kinds_bar_survives_hover(repo_root):
    """`.blk.hl` sets the `background` shorthand, which resets background-image.

    So the split red/amber bar may not be a background-image on .blk -- hovering
    would erase the amber half. It is a child element for exactly this reason.
    """
    css = (repo_root / "ocrapp" / "static" / "app.css").read_text(encoding="utf-8")
    rule = re.search(r"\.blk\.w-both\s*\{(.*?)\}", css, re.S).group(1)
    assert "background-image" not in rule, (
        ".blk.w-both must not use background-image: .blk.hl's `background` "
        "shorthand would wipe it on hover"
    )
    assert ".blk.w-both > .wbar" in css


def _block_at(src: str, needle: str) -> str:
    """Source from `needle` to its matching close brace. Same helper as
    test_editor_static.py -- duplicated rather than imported, since these two
    modules are independent guards and a shared helper would couple them."""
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
