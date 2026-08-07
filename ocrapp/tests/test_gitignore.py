"""Guards the one artifact that cannot be regenerated.

annotations.json lands in the same OCR directory as blocks.json and _scan/,
both of which ARE gitignored as derived output. Adding annotations.json to
that list -- a plausible tidy-up -- would silently untrack every human
annotation in the project. A comment in .gitignore is not a check; this is.
"""
from __future__ import annotations
import subprocess


def _ignored(repo_root, relpath: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", relpath],
                       cwd=repo_root, capture_output=True)
    return r.returncode == 0


def test_annotations_json_is_not_ignored(repo_root):
    book = "kalika few pgs.pdf.misrtalocr.withannotations"
    assert not _ignored(repo_root, f"{book}/annotations.json"), (
        "annotations.json must never be gitignored -- it is hand-made and "
        "cannot be rebuilt from the OCR input"
    )


def test_derived_artifacts_are_ignored(repo_root):
    book = "kalika few pgs.pdf.misrtalocr.withannotations"
    assert _ignored(repo_root, f"{book}/blocks.json")
    assert _ignored(repo_root, "site/index.html")
