"""other-cluster-a5: _Counter/_local single-authority guard.

Overlap guard test_same_name_classes_zero went red on three private
``_Counter`` HTMLParser classes (creole/textile summaries + textile
job, the latter an exact copy of the textile summary counter), and
24 summary/job modules each copied the same ``_local`` namespace
strip. Pin: no ``_Counter``/``_local`` definitions in src, textile
counting lives only in textile_summary.TextileCounter, and the
namespace strip lives only in xml_parse.local_name.
"""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]

def _defs(pattern):
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(pattern, p.read_text(errors="ignore"), re.M):
            hits.append(str(p.relative_to(ROOT)))
    return sorted(hits)

def test_no_counter_or_local_copies():
    assert _defs(r"^class _Counter\b") == []
    # reminders_cli._local is a time conversion, unrelated; pin tag-strip copies only
    assert _defs(r"^def _local\(tag") == []
    assert _defs(r"^class TextileCounter\b") == ["src/common/textile_summary.py"]
    assert _defs(r"^def local_name\b") == ["src/common/xml_parse.py"]

def test_textile_job_uses_summary_counter():
    t = (ROOT / "src/documents/textile_job.py").read_text()
    assert "from src.common.textile_summary import TextileCounter" in t
    assert "HTMLParser" not in t
