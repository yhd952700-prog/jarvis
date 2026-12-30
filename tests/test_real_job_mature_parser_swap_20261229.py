"""wiring116: bib/ris/ipynb hand parsers replaced by mature OSS.

bibtexparser (MIT), rispy (MIT), nbformat (BSD-3-Clause) are the
single parsing authority per face; the hand-rolled regex/JSON
counters are deleted, not kept as fallback.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_three_faces_use_mature_parser_no_hand_regex():
    bib = (ROOT / "src/documents/bib_job.py").read_text(encoding="utf-8")
    ris = (ROOT / "src/documents/ris_job.py").read_text(encoding="utf-8")
    ipynb = (ROOT / "src/documents/ipynb_job.py").read_text(encoding="utf-8")
    assert "import bibtexparser" in bib and "parse_string" in bib
    assert "import rispy" in ris and "rispy.loads" in ris
    assert "import nbformat" in ipynb and "nbformat.reads" in ipynb
    for src in (bib, ris):
        assert "import re" not in src and "re.findall" not in src
    assert "json.loads" not in ipynb


def test_deps_declared_in_pyproject():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"bibtexparser>=', '"rispy>=', '"nbformat>='):
        assert dep in text, dep
