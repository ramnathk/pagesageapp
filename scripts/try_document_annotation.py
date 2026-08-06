#!/usr/bin/env python3
"""
Trial: can Mistral `document_annotation` resolve footnote-marker -> footnote-text
linkage that the plain OCR output does NOT provide?

Runs OCR + a custom document-annotation JSON schema over a <=8 page slice of a PDF
(document_annotation is capped at 8 pages) and prints/saves the structured linkage.

Prereqs:
    pip install mistralai
    export MISTRAL_API_KEY=...        # from https://console.mistral.ai/

Usage:
    python3 scripts/try_document_annotation.py "sample files/kalika few pgs.pdf"
    python3 scripts/try_document_annotation.py "<pdf>" --pages 0,1,2,3,4
"""
import os, sys, json, argparse
from pydantic import BaseModel, Field

try:
    from mistralai import Mistral
    from mistralai.extra import response_format_from_pydantic_model
except ImportError:
    sys.exit("Missing SDK. Run:  pip install mistralai")


# ---- the custom annotation schema: what we WANT Mistral's LLM pass to produce ----
class FootnoteLink(BaseModel):
    page: int = Field(description="1-based page number this footnote appears on")
    footnote_number: int = Field(description="the footnote's own number, e.g. 2")
    footnote_text: str = Field(description="full text of the footnote/reference line")
    referenced_by: list[str] = Field(
        description="exact body-text phrases containing this footnote's superscript "
                    "marker, e.g. 'The Viṣṇu-P.²' — one entry per in-text reference"
    )

class FootnoteDoc(BaseModel):
    """All footnotes in the document, each linked to the body phrases that cite it."""
    footnotes: list[FootnoteLink]


def parse_pages(s):
    return [int(x) for x in s.split(",") if x.strip() != ""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--pages", default="0,1,2,3,4",
                    help="0-based page indices, <=8 total (default: first 5)")
    ap.add_argument("--out", default=None, help="output JSON path")
    args = ap.parse_args()

    key = os.environ.get("MISTRAL_API_KEY")
    if not key:
        sys.exit("Set MISTRAL_API_KEY  (export MISTRAL_API_KEY=...)")
    if not os.path.exists(args.pdf):
        sys.exit(f"No such file: {args.pdf}")

    pages = parse_pages(args.pages)
    if len(pages) > 8:
        sys.exit(f"document_annotation is capped at 8 pages; you gave {len(pages)}")

    client = Mistral(api_key=key)

    print(f"→ uploading {args.pdf} …")
    up = client.files.upload(
        file={"file_name": os.path.basename(args.pdf), "content": open(args.pdf, "rb")},
        purpose="ocr",
    )
    signed = client.files.get_signed_url(file_id=up.id)

    print(f"→ OCR + document_annotation on pages {pages} …")
    resp = client.ocr.process(
        model="mistral-ocr-latest",
        document={"type": "document_url", "document_url": signed.url},
        pages=pages,
        document_annotation_format=response_format_from_pydantic_model(FootnoteDoc),
        include_image_base64=False,
    )

    # document_annotation lands on resp.document_annotation (JSON string)
    raw = getattr(resp, "document_annotation", None)
    ann = json.loads(raw) if isinstance(raw, str) else raw

    out = args.out or (os.path.splitext(args.pdf)[0] + ".doc_annotation.json")
    with open(out, "w") as f:
        json.dump({"pages": pages, "document_annotation": ann}, f,
                  ensure_ascii=False, indent=2)

    print(f"\n✓ saved → {out}\n")
    fns = (ann or {}).get("footnotes", []) if isinstance(ann, dict) else []
    print(f"Footnotes linked: {len(fns)}")
    for fn in fns[:12]:
        refs = " | ".join(fn.get("referenced_by", []))
        print(f"  p{fn.get('page')}  [{fn.get('footnote_number')}] "
              f"{fn.get('footnote_text','')[:50]!r}  ⇐  {refs or '(no in-text ref found)'}")


if __name__ == "__main__":
    main()
