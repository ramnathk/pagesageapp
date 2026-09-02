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
    book = "books/kalikapurana"
    assert not _ignored(repo_root, f"{book}/annotations.json"), (
        "annotations.json must never be gitignored -- it is hand-made and "
        "cannot be rebuilt from the OCR input"
    )


def test_annotations_json_is_actually_tracked(repo_root):
    """Not ignored is not the same as saved.

    The check above passed for weeks while this file sat untracked -- being
    absent from .gitignore does nothing if nobody ever ran `git add`. One
    `git clean -fdx` would have taken it.
    """
    book = "books/kalikapurana"
    r = subprocess.run(["git", "ls-files", "--error-unmatch",
                        f"{book}/annotations.json"],
                       cwd=repo_root, capture_output=True)
    assert r.returncode == 0, (
        "annotations.json exists but is not tracked -- commit it; it is "
        "hand-made and cannot be rebuilt from the OCR input"
    )


def test_registry_is_tracked(repo_root):
    """blocks.json is committed, per the Cloudflare hosting design (R1).

    It now carries parsed_content -- the baseline every human edit diverges
    from. Ignoring it would let a re-ingest change that baseline invisibly,
    underneath annotations that no longer match what they were written against.
    """
    book = "books/kalikapurana"
    assert not _ignored(repo_root, f"{book}/blocks.json")
    r = subprocess.run(["git", "ls-files", "--error-unmatch", f"{book}/blocks.json"],
                       cwd=repo_root, capture_output=True)
    assert r.returncode == 0, "blocks.json exists but is not tracked -- commit it"


def test_scan_output_is_still_ignored(repo_root):
    """The rendered page images stay out: large, binary, and rebuildable."""
    assert _ignored(repo_root, "books/kalikapurana/_scan/page-1.png")
    assert _ignored(repo_root, "site/index.html")
