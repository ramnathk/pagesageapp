from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import yaml


@dataclass
class Book:
    slug: str
    ocr_dir: Path
    pdf: Path
    title: str = ""
    source_url: str | None = None
    source_note: str | None = None
    # Opt *in* to publication: an entry that forgets `status` stays private.
    status: str = "fixture"
    # Is this a test sample? Orthogonal to `status` on purpose: collapsing the
    # two would mean a test sample could never be published, and hand-labelled
    # ground truth is exactly what you might want visible as a worked example.
    # Tests select `test: true` books and never touch the others.
    test: bool = False
    # Low-confidence cutoffs, per book because print quality varies by edition.
    # Defaults calibrated on the Kālikāpurāṇa fixture (see docs/ocr-run-settings.md):
    # avg < 0.85 flags ~4% of blocks; the minimum score runs much lower for the
    # same text, so it gets a lower cutoff rather than sharing one.
    lowconf_avg: float = 0.85
    lowconf_min: float = 0.60

    @property
    def published(self) -> bool:
        return self.status == "published"

    @property
    def problem(self) -> str | None:
        """Why this book can't be opened, or None if it can.

        A manifest entry is a claim about the disk, and the two drift: a slug
        typo, an OCR export that never landed, a PDF left outside the repo.
        Reporting the reason lets the picker grey the book out with a cause
        instead of dropping it from the list, where a typo looks exactly like
        a book nobody has added yet.
        """
        if not self.ocr_dir.is_dir():
            # Show the path, since the usual cause is a slug that doesn't
            # match the directory it was supposed to name.
            return f"no books/{self.ocr_dir.name}/"
        if not (self.ocr_dir / "pages").is_dir():
            return "no pages/"
        if not any(self.ocr_dir.glob("pages/*/page-metadata.json")):
            return "no page-metadata.json"
        # Last, and separately: the PDF only feeds local scan rendering, so a
        # book missing it is still readable -- just not side-by-side.
        if not self.pdf.is_file():
            return "no source.pdf"
        return None


def save_thresholds(manifest_path, slug: str, avg: float, minimum: float) -> None:
    """Rewrite one book's two confidence cutoffs in books.yaml.

    Edits the relevant lines in place rather than round-tripping through
    yaml.safe_dump: the manifest carries a field reference, calibration notes,
    and a "not yet OCR'd" section, and a dump would silently discard every
    comment in the file.
    """
    for name, v in (("lowconf_avg", avg), ("lowconf_min", minimum)):
        # Cutoffs are probabilities. One outside 0..1 flags everything or
        # nothing, quietly disabling review rather than erroring.
        if not 0.0 <= float(v) <= 1.0:
            raise ValueError(f"{name} must be between 0 and 1, got {v}")

    path = Path(manifest_path)
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)

    # Locate the target entry by its `- slug: <slug>` line.
    start = None
    for i, line in enumerate(lines):
        if re.match(rf"\s*-\s+slug:\s*[\"']?{re.escape(slug)}[\"']?\s*$", line):
            start = i
            break
    if start is None:
        raise KeyError(f"unknown book: {slug}")

    # Match the entry's own indentation so an inserted line lands in the block.
    indent = re.match(r"(\s*)-", lines[start]).group(1) + "  "

    # The entry ends after its last real field, NOT at the next `- slug:`.
    # books.yaml ends with a long commented-out section, and scanning to the
    # next entry (or EOF, for the last book) would place an inserted key after
    # those comments — outside the mapping it belongs to.
    end = start + 1
    for i in range(start + 1, len(lines)):
        if re.match(r"\s*-\s+slug:", lines[i]):
            break
        if re.match(rf"{indent}[A-Za-z_][\w-]*\s*:", lines[i]):
            end = i + 1  # a field of this entry; the block extends past it
    wanted = {"lowconf_avg": avg, "lowconf_min": minimum}
    for name, v in wanted.items():
        text = f"{indent}{name}: {v:g}\n"
        for i in range(start + 1, end):
            if re.match(rf"\s*{name}\s*:", lines[i]):
                lines[i] = text
                break
        else:
            # Absent: insert straight after the entry's last field.
            lines.insert(end, text)
            end += 1

    path.write_text("".join(lines), encoding="utf-8")


def load_books(manifest_path, data_root) -> list[Book]:
    data = yaml.safe_load(Path(manifest_path).read_text(encoding="utf-8"))
    root = Path(data_root)
    return [
        Book(
            slug=b["slug"],
            # Paths follow from the slug: books/<slug>/{pages,source.pdf}.
            # Both stay overridable for a book that lives elsewhere, but the
            # convention means a new entry needs metadata, not plumbing.
            ocr_dir=root / b.get("ocr_dir", f"books/{b['slug']}"),
            pdf=root / b.get("pdf", f"books/{b['slug']}/source.pdf"),
            title=b.get("title") or b["slug"],
            source_url=b.get("source_url"),
            source_note=b.get("source_note"),
            status=b.get("status", "fixture"),
            test=bool(b.get("test", False)),
            lowconf_avg=float(b.get("lowconf_avg", 0.85)),
            lowconf_min=float(b.get("lowconf_min", 0.60)),
        )
        for b in data["books"]
    ]
