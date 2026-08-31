"""The acceptance criteria must cite tests that exist.

docs/acceptance-criteria.md marks each scenario as pinned (a test enforces it)
or eyes-only (nothing does). That distinction is only useful if the pinned
citations are real -- a renamed or deleted test would otherwise leave the
document claiming coverage it no longer has, which is worse than claiming none.
"""
from __future__ import annotations
import re


def _doc(repo_root) -> str:
    return (repo_root / "docs" / "acceptance-criteria.md").read_text(encoding="utf-8")


def _cited(doc: str) -> set[str]:
    """Test names from `test_file.py::name` and `test_file.py::{a,b}` citations."""
    out = set()
    for m in re.finditer(r"`test_\w+\.py::(?:\{([^}]*)\}|(\w+))`", doc):
        if m.group(1):
            out |= {"test_" + x.strip() for x in m.group(1).split(",") if x.strip()}
        else:
            out.add("test_" + m.group(2))
    return out


def test_every_cited_test_exists(repo_root, pytestconfig):
    doc = _doc(repo_root)
    cited = _cited(doc)
    assert cited, "no citations parsed -- the citation format probably changed"

    found = set()
    for path in (repo_root / "ocrapp" / "tests").glob("test_*.py"):
        found |= set(re.findall(r"^def (test_\w+)", path.read_text(encoding="utf-8"),
                                re.M))
    missing = sorted(cited - found)
    assert not missing, (
        "acceptance-criteria.md cites tests that no longer exist: "
        + ", ".join(missing)
    )


def test_gap_section_survives(repo_root):
    """The eyes-only markers are the point of the document.

    If they are ever all removed, that should be a deliberate act (a browser
    suite landed), not a quiet edit that makes coverage look total.
    """
    doc = _doc(repo_root)
    assert "\U0001f441" in doc, "eyes-only markers gone -- did a browser suite land?"
    assert "Known gaps" in doc
