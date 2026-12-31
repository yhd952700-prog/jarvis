"""repay4-next38: root user docs must not link to deleted faces.

Deleted packages (src.pipelines, ...) must not linger as markdown links in
root *.md (README/TUTORIAL/...): a reader following the link hits a dead
path and the doc still promises a face that is gone. Every relative
markdown link in a root doc must resolve to an existing file or directory.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = sorted(ROOT.glob("*.md"))
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def test_root_doc_links_resolve():
    bad = []
    for doc in DOCS:
        for link in LINK_RE.findall(doc.read_text(encoding="utf-8")):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            if not (ROOT / link.rstrip("/")).exists():
                bad.append(f"{doc.name}:{link}")
    assert not bad, f"dead links in root docs: {sorted(set(bad))}"


def test_root_docs_present():
    assert DOCS, "no root docs found - guard would pass vacuously"
