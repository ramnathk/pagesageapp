# OCR Viewer (Phase 1: render-only) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web app that imports a PDF + its Mistral OCR output and renders a page-congruent side-by-side view (original scan with a bounding-box overlay | OCR blocks in reading order), with two-way hover-linking, visible/copyable block ids, and low-confidence flagging. No editing yet.

**Architecture:** A small Python **FastAPI** server reads OCR folders and a book manifest, mints stable per-book block ids, infers per-page columns/reading-order/script, and serves page JSON + scan images. A no-build **vanilla-JS** frontend fetches that JSON and renders the side-by-side viewer. Everything lives in the git repo; the OCR input is never modified (a derived `blocks.json` and `_scan/` are written beside it).

**Tech Stack:** Python 3.9+, FastAPI, Uvicorn, PyYAML, `pdftoppm` (poppler, already installed), pytest + httpx (tests). Frontend: plain HTML/CSS/JS (no bundler).

## Global Constraints

- **Python 3.9+** — every module starts with `from __future__ import annotations` so `list[int]`/`dict` annotations work.
- **OCR input is immutable** — never write into `pages/**` or edit `page-metadata.json`. Only write `blocks.json` and `_scan/` inside the book's OCR dir.
- **Block id scheme:** `<book>-p<page>-<seq>` with `seq` zero-padded to 3 digits, `seq` = block's index in that page's `page-metadata.json` `blocks` array. Example: `kalikapurana-p1-000`.
- **UTF-8, diacritic-safe** — all JSON written with `ensure_ascii=False`; all file reads/writes use UTF-8.
- **No external network assets in the frontend** — no CDN scripts/fonts; app must work offline.
- **Confidence review threshold:** a block is "low confidence" when `confidence` is not null and `< 0.85`.
- **Script values:** exactly `"devanagari"` or `"iast-latin"`.
- **Repo layout:** all new code under `ocrapp/`; tests under `ocrapp/tests/`; run `pytest` and `uvicorn` from the repo root.

---

## File Structure

```
ocrapp/
  __init__.py            # marks package (empty)
  config.py             # Book dataclass + load_books(manifest, data_root)
  script_detect.py      # detect_script(text) -> "devanagari" | "iast-latin"
  layout.py             # assign_columns(), reading_order()  (pure, geometry-only)
  blocks.py             # id minting + build_registry()/write_registry() (blocks.json)
  ingest.py             # render_scans() via pdftoppm; scan_path()
  server.py             # FastAPI app: books / import / pages / scan / img + static mount
  books.yaml            # manifest: which OCR dir + PDF is each book
  requirements.txt      # runtime + dev deps
  static/
    index.html          # app shell
    app.css             # styles
    app.js              # data-driven side-by-side viewer
  tests/
    __init__.py
    conftest.py         # REPO_ROOT helper
    test_config.py
    test_script_detect.py
    test_layout.py
    test_blocks.py
    test_ingest.py
    test_server.py
```

**Book manifest** (`ocrapp/books.yaml`) points at the annotation-run OCR dir (it has confidence scores) and the source PDF:

```yaml
books:
  - slug: kalikapurana
    ocr_dir: "kalika few pgs.pdf.misrtalocr.withannotations"
    pdf: "sample files/kalika few pgs.pdf"
```

**Page JSON contract** (returned by `GET /api/books/{slug}/pages/{n}`) — the interface the frontend depends on:

```json
{
  "book": "kalikapurana",
  "page": 1,
  "width": 788,
  "height": 1019,
  "scan_url": "/api/books/kalikapurana/scan/1",
  "blocks": [
    {
      "id": "kalikapurana-p1-000",
      "page": 1,
      "source_index": 0,
      "type": "title",
      "box": [170, 120, 271, 143],
      "content": "# INTRODUCTION",
      "content_hash": "sha1:abcdef012345",
      "reading_order": 0,
      "script": "iast-latin",
      "confidence": 0.96
    }
  ]
}
```

---

### Task 1: Package scaffold, dependencies, and book-manifest loader

**Files:**
- Create: `ocrapp/__init__.py` (empty)
- Create: `ocrapp/requirements.txt`
- Create: `ocrapp/books.yaml`
- Create: `ocrapp/config.py`
- Create: `ocrapp/tests/__init__.py` (empty)
- Create: `ocrapp/tests/conftest.py`
- Test: `ocrapp/tests/test_config.py`

**Interfaces:**
- Produces: `Book` dataclass with fields `slug: str`, `ocr_dir: Path`, `pdf: Path`; and `load_books(manifest_path, data_root) -> list[Book]` (resolves `ocr_dir`/`pdf` relative to `data_root`).

- [x] **Step 1: Create the package marker and deps file**

Create `ocrapp/__init__.py` empty. Create `ocrapp/requirements.txt`:

```
fastapi==0.115.*
uvicorn[standard]==0.30.*
pyyaml==6.*
pytest==8.*
httpx==0.27.*
```

- [x] **Step 2: Install dependencies**

Run: `python3 -m pip install -r ocrapp/requirements.txt`
Expected: installs without error (fastapi, uvicorn, pyyaml, pytest, httpx present).

- [x] **Step 3: Create the book manifest**

Create `ocrapp/books.yaml`:

```yaml
books:
  - slug: kalikapurana
    ocr_dir: "kalika few pgs.pdf.misrtalocr.withannotations"
    pdf: "sample files/kalika few pgs.pdf"
```

- [x] **Step 4: Create the test conftest (repo-root helper)**

Create `ocrapp/tests/__init__.py` empty. Create `ocrapp/tests/conftest.py`:

```python
from __future__ import annotations
from pathlib import Path
import pytest

@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]
```

- [x] **Step 5: Write the failing test**

Create `ocrapp/tests/test_config.py`:

```python
from __future__ import annotations
from ocrapp.config import load_books

def test_load_books_resolves_paths(repo_root):
    books = load_books(repo_root / "ocrapp" / "books.yaml", repo_root)
    assert len(books) == 1
    b = books[0]
    assert b.slug == "kalikapurana"
    assert b.ocr_dir.name == "kalika few pgs.pdf.misrtalocr.withannotations"
    assert b.ocr_dir.is_dir()
    assert b.pdf.is_file()
```

- [x] **Step 6: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.config'`

- [x] **Step 7: Implement `config.py`**

Create `ocrapp/config.py`:

```python
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass
class Book:
    slug: str
    ocr_dir: Path
    pdf: Path


def load_books(manifest_path, data_root) -> list[Book]:
    data = yaml.safe_load(Path(manifest_path).read_text(encoding="utf-8"))
    root = Path(data_root)
    return [
        Book(slug=b["slug"], ocr_dir=root / b["ocr_dir"], pdf=root / b["pdf"])
        for b in data["books"]
    ]
```

- [x] **Step 8: Run test to verify it passes**

Run: `python3 -m pytest ocrapp/tests/test_config.py -v`
Expected: PASS

- [x] **Step 9: Commit**

```bash
git add ocrapp/__init__.py ocrapp/requirements.txt ocrapp/books.yaml ocrapp/config.py ocrapp/tests/
git commit -m "feat(ocrapp): scaffold package and book-manifest loader"
```

---

### Task 2: Script detection

**Files:**
- Create: `ocrapp/script_detect.py`
- Test: `ocrapp/tests/test_script_detect.py`

**Interfaces:**
- Produces: `detect_script(text: str) -> str` returning `"devanagari"` if any Devanagari codepoint (U+0900–U+097F) is present, else `"iast-latin"`.

- [x] **Step 1: Write the failing test**

Create `ocrapp/tests/test_script_detect.py`:

```python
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
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_script_detect.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.script_detect'`

- [x] **Step 3: Implement `script_detect.py`**

Create `ocrapp/script_detect.py`:

```python
from __future__ import annotations

_DEVANAGARI_START = 0x0900
_DEVANAGARI_END = 0x097F


def detect_script(text: str) -> str:
    for ch in text:
        if _DEVANAGARI_START <= ord(ch) <= _DEVANAGARI_END:
            return "devanagari"
    return "iast-latin"
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest ocrapp/tests/test_script_detect.py -v`
Expected: PASS (4 passed)

- [x] **Step 5: Commit**

```bash
git add ocrapp/script_detect.py ocrapp/tests/test_script_detect.py
git commit -m "feat(ocrapp): per-block script detection (devanagari vs iast-latin)"
```

---

### Task 3: Layout inference — columns and reading order

**Files:**
- Create: `ocrapp/layout.py`
- Test: `ocrapp/tests/test_layout.py`

**Interfaces:**
- Consumes: OCR block dicts with keys `topLeftX`, `topLeftY`, `bottomRightX`, `bottomRightY`, `type`.
- Produces:
  - `assign_columns(blocks, page_width) -> list[int]` — 0-based column index per block, aligned to input order. Headers and full-width blocks (width > 55% of page) are column 0. A right column (index 1) is used only when body blocks cluster past mid-page.
  - `reading_order(blocks, page_width) -> list[int]` — indices into `blocks` in reading order: headers first (sorted by x), then column-major (column 0 top→bottom, then column 1 top→bottom).

- [x] **Step 1: Write the failing test**

Create `ocrapp/tests/test_layout.py`:

```python
from __future__ import annotations
import json
from ocrapp.layout import assign_columns, reading_order


def _blocks(*specs):
    # spec: (x0, y0, x1, y1, type)
    return [
        {"topLeftX": x0, "topLeftY": y0, "bottomRightX": x1,
         "bottomRightY": y1, "type": t}
        for (x0, y0, x1, y1, t) in specs
    ]


def test_two_columns_split_by_x():
    blocks = _blocks(
        (62, 205, 380, 348, "text"),   # left
        (63, 361, 380, 430, "text"),   # left
        (417, 108, 732, 244, "text"),  # right
        (416, 251, 732, 517, "text"),  # right
    )
    cols = assign_columns(blocks, page_width=788)
    assert cols == [0, 0, 1, 1]


def test_full_width_block_stays_column_zero():
    blocks = _blocks(
        (62, 205, 380, 348, "text"),   # left, narrow
        (60, 618, 700, 664, "text"),   # full-width (>55% of 788) -> col 0
    )
    cols = assign_columns(blocks, page_width=788)
    assert cols == [0, 0]


def test_single_column_page_has_no_right():
    blocks = _blocks(
        (63, 124, 374, 378, "table"),
        (52, 77, 84, 95, "header"),
    )
    cols = assign_columns(blocks, page_width=762)
    assert set(cols) == {0}


def test_reading_order_headers_first_then_column_major():
    blocks = _blocks(
        (417, 108, 732, 244, "text"),  # 0: right col, top
        (62, 361, 380, 430, "text"),   # 1: left col, lower
        (62, 205, 380, 348, "text"),   # 2: left col, top
        (623, 75, 722, 100, "header"), # 3: header
    )
    order = reading_order(blocks, page_width=788)
    # header(3) first, then left col top->bottom (2,1), then right col (0)
    assert order == [3, 2, 1, 0]


def test_reading_order_on_real_page_1(repo_root):
    meta = json.loads(
        (repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
         / "pages" / "page-1" / "page-metadata.json").read_text(encoding="utf-8")
    )
    blocks = meta["blocks"]
    width = meta["dimensions"]["width"]
    cols = assign_columns(blocks, width)
    # page 1 is two-column: some blocks must land in column 1
    assert 1 in cols
    order = reading_order(blocks, width)
    assert sorted(order) == list(range(len(blocks)))  # a permutation
    # first body block in reading order is the top-left title "# INTRODUCTION"
    assert blocks[order[0]]["content"].startswith("# INTRODUCTION")
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_layout.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.layout'`

- [x] **Step 3: Implement `layout.py`**

Create `ocrapp/layout.py`:

```python
from __future__ import annotations

_FULL_WIDTH_RATIO = 0.55
_RIGHT_EDGE_RATIO = 0.42


def _center_x(b) -> float:
    return (b["topLeftX"] + b["bottomRightX"]) / 2.0


def _width(b) -> float:
    return b["bottomRightX"] - b["topLeftX"]


def _is_right(b, page_width: float) -> bool:
    mid = page_width / 2.0
    return (
        b["type"] != "header"
        and _width(b) <= page_width * _FULL_WIDTH_RATIO
        and _center_x(b) > mid
        and b["topLeftX"] > page_width * _RIGHT_EDGE_RATIO
    )


def assign_columns(blocks, page_width) -> list[int]:
    right_exists = any(_is_right(b, page_width) for b in blocks)
    cols: list[int] = []
    for b in blocks:
        if right_exists and _is_right(b, page_width):
            cols.append(1)
        else:
            cols.append(0)
    return cols


def reading_order(blocks, page_width) -> list[int]:
    cols = assign_columns(blocks, page_width)
    headers = [i for i, b in enumerate(blocks) if b["type"] == "header"]
    headers.sort(key=lambda i: blocks[i]["topLeftX"])
    body = [i for i, b in enumerate(blocks) if b["type"] != "header"]
    body.sort(key=lambda i: (cols[i], blocks[i]["topLeftY"]))
    return headers + body
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest ocrapp/tests/test_layout.py -v`
Expected: PASS (5 passed)

- [x] **Step 5: Commit**

```bash
git add ocrapp/layout.py ocrapp/tests/test_layout.py
git commit -m "feat(ocrapp): per-page column detection and reading-order inference"
```

---

### Task 4: Block registry — id minting, script, confidence, persistence

**Files:**
- Create: `ocrapp/blocks.py`
- Test: `ocrapp/tests/test_blocks.py`

**Interfaces:**
- Consumes: `ocrapp.layout.reading_order`, `ocrapp.script_detect.detect_script`.
- Produces:
  - `mint_id(book: str, page: int, seq: int) -> str` → `f"{book}-p{page}-{seq:03d}"`.
  - `build_page_records(book, page_num, meta) -> list[dict]` — one record per block (keys: `id, page, source_index, type, box, content, content_hash, reading_order, script, confidence`).
  - `build_registry(ocr_dir, book) -> dict` — `{"book": book, "pages": {"<n>": {"width", "height", "blocks": [...]}}}`.
  - `write_registry(ocr_dir, registry) -> None` — writes `blocks.json` into `ocr_dir`.

- [x] **Step 1: Write the failing test**

Create `ocrapp/tests/test_blocks.py`:

```python
from __future__ import annotations
import json
from ocrapp.blocks import mint_id, build_registry, write_registry


def test_mint_id_format():
    assert mint_id("kalikapurana", 1, 0) == "kalikapurana-p1-000"
    assert mint_id("kalikapurana", 3, 7) == "kalikapurana-p3-007"


def test_build_registry_shape(repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    assert reg["book"] == "kalikapurana"
    p1 = reg["pages"]["1"]
    assert p1["width"] == 788 and p1["height"] == 1019
    first = p1["blocks"][0]
    assert first["id"] == "kalikapurana-p1-000"
    assert first["type"] == "title"
    assert first["content"].startswith("# INTRODUCTION")
    # reading_order is a permutation of 0..N-1
    orders = sorted(b["reading_order"] for b in p1["blocks"])
    assert orders == list(range(len(p1["blocks"])))
    # script is one of the two allowed values
    assert {b["script"] for b in p1["blocks"]} <= {"devanagari", "iast-latin"}


def test_confidence_captured_for_garbled_footnote(repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    # source_index 8 on page 1 is the low-confidence 'vedodharma-nūlam' footnote
    blk = next(b for b in reg["pages"]["1"]["blocks"] if b["source_index"] == 8)
    assert blk["confidence"] is not None
    assert 0.0 < blk["confidence"] < 1.0


def test_write_and_reload_registry(tmp_path, repo_root):
    ocr = repo_root / "kalika few pgs.pdf.misrtalocr.withannotations"
    reg = build_registry(ocr, "kalikapurana")
    write_registry(tmp_path, reg)
    reloaded = json.loads((tmp_path / "blocks.json").read_text(encoding="utf-8"))
    assert reloaded["pages"]["1"]["blocks"][0]["id"] == "kalikapurana-p1-000"
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_blocks.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.blocks'`

- [x] **Step 3: Implement `blocks.py`**

Create `ocrapp/blocks.py`:

```python
from __future__ import annotations
import hashlib
import json
from pathlib import Path

from .layout import reading_order
from .script_detect import detect_script


def mint_id(book: str, page: int, seq: int) -> str:
    return f"{book}-p{page}-{seq:03d}"


def _content_hash(text: str) -> str:
    return "sha1:" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _confidence(block) -> float | None:
    scores = block.get("confidenceScores") or {}
    return scores.get("averageContentConfidenceScore")


def build_page_records(book: str, page_num: int, meta) -> list[dict]:
    blocks = meta["blocks"]
    width = meta["dimensions"]["width"]
    order = reading_order(blocks, width)
    order_pos = {idx: pos for pos, idx in enumerate(order)}
    records: list[dict] = []
    for i, b in enumerate(blocks):
        records.append({
            "id": mint_id(book, page_num, i),
            "page": page_num,
            "source_index": i,
            "type": b["type"],
            "box": [b["topLeftX"], b["topLeftY"],
                    b["bottomRightX"], b["bottomRightY"]],
            "content": b["content"],
            "content_hash": _content_hash(b["content"]),
            "reading_order": order_pos[i],
            "script": detect_script(b["content"]),
            "confidence": _confidence(b),
        })
    return records


def _page_number(meta_path: Path) -> int:
    # meta_path is .../pages/page-N/page-metadata.json, so .parent is page-N
    return int(meta_path.parent.name.split("-")[1])


def build_registry(ocr_dir, book: str) -> dict:
    ocr_dir = Path(ocr_dir)
    metas = sorted(
        ocr_dir.glob("pages/page-*/page-metadata.json"),
        key=_page_number,
    )
    registry: dict = {"book": book, "pages": {}}
    for meta_path in metas:
        n = _page_number(meta_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        registry["pages"][str(n)] = {
            "width": meta["dimensions"]["width"],
            "height": meta["dimensions"]["height"],
            "blocks": build_page_records(book, n, meta),
        }
    return registry


def write_registry(ocr_dir, registry) -> None:
    out = Path(ocr_dir) / "blocks.json"
    out.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest ocrapp/tests/test_blocks.py -v`
Expected: PASS (4 passed)

- [x] **Step 5: Commit**

```bash
git add ocrapp/blocks.py ocrapp/tests/test_blocks.py
git commit -m "feat(ocrapp): block registry with stable ids, script, confidence"
```

---

### Task 5: Scan rendering (pdftoppm ingest)

**Files:**
- Create: `ocrapp/ingest.py`
- Test: `ocrapp/tests/test_ingest.py`

**Interfaces:**
- Produces:
  - `render_scans(pdf_path, out_dir, dpi=150) -> list[Path]` — renders each PDF page to `out_dir/page-NN.jpg` via `pdftoppm`; **idempotent** (returns existing files without re-rendering if any `page-*.jpg` already present); creates `out_dir` if missing.
  - `scan_path(ocr_dir, page_num) -> Path` → `ocr_dir/_scan/page-{page_num:02d}.jpg`.

- [x] **Step 1: Write the failing test**

Create `ocrapp/tests/test_ingest.py`:

```python
from __future__ import annotations
from ocrapp.ingest import render_scans, scan_path


def test_scan_path_zero_padded(tmp_path):
    p = scan_path(tmp_path, 3)
    assert p.name == "page-03.jpg"
    assert p.parent.name == "_scan"


def test_render_scans_produces_13_pages(tmp_path, repo_root):
    pdf = repo_root / "sample files" / "kalika few pgs.pdf"
    out = tmp_path / "_scan"
    result = render_scans(pdf, out, dpi=100)
    assert len(result) == 13
    assert (out / "page-01.jpg").is_file()
    assert (out / "page-13.jpg").is_file()


def test_render_scans_is_idempotent(tmp_path, repo_root):
    pdf = repo_root / "sample files" / "kalika few pgs.pdf"
    out = tmp_path / "_scan"
    render_scans(pdf, out, dpi=100)
    mtime = (out / "page-01.jpg").stat().st_mtime
    render_scans(pdf, out, dpi=100)  # second call must not re-render
    assert (out / "page-01.jpg").stat().st_mtime == mtime
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_ingest.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.ingest'`

- [x] **Step 3: Implement `ingest.py`**

Create `ocrapp/ingest.py`:

```python
from __future__ import annotations
import subprocess
from pathlib import Path


def scan_path(ocr_dir, page_num: int) -> Path:
    return Path(ocr_dir) / "_scan" / f"page-{page_num:02d}.jpg"


def render_scans(pdf_path, out_dir, dpi: int = 150) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    existing = sorted(out.glob("page-*.jpg"))
    if existing:
        return existing
    subprocess.run(
        ["pdftoppm", "-jpeg", "-r", str(dpi), str(pdf_path), str(out / "page")],
        check=True,
    )
    return sorted(out.glob("page-*.jpg"))
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest ocrapp/tests/test_ingest.py -v`
Expected: PASS (3 passed)

- [x] **Step 5: Commit**

```bash
git add ocrapp/ingest.py ocrapp/tests/test_ingest.py
git commit -m "feat(ocrapp): idempotent PDF-to-scan rendering via pdftoppm"
```

---

### Task 6: FastAPI server — books, import, pages, scan, images

**Files:**
- Create: `ocrapp/server.py`
- Test: `ocrapp/tests/test_server.py`

**Interfaces:**
- Consumes: `load_books`, `build_registry`, `write_registry`, `render_scans`, `scan_path`.
- Produces a FastAPI `app` with:
  - `GET /api/books` → `[{"slug": "..."}]`
  - `POST /api/books/{slug}/import` → renders scans + writes `blocks.json`; returns `{"pages": <int>}`
  - `GET /api/books/{slug}/pages/{n}` → page JSON contract (see File Structure). `409` if not imported, `404` if page missing.
  - `GET /api/books/{slug}/scan/{n}` → the scan JPEG (`404` if missing)
  - `GET /api/books/{slug}/img/{n}/{name}` → an OCR-extracted figure from `pages/page-{n}/{name}`
  - `GET /` and static assets → serves `ocrapp/static/`
- Config via env: `PAGESAGE_DATA_ROOT` (default `.`), `PAGESAGE_BOOKS` (default `ocrapp/books.yaml`).

- [x] **Step 1: Write the failing test**

Create `ocrapp/tests/test_server.py`:

```python
from __future__ import annotations
import json
from fastapi.testclient import TestClient
from ocrapp import server
from ocrapp.server import app

client = TestClient(app)


def test_list_books():
    r = client.get("/api/books")
    assert r.status_code == 200
    assert any(b["slug"] == "kalikapurana" for b in r.json())


def test_pages_before_import_is_409(tmp_path, monkeypatch, repo_root):
    # Build an isolated data root holding a book whose OCR dir has no
    # blocks.json, so "not imported" is a real state rather than an assumption.
    ocr = tmp_path / "book.mistralOCR" / "pages" / "page-1"
    ocr.mkdir(parents=True)
    (ocr / "page-metadata.json").write_text(
        json.dumps({"index": 0,
                    "dimensions": {"dpi": 121, "width": 788, "height": 1019},
                    "blocks": []}),
        encoding="utf-8",
    )
    (tmp_path / "sample.pdf").write_bytes(b"%PDF-1.4\n")
    manifest = tmp_path / "books.yaml"
    manifest.write_text(
        'books:\n  - slug: tmpbook\n'
        '    ocr_dir: "book.mistralOCR"\n'
        '    pdf: "sample.pdf"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(server, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(server, "MANIFEST", manifest)

    assert not (tmp_path / "book.mistralOCR" / "blocks.json").exists()
    r = client.get("/api/books/tmpbook/pages/1")
    assert r.status_code == 409


def test_import_then_get_page_and_scan():
    imp = client.post("/api/books/kalikapurana/import")
    assert imp.status_code == 200
    assert imp.json()["pages"] == 13

    r = client.get("/api/books/kalikapurana/pages/1")
    assert r.status_code == 200
    data = r.json()
    assert data["page"] == 1
    assert data["width"] == 788
    assert data["scan_url"] == "/api/books/kalikapurana/scan/1"
    first = data["blocks"][0]
    assert first["id"] == "kalikapurana-p1-000"
    assert {"type", "box", "content", "reading_order", "script",
            "confidence"} <= set(first)

    scan = client.get("/api/books/kalikapurana/scan/1")
    assert scan.status_code == 200
    assert scan.headers["content-type"].startswith("image/")


def test_unknown_book_404():
    assert client.get("/api/books/nope/pages/1").status_code == 404


def test_frontend_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "PageSage" in r.text
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest ocrapp/tests/test_server.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocrapp.server'`

- [x] **Step 3: Implement `server.py`**

Create `ocrapp/server.py`:

```python
from __future__ import annotations
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import load_books
from .blocks import build_registry, write_registry
from .ingest import render_scans, scan_path

DATA_ROOT = Path(os.environ.get("PAGESAGE_DATA_ROOT", "."))
MANIFEST = Path(os.environ.get("PAGESAGE_BOOKS", "ocrapp/books.yaml"))

app = FastAPI(title="PageSage OCR Viewer")


def _books():
    # Read the module globals at call time so tests can monkeypatch them.
    return load_books(MANIFEST, DATA_ROOT)


def _book_or_404(slug: str):
    for b in _books():
        if b.slug == slug:
            return b
    raise HTTPException(status_code=404, detail=f"unknown book: {slug}")


@app.get("/api/books")
def list_books():
    return [{"slug": b.slug} for b in _books()]


@app.post("/api/books/{slug}/import")
def import_book(slug: str):
    b = _book_or_404(slug)
    render_scans(b.pdf, b.ocr_dir / "_scan")
    registry = build_registry(b.ocr_dir, slug)
    write_registry(b.ocr_dir, registry)
    return {"pages": len(registry["pages"])}


@app.get("/api/books/{slug}/pages/{n}")
def get_page(slug: str, n: int):
    b = _book_or_404(slug)
    reg_path = b.ocr_dir / "blocks.json"
    if not reg_path.exists():
        raise HTTPException(status_code=409, detail="not imported; POST /import first")
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    page = registry["pages"].get(str(n))
    if page is None:
        raise HTTPException(status_code=404, detail=f"no page {n}")
    return {
        "book": slug,
        "page": n,
        "width": page["width"],
        "height": page["height"],
        "scan_url": f"/api/books/{slug}/scan/{n}",
        "blocks": page["blocks"],
    }


@app.get("/api/books/{slug}/scan/{n}")
def get_scan(slug: str, n: int):
    b = _book_or_404(slug)
    p = scan_path(b.ocr_dir, n)
    if not p.exists():
        raise HTTPException(status_code=404, detail="scan not rendered")
    return FileResponse(p)


@app.get("/api/books/{slug}/img/{n}/{name}")
def get_image(slug: str, n: int, name: str):
    b = _book_or_404(slug)
    p = b.ocr_dir / "pages" / f"page-{n}" / name
    if ".." in name or not p.exists():
        raise HTTPException(status_code=404, detail="image not found")
    return FileResponse(p)


# Serve the frontend at "/" (mounted last so /api/* wins).
_STATIC = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=str(_STATIC), html=True), name="static")
```

- [x] **Step 4: Create a placeholder static index so the mount + frontend test can pass**

Create `ocrapp/static/index.html` (replaced fully in Task 7, but must exist for the mount and the `test_frontend_index_served` test):

```html
<!doctype html>
<meta charset="utf-8">
<title>PageSage OCR Viewer</title>
<div id="app">PageSage — loading…</div>
<link rel="stylesheet" href="/app.css">
<script src="/app.js"></script>
```

Create empty `ocrapp/static/app.css` and `ocrapp/static/app.js` (filled in Task 7):

```bash
: > ocrapp/static/app.css
: > ocrapp/static/app.js
```

- [x] **Step 5: Run tests to verify they pass**

Run: `python3 -m pytest ocrapp/tests/test_server.py -v`
Expected: PASS (5 passed). Note: `test_import_then_get_page_and_scan` writes `blocks.json` and `_scan/` into the real OCR dir — that is expected (derived artifacts).

- [x] **Step 6: Run the full suite**

Run: `python3 -m pytest ocrapp -v`
Expected: all tests PASS.

- [x] **Step 7: Commit**

```bash
git add ocrapp/server.py ocrapp/static/ ocrapp/tests/test_server.py
git commit -m "feat(ocrapp): FastAPI server (books, import, pages, scan, images)"
```

---

### Task 7: Frontend — data-driven side-by-side viewer

**Files:**
- Modify: `ocrapp/static/index.html` (full replacement)
- Modify: `ocrapp/static/app.css` (full content)
- Modify: `ocrapp/static/app.js` (full content)
- Create: `ocrapp/README.md` (run instructions)

**Interfaces:**
- Consumes the page JSON contract from `GET /api/books/{slug}/pages/{n}` and images from `scan_url` / `.../img/{n}/{name}`.
- Behavior: on load, `GET /api/books` → first slug; `POST /api/books/{slug}/import` (idempotent) → `{pages}`; then fetch each page and render. Each page: scan image left with an absolute bbox overlay (boxes positioned as % of `width`/`height`), OCR blocks right in `reading_order`. Two-way hover-linking by `id`; click an id chip to copy; blocks with `confidence != null && confidence < 0.85` get a `lowconf` flag; boxes/labels toggles; low-confidence-only filter; page navigator.

- [x] **Step 1: Write `index.html`**

Replace `ocrapp/static/index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PageSage OCR Viewer</title>
  <link rel="stylesheet" href="/app.css">
</head>
<body>
  <div class="bar">
    <h1>PageSage — OCR Viewer</h1>
    <span id="legend" class="legend"></span>
    <label class="tg"><input type="checkbox" id="tgBoxes" checked> boxes</label>
    <label class="tg"><input type="checkbox" id="tgLabels"> labels</label>
    <label class="tg"><input type="checkbox" id="tgLowconf"> low-confidence only</label>
    <span id="nav" class="nav"></span>
  </div>
  <div id="app">loading…</div>
  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
```

- [x] **Step 2: Write `app.css`**

Replace `ocrapp/static/app.css`:

```css
* { box-sizing: border-box; }
body { font-family: 'Noto Serif', Georgia, serif; margin: 0; color: #111;
  background: #f4f2ee; }
.bar { position: sticky; top: 0; z-index: 10; background: #fffffff2;
  backdrop-filter: blur(6px); border-bottom: 1px solid #ddd; padding: 10px 18px;
  display: flex; gap: 16px; align-items: center; flex-wrap: wrap;
  font: 600 12px system-ui; }
.bar h1 { font: 700 15px system-ui; margin: 0; }
.legend { display: inline-flex; gap: 10px; flex-wrap: wrap; }
.lg { display: inline-flex; align-items: center; gap: 5px; }
.lg i { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
.nav a { color: #2563eb; text-decoration: none; padding: 0 4px; }
.tg { display: inline-flex; gap: 5px; align-items: center; cursor: pointer;
  user-select: none; }
.pg { padding: 20px 18px; border-bottom: 8px solid #e5e3df; }
.pghdr { font: 700 13px system-ui; margin-bottom: 10px; }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 20px;
  align-items: start; }
@media (max-width: 900px) { .cols { grid-template-columns: 1fr; } }
.scan { position: sticky; top: 56px; }
.imgwrap { position: relative; line-height: 0; border: 1px solid #ccc;
  background: #fff; }
.imgwrap img { width: 100%; display: block; }
.overlay { position: absolute; inset: 0; }
.overlay.hide { display: none; }
.bx { position: absolute; border: 1.5px solid var(--c); cursor: pointer; }
.bx:hover, .bx.hl { background: color-mix(in srgb, var(--c) 26%, transparent);
  box-shadow: 0 0 0 2px var(--c); }
.bx.lowconf { border-style: dashed; border-width: 2px; }
.bxt { position: absolute; top: -13px; left: -1px; font: 600 8px system-ui;
  color: #fff; background: var(--c); padding: 0 3px; border-radius: 2px;
  white-space: nowrap; opacity: 0; }
.labels .bxt { opacity: 1; }
.blk { position: relative; border-left: 3px solid var(--c);
  padding: 3px 0 3px 12px; margin: 9px 0; scroll-margin-top: 60px;
  border-radius: 0 4px 4px 0; }
.blk.hl { background: color-mix(in srgb, var(--c) 12%, transparent); }
.blk.lowconf { background: #fff7e6; box-shadow: inset 3px 0 0 #d97706; }
.blk.dim { opacity: 0.28; }
.tag { font: 600 9px system-ui; color: #fff; background: var(--c);
  padding: 1px 6px; border-radius: 3px; text-transform: uppercase;
  letter-spacing: .4px; }
.bid { font: 600 10px ui-monospace, monospace; color: #555;
  background: #0000000d; border: 1px solid #0002; padding: 0 5px;
  border-radius: 3px; margin-left: 6px; cursor: copy; user-select: all; }
.conf { font: 600 10px ui-monospace, monospace; margin-left: 6px; color: #999; }
.conf.bad { color: #b45309; }
.ttl { font-weight: 700; font-size: 1.12em; color: #6d28d9; margin-top: 3px; }
.bd { white-space: pre-wrap; margin-top: 3px; line-height: 1.5; }
.b-references .bd { font-size: .85em; color: #92500a; }
.b-header .bd { font-size: .8em; color: #9aa0a6; }
.ocrtable { border-collapse: collapse; font-size: .78em; margin-top: 4px;
  width: 100%; }
.ocrtable td { border: 1px solid #d8d5cf; padding: 2px 5px; vertical-align: top; }
.ocrimg { max-width: 200px; border: 1px solid #ccc; margin-top: 4px; }
#toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%);
  background: #111; color: #fff; font: 600 12px system-ui; padding: 8px 14px;
  border-radius: 6px; opacity: 0; pointer-events: none; transition: opacity .15s;
  z-index: 50; }
#toast.show { opacity: 1; }
```

- [x] **Step 3: Write `app.js`**

Replace `ocrapp/static/app.js`:

```javascript
const TYPE_COLORS = {
  header: "#9aa0a6", title: "#7c3aed", text: "#2563eb",
  references: "#d97706", table: "#0d9488", image: "#db2777",
};
const LOWCONF = 0.85;
const q = (s, r = document) => r.querySelectorAll(s);
let TOAST_TIMER;

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.classList.add("show");
  clearTimeout(TOAST_TIMER);
  TOAST_TIMER = setTimeout(() => t.classList.remove("show"), 1200);
}

function esc(s) {
  return s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

function renderTable(md) {
  const rows = md.trim().split("\n").filter(r => r.trim().startsWith("|"));
  const cells = [];
  for (const r of rows) {
    const parts = r.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
    if ([...parts.join("")].every(ch => "-: ".includes(ch))) continue;
    cells.push(parts);
  }
  if (!cells.length) return `<pre>${esc(md)}</pre>`;
  return "<table class='ocrtable'>" +
    cells.map(row => "<tr>" + row.map(c => `<td>${esc(c)}</td>`).join("") + "</tr>")
      .join("") + "</table>";
}

function blockContent(b, book) {
  if (b.type === "image") {
    const m = /\(([^)]+)\)/.exec(b.content);
    if (!m) return "";
    return `<img class='ocrimg' src='/api/books/${book}/img/${b.page}/${m[1]}'>`;
  }
  if (b.type === "table") return renderTable(b.content);
  if (b.type === "title") {
    return `<div class='ttl'>${esc(b.content.replace(/^#+\s*/, "").trim())}</div>`;
  }
  return `<div class='bd'>${esc(b.content)}</div>`;
}

function isLow(b) { return b.confidence != null && b.confidence < LOWCONF; }

function pageSection(data) {
  const { book, page, width, height, scan_url, blocks } = data;
  const boxes = blocks.map(b => {
    const [x0, y0, x1, y1] = b.box;
    const L = x0 / width * 100, T = y0 / height * 100;
    const W = (x1 - x0) / width * 100, H = (y1 - y0) / height * 100;
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    return `<div class='bx${low}' data-id='${b.id}' title='${b.id} · ${b.type}'
      style='left:${L.toFixed(2)}%;top:${T.toFixed(2)}%;width:${W.toFixed(2)}%;
      height:${H.toFixed(2)}%;--c:${c}'><span class='bxt'>${b.id} · ${b.type}</span></div>`;
  }).join("");

  const ordered = [...blocks].sort((a, b) => a.reading_order - b.reading_order);
  const rblocks = ordered.map(b => {
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    const conf = b.confidence == null ? "" :
      `<span class='conf${isLow(b) ? " bad" : ""}'>${b.confidence.toFixed(2)}</span>`;
    return `<div class='blk b-${b.type}${low}' data-id='${b.id}' data-low='${isLow(b)}'
      style='--c:${c}'><span class='tag'>${b.type}</span>
      <span class='bid' title='click to copy id'>${b.id}</span>${conf}
      ${blockContent(b, book)}</div>`;
  }).join("");

  return `<section class='pg' id='pg${page}'>
    <div class='pghdr'>Page ${page} &nbsp;
      <span style='color:#999;font-weight:400'>${width}×${height}px · ${blocks.length} blocks</span></div>
    <div class='cols'>
      <div class='scan'><div class='imgwrap'><img src='${scan_url}' loading='lazy'>
        <div class='overlay'>${boxes}</div></div></div>
      <div class='ocr'>${rblocks}</div>
    </div></section>`;
}

function wire() {
  q("[data-id]").forEach(el => {
    const id = el.dataset.id;
    el.addEventListener("mouseenter",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.add("hl")));
    el.addEventListener("mouseleave",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.remove("hl")));
    el.addEventListener("click", () => {
      const other = [...q(`[data-id="${id}"]`)].find(e => e !== el);
      if (other) other.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });
  q(".bid").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();
    navigator.clipboard?.writeText(el.textContent.trim())
      .then(() => toast("copied " + el.textContent.trim()));
  }));
  document.getElementById("tgBoxes").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("hide", !e.target.checked));
  document.getElementById("tgLabels").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("labels", e.target.checked));
  document.getElementById("tgLowconf").onchange = e => {
    const on = e.target.checked;
    q(".blk").forEach(b => b.classList.toggle("dim", on && b.dataset.low !== "true"));
    q(".bx").forEach(b => b.classList.toggle("dim", on && !b.classList.contains("lowconf")));
  };
}

async function main() {
  const app = document.getElementById("app");
  const books = await (await fetch("/api/books")).json();
  if (!books.length) { app.textContent = "No books in manifest."; return; }
  const slug = books[0].slug;
  const imp = await (await fetch(`/api/books/${slug}/import`, { method: "POST" })).json();
  const n = imp.pages;

  document.getElementById("legend").innerHTML = Object.entries(TYPE_COLORS)
    .map(([t, c]) => `<span class='lg'><i style='background:${c}'></i>${t}</span>`).join("");
  document.getElementById("nav").innerHTML =
    Array.from({ length: n }, (_, i) =>
      `<a href='#pg${i + 1}'>${i + 1}</a>`).join(" ");

  const sections = [];
  for (let p = 1; p <= n; p++) {
    const data = await (await fetch(`/api/books/${slug}/pages/${p}`)).json();
    sections.push(pageSection(data));
  }
  app.innerHTML = sections.join("");
  wire();
}

main();
```

- [x] **Step 4: Write run instructions**

Create `ocrapp/README.md`:

```markdown
# PageSage OCR Viewer (Phase 1: render-only)

Local web app: imports a PDF + its Mistral OCR output and renders a
side-by-side view (scan + bbox overlay | OCR blocks) with hover-linking,
copyable block ids, and low-confidence flagging.

## Setup
```bash
python3 -m pip install -r ocrapp/requirements.txt
```

## Add a book
Edit `ocrapp/books.yaml`:
```yaml
books:
  - slug: <your-slug>
    ocr_dir: "<path to *.mistralOCR folder>"
    pdf: "<path to source PDF>"
```

## Run
```bash
uvicorn ocrapp.server:app --reload --port 8000
```
Open http://localhost:8000 — the app auto-imports the first book (renders
scans into `<ocr_dir>/_scan/`, writes `<ocr_dir>/blocks.json`) and renders it.

## Test
```bash
python3 -m pytest ocrapp -v
```
```

- [ ] **Step 5: Manually verify in the browser** — NOT DONE. Server-side and
  data-side equivalents were verified via `curl` (13 pages import, page-1
  geometry 788×1019 / 22 blocks / two columns, reading order starts at
  `# INTRODUCTION`, block `kalikapurana-p1-008` = `0.831` low-confidence,
  page-13 Devanagari table + `img-0.jpeg` both serve 200). The four
  *interactive* behaviors below — hover-linking, click-to-scroll, the
  labels/copy toast, and the low-confidence filter — remain unverified.

Run: `uvicorn ocrapp.server:app --port 8000`
Then open `http://localhost:8000` and confirm:
- 13 pages render, scan left / OCR blocks right, page-congruent.
- Hovering a box highlights its text block (and vice-versa); clicking scrolls to the counterpart.
- The "labels" toggle shows block ids on boxes; clicking an id chip shows a "copied …" toast.
- Page 1's garbled `vedodharma-nūlam` footnote shows an amber low-confidence flag and its `0.83` score; "low-confidence only" dims everything else.
- Page 13 shows the Devanagari table and the extracted figure.

Stop the server with Ctrl-C when done.

- [x] **Step 6: Commit**

```bash
git add ocrapp/static/ ocrapp/README.md
git commit -m "feat(ocrapp): data-driven side-by-side OCR viewer frontend"
```

---

## Notes for the implementer

- **`color-mix` support:** the highlight styles use CSS `color-mix`, supported in current Safari/Chrome/Firefox. If you must support an old browser, replace with a fixed `rgba()` tint — not required for local use.
- **The import endpoint mutates derived artifacts only** (`_scan/`, `blocks.json`) inside the OCR dir. This is intentional and safe; the OCR input under `pages/**` is never touched. Consider adding `_scan/` and `blocks.json` to `.gitignore` if you don't want them tracked (leave that decision to the user).
- **Re-import reconciliation** (matching ids by IoU on re-OCR) is deliberately deferred to Phase 2, where annotations exist and need preserving — there is nothing to reconcile in render-only.
```
