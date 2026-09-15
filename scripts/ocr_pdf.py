#!/usr/bin/env python3
"""OCR a PDF through the Mistral OCR API and drop the output into <slug>/ next to the source PDF (or under --out-root).

Settings are hardcoded from docs/ocr-run-settings.md §1 (block confidence,
markdown tables, image extraction, header/footer) -- this is the programmatic
equivalent of the manual web-UI run described there, not a general-purpose tool.

Usage:
    export MISTRAL_API_KEY=...
    python3 scripts/ocr_pdf.py mybook.pdf --slug mybook

Requires: pip install mistralai pypdf

Splitting: PDFs over 50MB (Mistral's own limit) are split into page-count
chunks that stay under the limit, OCR'd one chunk at a time (sequential --
Mistral's async batch endpoint is overkill for a single book), and
reassembled into one continuously-numbered page-N sequence.

Resumability: each chunk's raw API response is cached to _raw/chunk-N.json
before reshaping. Re-running skips chunks whose raw file already exists --
this is a paid API, don't re-bill a whole book to fix a reshaping bug.
"""
import argparse
import base64
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from pypdf import PdfReader, PdfWriter

MAX_BYTES = 50 * 1024 * 1024
MAX_PAGES_PER_REQUEST = 1000
RATE_LIMIT_RETRIES = 5
RATE_LIMIT_BACKOFF_SECONDS = 60
FIXTURE = Path(__file__).parent.parent / "books/kalikapurana/pages/page-1/page-metadata.json"

_CAMEL_RE = re.compile(r"_([a-z0-9])")


def to_camel(obj):
    """Recursively convert the SDK's snake_case dump to the camelCase wire
    format docs/ocr-run-settings.md documents (verified field-by-field against
    mistralai's pydantic models: none declare a camelCase alias, so
    model_dump(by_alias=True) is a no-op here -- this does the real work)."""
    if isinstance(obj, dict):
        return {_CAMEL_RE.sub(lambda m: m.group(1).upper(), k): to_camel(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_camel(v) for v in obj]
    return obj


def _parse_page_spec(spec: str, total: int) -> list[int]:
    """'0,2-4' -> [0,2,3,4], 0-indexed, clamped to [0, total)."""
    idxs: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-")
            idxs.update(range(int(lo), int(hi) + 1))
        else:
            idxs.add(int(part))
    return sorted(i for i in idxs if 0 <= i < total)


def chunk_pdf(pdf_path: Path, work_dir: Path) -> list[Path]:
    """Split pdf_path into <=MAX_BYTES, <=MAX_PAGES_PER_REQUEST chunks under work_dir."""
    reader = PdfReader(pdf_path)
    n = len(reader.pages)
    filesize = pdf_path.stat().st_size
    if filesize <= MAX_BYTES and n <= MAX_PAGES_PER_REQUEST:
        return [pdf_path]

    bytes_per_page = filesize / n
    pages_per_chunk = max(1, min(MAX_PAGES_PER_REQUEST, int((MAX_BYTES * 0.9) / bytes_per_page)))

    def write_chunk(lo: int, hi: int, idx: int) -> Path:
        writer = PdfWriter()
        for p in range(lo, hi):
            writer.add_page(reader.pages[p])
        out = work_dir / f"chunk-{idx}.pdf"
        with open(out, "wb") as f:
            writer.write(f)
        return out

    chunks = []
    idx = 0
    lo = 0
    while lo < n:
        hi = min(lo + pages_per_chunk, n)
        path = write_chunk(lo, hi, idx)
        # non-uniform page weight (e.g. a plate-heavy chunk) can still overshoot -- halve until it fits
        while path.stat().st_size > MAX_BYTES and hi - lo > 1:
            hi = lo + (hi - lo) // 2
            path.unlink()
            path = write_chunk(lo, hi, idx)
        chunks.append(path)
        lo = hi
        idx += 1
    return chunks


def ocr_chunk(client, pdf_path: Path):
    from mistralai.client import errors

    uploaded = client.files.upload(
        file={"file_name": pdf_path.name, "content": open(pdf_path, "rb")},
        purpose="ocr",
    )
    signed = client.files.get_signed_url(file_id=uploaded.id)

    for attempt in range(RATE_LIMIT_RETRIES + 1):
        try:
            response = client.ocr.process(
                model="mistral-ocr-latest",
                document={"type": "document_url", "document_url": signed.url},
                include_blocks=True,
                confidence_scores_granularity="block",
                table_format="markdown",
                include_image_base64=True,
                extract_header=True,
                extract_footer=True,
            )
            break
        except errors.SDKError as e:
            if e.raw_response.status_code != 429 or attempt == RATE_LIMIT_RETRIES:
                raise
            wait = RATE_LIMIT_BACKOFF_SECONDS * (attempt + 1)
            print(f"  rate limited, waiting {wait}s before retry ({attempt + 1}/{RATE_LIMIT_RETRIES})...")
            time.sleep(wait)

    return to_camel(response.model_dump(mode="json"))


def write_page(pages_root: Path, page_num: int, page: dict) -> None:
    d = pages_root / f"page-{page_num}"
    d.mkdir(parents=True, exist_ok=True)

    meta = {k: page[k] for k in ("index", "dimensions", "confidenceScores", "blocks") if k in page}
    meta["index"] = page_num - 1
    (d / "page-metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    if page.get("markdown"):
        (d / "markdown.md").write_text(page["markdown"], encoding="utf-8")
    if page.get("header"):
        (d / "header.md").write_text(page["header"], encoding="utf-8")
    if page.get("footer"):
        (d / "footer.md").write_text(page["footer"], encoding="utf-8")

    for img in page.get("images") or []:
        b64 = img.get("imageBase64")
        if not b64:
            continue
        data = base64.b64decode(b64.split(",", 1)[-1])
        name = img.get("id") or "img-0"
        if not name.lower().endswith((".jpeg", ".jpg", ".png")):
            name += ".jpeg"
        (d / name).write_bytes(data)


def verify(pages_root: Path, expected_pages: int) -> None:
    page_dirs = sorted(pages_root.glob("page-*"), key=lambda p: int(p.name.split("-")[1]))
    got = [int(p.name.split("-")[1]) for p in page_dirs]
    assert got == list(range(1, expected_pages + 1)), (
        f"page numbering broken: expected page-1..page-{expected_pages}, got {got}"
    )

    fixture_keys = set(json.loads(FIXTURE.read_text()).keys())
    for p in page_dirs:
        meta = json.loads((p / "page-metadata.json").read_text())
        assert set(meta.keys()) == fixture_keys, f"{p}: key mismatch {set(meta.keys())} vs {fixture_keys}"
        # docs/ocr-run-settings.md §4's actual criterion: 0 scored means the
        # confidence setting didn't take. Not all-scored -- an image-only
        # block legitimately has no content confidence (no caption to score).
        scored = [b for b in meta["blocks"] if (b.get("confidenceScores") or {}).get("averageContentConfidenceScore") is not None]
        if meta["blocks"] and not scored:
            # Mistral intermittently drops block-level confidence for a single
            # page while the page-level average and neighboring pages are
            # fine -- a warning, not a hard failure, so one flaky page doesn't
            # abort a whole multi-hundred-page book.
            print(f"  WARNING {p.name}: confidence didn't take -- 0 of {len(meta['blocks'])} blocks scored")
        unscored = len(meta["blocks"]) - len(scored)
        if unscored:
            print(f"  {p.name}: {unscored} block(s) with no content confidence (ok if image-only)")
        text_blocks = [b for b in meta["blocks"] if b.get("content")]
        if text_blocks:
            missing = {"topLeftX", "topLeftY", "bottomRightX", "bottomRightY", "content", "type"} - set(text_blocks[0].keys())
            assert not missing, f"{p}: block missing keys {missing}"
    print(f"verify OK: {len(page_dirs)} pages, shape matches {FIXTURE}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--slug", required=True, help="<slug>/ output directory name")
    ap.add_argument("--out-root", type=Path, help="default: the source PDF's own directory (pass 'books' for the docs/book-storage.md convention instead)")
    ap.add_argument("--pages", help="spot-check a few pages first, e.g. '0' or '0-2' (0-indexed) -- per docs/ocr-run-settings.md §1a. Skips splitting/full-book verify.")
    args = ap.parse_args()

    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        sys.exit("MISTRAL_API_KEY not set")

    from mistralai.client import Mistral
    client = Mistral(api_key=api_key)

    out_root = args.out_root or args.pdf.resolve().parent
    out_dir = out_root / args.slug
    raw_dir = out_dir / "_raw"  # cache only, gitignored -- see .gitignore
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.pages:
        # Spot-check path (docs/ocr-run-settings.md §1a: run this before a
        # large book). Slice the requested pages into a small local PDF
        # first -- a >50MB book can't otherwise be spot-checked at all, since
        # the size limit is on the uploaded file, not pages processed -- and
        # skip the raw cache: a single small request, and a fixed cache key
        # would silently serve stale pages for a different --pages value.
        # Doesn't touch source.pdf -- this is a throwaway check, not a run.
        reader = PdfReader(args.pdf)
        idxs = _parse_page_spec(args.pages, len(reader.pages))
        if not idxs:
            sys.exit(f"--pages {args.pages!r} selected no pages out of {len(reader.pages)}")
        writer = PdfWriter()
        for i in idxs:
            writer.add_page(reader.pages[i])
        with tempfile.TemporaryDirectory(prefix="ocr_pdf-spotcheck-") as tmp:
            sliced = Path(tmp) / "spotcheck.pdf"
            with open(sliced, "wb") as f:
                writer.write(f)
            dumped = ocr_chunk(client, sliced)

        spot_root = raw_dir / "spotcheck" / "pages"  # under _raw/, gitignored
        for n, page in enumerate(dumped["pages"], start=1):
            write_page(spot_root, n, page)
        verify(spot_root, len(dumped["pages"]))
        print(f"spot-check done: {spot_root} -- inspect before running the full book")
        return

    source_dest = out_dir / "source.pdf"
    if not source_dest.exists() and source_dest.resolve() != args.pdf.resolve():
        source_dest.write_bytes(args.pdf.read_bytes())

    total_pages = len(PdfReader(args.pdf).pages)
    pages_root = out_dir / "pages"
    with tempfile.TemporaryDirectory(prefix="ocr_pdf-") as tmp:
        chunks = chunk_pdf(args.pdf, Path(tmp))
        print(f"{args.pdf.name}: {total_pages} pages -> {len(chunks)} chunk(s)")

        page_offset = 0
        for i, chunk_path in enumerate(chunks):
            raw_file = raw_dir / f"chunk-{i}.json"
            if raw_file.exists():
                print(f"chunk {i}: cached, skipping API call")
                dumped = json.loads(raw_file.read_text())
            else:
                print(f"chunk {i}: OCR'ing {chunk_path.name} ({chunk_path.stat().st_size / 1e6:.1f}MB)...")
                dumped = ocr_chunk(client, chunk_path)
                raw_file.write_text(json.dumps(dumped))

            for page in dumped["pages"]:
                page_offset += 1
                write_page(pages_root, page_offset, page)

    verify(pages_root, total_pages)
    print(f"done: {out_dir}")
    print(f"Register in ocrapp/books.yaml:\n  - slug: {args.slug}\n    title: \"...\"")


if __name__ == "__main__":
    main()
