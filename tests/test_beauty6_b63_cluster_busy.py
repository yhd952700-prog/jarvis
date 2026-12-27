"""beauty6-b63 guards: cluster tool acts must not double-fire.

officeRun/dataRun/lifeRun/f16Run/intelRun had no busy state at all:
double-clicking mutating acts (add comment, create e-sign ledger,
register watch, record snapshot, create trip, record quote, set
budget, add health reminder, create/revoke session or key, append
audit record, add experience candidate) fired each twice. Host is
the sole authority: each Run helper drops re-entry while its cluster
act is in flight and releases on settle. Sync throws from fn also
land in the failure message instead of escaping the click handler.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HELPERS = [
    ("function officeRun(label,fn,ok){", "of", "上一条办公操作还在处理"),
    ("function dataRun(label,fn,ok){", "da", "上一条数据操作还在处理"),
    ("function lifeRun(label,fn,ok){", "lf", "上一条生活操作还在处理"),
    ("function f16Run(key,label,fn,ok,needSpace){", "box", "上一条工具操作还在处理"),
    ("function intelRun(label,fn,ok){", "it", "上一条智能辅助操作还在处理"),
]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _body(src, sig):
    start = src.index(sig)
    return src[start:start + 1600]


def test_cluster_runs_drop_reentry_while_busy():
    src = _host()
    for sig, var, msg in HELPERS:
        body = _body(src, sig)
        assert "beauty6-b63" in body, sig
        guard = body.index(f"if({var}.busy)")
        call = body.index("fn(JarvisAdapter")
        assert guard < call, sig
        assert msg in body, sig
        assert f"{var}.busy=label;" in body, sig


def test_cluster_runs_release_on_settle():
    src = _host()
    for sig, var, _msg in HELPERS:
        body = _body(src, sig)
        # success and failure paths both clear busy so next act can run
        assert body.count(f'{var}.busy="";') >= 2, sig


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
