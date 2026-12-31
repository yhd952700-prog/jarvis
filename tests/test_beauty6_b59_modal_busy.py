"""beauty6-b59 guards: apps/skills modal submit buttons must not
double-fire on rapid double-click (30-class dispatch/approval).

run(promise) evaluated the bridge call before any guard could run and
no button disabled while in flight, so double-clicking 添加/连接/撤销/
启用/删除/保存 sent the mutation twice (duplicate account/skill/MCP,
double revoke/enable). run now takes a thunk, drops re-entry while
busy, and every submit button disables while busy.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
FILES = ["apps-island.tsx", "skills-island.tsx"]


def _src(name):
    return (WB / name).read_text(encoding="utf-8")


def test_run_is_thunk_with_busy_reentry_guard():
    for name in FILES:
        src = _src(name)
        assert "run = async (fn: () => Promise<string>)" in src, name
        assert "if (busyRef.current) return;" in src, name
        assert "busyRef.current = true;" in src, name
        assert "busyRef.current = false;" in src, name


def test_no_eager_bridge_call_in_run_sites():
    for name in FILES:
        src = _src(name)
        assert "void run(bridge." not in src, name
        assert "void run(editing" not in src, name
        assert src.count("run(() =>") + src.count("run(\n          () =>") >= 5, name


def test_submit_buttons_disable_while_busy():
    for name in FILES:
        src = _src(name)
        assert src.count("disabled={busy}") >= 5, name


def test_both_entries_in_sync():
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
