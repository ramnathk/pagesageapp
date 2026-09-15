"""Static site generator: registry + annotations -> readable HTML.

Nothing here touches the OCR input or the annotation layer; the whole
`site/` tree is disposable and regenerated from those two.
"""
from __future__ import annotations
import html
import json
import re
import shutil
from pathlib import Path

from .annotations import prefill_of, load as load_annotations
from .config import load_books
from .footnotes import bracket_markers, marker_digits
from .manual_links import apply_links
from .summary import fn_counts

# Only these unit fields ever reach the public site. This is an allowlist, not
# a denylist: adding a field to the annotation record must not be able to leak
# it (notes, confidence, and bounding boxes are private by construction).
PUBLIC_FIELDS = ("human_edited_content", "unit_type", "language", "script")

# Joining is confined to running prose. Citations are full of internal hyphens
# ("Brahmāṇḍa-P."), and titles/tables/images are not continuations.
# NOTE: this is the OCR block *type* value ("text"/"title"/"table"/...),
# unrelated to the human_edited_content/ocr_content field-name rename below.
_JOINABLE = {"text"}


def reflow(registry, annotations) -> list[dict]:
    """Ordered renderable units for a whole book. Pure: no I/O, no HTML.

    Pages ascend; within a page Phase 1's `reading_order` already handles the
    two-column layout. Skipped blocks are dropped *before* hyphen joining --
    the running heads that sit between the two halves of a split word are
    auto-skipped, so this ordering is what makes the join reachable at all.
    """
    units: list[dict] = []
    for n in sorted(registry["pages"], key=int):
        page = registry["pages"][n]
        blocks = sorted(page["blocks"], key=lambda b: b["reading_order"])
        for b in blocks:
            a = annotations.get(b["id"], {})
            if a.get("skip"):
                continue
            text = a.get("human_edited_content") or b["parsed_content"]
            unit = {
                "id": b["id"],
                "page": b["page"],
                "type": b["type"],
                "reading_order": b["reading_order"],
                "text": text,
                "unit_type": a.get("unit_type"),
                "language": a.get("language"),
                "script": a.get("script") or b.get("script"),
                "footnote_refs": b.get("footnote_refs"),
                "footnote_n": b.get("footnote_n"),
                # Carried so the renderer can mark a note nothing points at.
                # Not sufficient on its own -- see _uncited_ids().
                "footnote_markers": b.get("footnote_markers"),
            }
            if _join_into(units, unit):
                continue
            units.append(unit)
    return units


def _join_into(units, unit) -> bool:
    """Fold `unit` into the last prose unit if a hyphenated word spans them.

    The target is the last *prose* unit, not simply the previous one: on the
    real page 1 the hyphenated block is followed by three `references` blocks
    (footnotes print below the body), so "previous unit" is a footnote and the
    join never fires. Verified against the fixture -- page 1's "...produced the
    purāṇa-" must reach page 2's "saṃhitā out of the materials...".

    Both sides must be prose, and the halves must sit on different pages --
    within a page a line break is already inside a single block.
    """
    if unit["type"] not in _JOINABLE:
        return False
    prev = next((u for u in reversed(units) if u["type"] in _JOINABLE), None)
    if prev is None or prev["page"] == unit["page"]:
        return False
    if not prev["text"].rstrip().endswith("-"):
        return False
    prev["text"] = prev["text"].rstrip()[:-1] + unit["text"].lstrip()
    # Concatenation shifts every offset in the folded-in half, so its markers
    # are dropped rather than pointed at the wrong character. Joins only fire on
    # prose ending in "-", where a marker never sits.
    unit["footnote_refs"] = None
    return True


def _lang_attr(unit) -> str:
    """lang= so screen readers and font fallback behave.

    script is detected; language is a human annotation and is often absent, so
    fall back to the script's usual language only for the tag, never for data.
    """
    lang = unit.get("language")
    if not lang:
        lang = "sa" if unit.get("script") == "devanagari" else "en"
    return f' lang="{html.escape(lang, quote=True)}"'


def _parse_table(md: str) -> list[list[str]]:
    """Markdown pipe table -> rows of cells, dropping the |---|---| separator.

    Mirrors renderTable() in the editor frontend. The Śloka Index pages are
    almost entirely tables, so leaving them as raw pipe text would make a
    quarter of the fixture unreadable.
    """
    rows = []
    for line in md.strip().split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(ch in "-: " for ch in "".join(cells)):
            continue
        rows.append(cells)
    return rows


def _with_markers(escaped: str, refs, bracket: bool = False) -> str:
    """Wrap each footnote marker in the already-escaped text.

    Two notations, chosen by the layer the string came from: `[^3]` for text a
    human has edited (or the parsed baseline), a superscript glyph for raw OCR
    content. Both scans return the same shape, so one loop serves both.

    Re-scans the escaped string rather than trusting stored offsets: escaping
    leaves both notations alone but shifts positions ("&" -> "&amp;").
    """
    found = bracket_markers(escaped) if bracket else marker_digits(escaped)
    if not found or len(found) != len(refs):
        return escaped
    # Match by marker number rather than position: refs are in text order only
    # for geometric markers (link_page() builds them via a left-to-right scan).
    # Manual overlays (apply_links()) append to the list regardless of where
    # the token ends up after a human drags it, so a positional zip can pair a
    # token with the wrong ref once counts still match but order doesn't. A
    # queue per number keeps a block citing the same note twice correct too,
    # consuming refs for that number in the order they were provided.
    queues: dict[int, list[dict]] = {}
    for ref in refs:
        queues.setdefault(ref["n"], []).append(ref)
    out = []
    last = 0
    for pos, n in found:
        queue = queues.get(n)
        if not queue:
            return escaped
        ref = queue.pop(0)
        # A bracket token is `[^` + digits + `]`; a superscript run is just the
        # digits. The rendered glyph is the bare number either way.
        width = len(f"[^{n}]") if bracket else len(str(n))
        glyph = str(n) if bracket else escaped[pos:pos + width]
        out.append(escaped[last:pos])
        target = ref.get("target")
        if target:
            out.append(f'<sup class="fnm"><a href="#{html.escape(target, quote=True)}">'
                       f"{glyph}</a></sup>")
        else:
            # Unlinked on purpose: OCR dropped the note. Guessing here is the
            # failure mode spec section 6a rejected -- but *marked*, because
            # "don't guess" and "don't tell the reader" are separate choices and
            # only the first was ever decided. Bare, this was byte-identical to
            # a working marker, so a reader learned it was dead by clicking it.
            out.append(f'<sup class="fnm fnm-dead" title="Footnote {n} is '
                       f'missing from the scanned page">{glyph}°</sup>')
        last = pos + width
    out.append(escaped[last:])
    return "".join(out)


def _uncited_ids(units) -> set:
    """Ids of notes that nothing in the whole book points at.

    Resolved book-wide, not per block, and that is the whole point. A manual
    link to a note on another page writes the forward ref but *no backlink*
    (manual_links.py: "the note often sits on another page, which is exactly
    the case manual linking exists for"), so an empty `footnote_markers` does
    not mean uncited once a human has linked across pages.

    summary.fn_counts() stays the single source of truth for the predicate --
    it is locked to fnCounts() in app.js by test_summary.py. It is right as-is
    for the editor, where such a note does want a human look; here the note is
    genuinely cited, and marking it would tell a reader something untrue.
    """
    cited = {ref.get("target")
             for u in units for ref in (u.get("footnote_refs") or [])
             if ref.get("target")}
    return {u["id"] for u in units
            if fn_counts(u)[1] and u["id"] not in cited}


def _render_unit(unit, page_anchors: set, uncited: set = frozenset()) -> str:
    text = unit["text"]
    classes = ["u"]
    if unit.get("unit_type"):
        classes.append("t-" + re.sub(r"[^a-z]", "", unit["unit_type"].lower()))
    classes.append("k-" + re.sub(r"[^a-z]", "", unit["type"].lower()))
    if unit["id"] in uncited:
        classes.append("u-uncited")
    cls = " ".join(classes)

    anchor = ""
    if unit["page"] not in page_anchors:
        page_anchors.add(unit["page"])
        anchor = f'<a class="pn" id="p{unit["page"]}" href="#p{unit["page"]}">{unit["page"]}</a>'

    if unit["type"] == "image":
        m = re.search(r"\(([^)]+)\)", text)
        if not m:
            return ""
        src = html.escape(m.group(1), quote=True)
        return f'{anchor}<figure class="{cls}"><img src="{src}" alt=""></figure>'

    if unit["type"] == "title":
        body = html.escape(text.lstrip("#").strip())
        return f'{anchor}<h2 class="{cls}"{_lang_attr(unit)}>{body}</h2>'

    if unit["type"] == "table":
        rows = _parse_table(text)
        if rows:
            cells = "".join(
                "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            return (f'{anchor}<table class="{cls}"{_lang_attr(unit)}>'
                    f"{cells}</table>")

    body = html.escape(text)
    if unit.get("footnote_refs"):
        body = _with_markers(body, unit["footnote_refs"], bracket=True)
    # Notes need an id for their markers' href to land on.
    fid = (f' id="{html.escape(unit["id"], quote=True)}"'
           if unit.get("footnote_n") else "")
    return (f'{anchor}<p class="{cls}"{fid}{_lang_attr(unit)}>'
            f'{body}</p>')


def render_book(book, units) -> str:
    anchors: set = set()
    uncited = _uncited_ids(units)
    body = "\n".join(filter(None,
                            (_render_unit(u, anchors, uncited) for u in units)))
    # Stated, not left to be guessed: unexplained, the ° reads as a typo. Only
    # for a book that actually has gaps -- a clean book renders as before.
    gaps = ""
    if uncited or any(not r.get("target")
                      for u in units for r in (u.get("footnote_refs") or [])):
        gaps = ('<p class="gaps">Some footnote references could not be '
                'recovered from the scan and are marked °.</p>')
    src = ""
    if book.source_note or book.source_url:
        note = html.escape(book.source_note or "")
        if book.source_url:
            u = html.escape(book.source_url, quote=True)
            note = f'{note} · <a href="{u}" rel="noopener">source scan</a>'
        src = f'<p class="src">{note}</p>'
    title = html.escape(book.title)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header><a class="home" href="../">← all texts</a><h1>{title}</h1>{src}{gaps}</header>
<main>
{body}
</main>
</body>
</html>
"""


def render_index(books, pages: dict[str, int] | None = None) -> str:
    """The book list. `pages` maps slug -> page count, shown when known.

    Counts are optional because the local preview renders this index without
    reflowing every book first; the built site passes them in.
    """
    pages = pages or {}

    def entry(b) -> str:
        meta = []
        if b.source_note:
            meta.append(f'<span class="n">{html.escape(b.source_note)}</span>')
        if b.slug in pages:
            n = pages[b.slug]
            meta.append(f'<span class="np">{n} page{"" if n == 1 else "s"}</span>')
        return (f'<li><a href="{html.escape(b.slug, quote=True)}/">'
                f'{html.escape(b.title)}</a>' + "".join(meta) + "</li>")

    items = "\n".join(entry(b) for b in books)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PageSage</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><h1>PageSage</h1>
<p class="src">Ancient texts, transcribed from printed editions.</p></header>
<main><ul class="books">
{items}
</ul></main>
</body>
</html>
"""


def _copy_figures(ocr_dir: Path, units, dest: Path) -> None:
    """Copy only the figures actually referenced by a published unit.

    Figures are content and small (~4.5 KB). Full-page scans are not copied:
    they are 270 KB/page reproductions of the printed page and the
    copyright-sensitive part. The source PDF is never copied either.
    """
    for u in units:
        if u["type"] != "image":
            continue
        m = re.search(r"\(([^)]+)\)", u["text"])
        if not m:
            continue
        name = Path(m.group(1)).name  # strip any path component
        src = ocr_dir / "pages" / f"page-{u['page']}" / name
        if src.exists():
            shutil.copy2(src, dest / name)


def build(data_root, manifest, out_dir) -> list[str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    books = [b for b in load_books(manifest, data_root) if b.published]

    static = Path(__file__).parent / "static"
    css = static / "site.css"
    if css.exists():
        shutil.copy2(css, out / "style.css")
    # Self-hosted font + its licence. site.css references fonts/ relative to
    # itself, so this must land beside style.css or every page 404s the font.
    fonts = static / "fonts"
    if fonts.is_dir():
        shutil.copytree(fonts, out / "fonts", dirs_exist_ok=True)

    built: list[str] = []
    # Only books that actually produced a directory reach the index, keyed by
    # slug to their page count. Listing every *published* book would link to
    # one that was skipped for having no blocks.json.
    listed: list = []
    counts: dict[str, int] = {}
    for b in books:
        reg_path = b.ocr_dir / "blocks.json"
        if not reg_path.exists():
            continue
        registry = json.loads(reg_path.read_text(encoding="utf-8"))
        stored = load_annotations(b.ocr_dir)
        for page in registry["pages"].values():
            page["blocks"] = apply_links(page["blocks"], stored)
        ann = {}
        for page in registry["pages"].values():
            for blk in page["blocks"]:
                ann[blk["id"]] = {**prefill_of(blk),
                                  **stored.get(blk["id"], {})}
        units = reflow(registry, ann)
        dest = out / b.slug
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(render_book(b, units), encoding="utf-8")
        _copy_figures(b.ocr_dir, units, dest)
        built.append(b.slug)
        listed.append(b)
        counts[b.slug] = len(registry["pages"])

    (out / "index.html").write_text(render_index(listed, counts),
                                    encoding="utf-8")
    return built


if __name__ == "__main__":  # pragma: no cover
    import os
    root = Path(os.environ.get("PAGESAGE_DATA_ROOT", "."))
    man = Path(os.environ.get("PAGESAGE_BOOKS", "ocrapp/books.yaml"))
    slugs = build(root, man, root / "site")
    print(f"built {len(slugs)} book(s): {', '.join(slugs) or '(none published)'}")
