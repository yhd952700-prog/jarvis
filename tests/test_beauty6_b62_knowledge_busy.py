"""beauty6-b62 guards: knowledge acts must not double-fire.

Island knowledge buttons are disabled while snap.busy, but the file
upload/import labels are not, and host knRun only set st.kn.busy
without ever checking it: picking a file twice (or any bridge caller
re-entering while busy) fired duplicate ingest jobs, duplicate
enterprise documents/memories, duplicate grants/categories and
duplicate imports. Host is the sole authority: knRun drops re-entry
while an act is in flight and releases on settle (existing clears).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _knrun(src):
    start = src.index("function knRun(label,fn,ok){")
    return src[start:start + 900]


def test_knrun_drops_reentry_while_busy():
    body = _knrun(_host())
    assert "beauty6-b62" in body
    guard = body.index("if(st.kn.busy)")
    call = body.index("fn(JarvisAdapter)")
    assert guard < call
    assert "上一条知识库操作还在处理" in body


def test_knrun_releases_on_settle():
    body = _knrun(_host())
    # success and failure paths both clear busy so next act can run
    assert body.count('st.kn.busy="";') >= 2


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
