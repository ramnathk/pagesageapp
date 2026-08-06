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
