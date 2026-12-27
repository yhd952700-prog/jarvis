"""beauty6-b61 guards: task mutating acts must not double-fire.

Task island row/market/board buttons (retry / takeover / confirm
cancel / market claim / auto-assign / request-send-approval /
reassign / set-status / batch cancel) had no in-flight guard in
island or host, and host taskBridge fired the async adapter call on
every click: double-clicking retry re-ran a task twice, double
request-send built duplicate send approvals, double market claim
raced two claims. Dispatch/inquiry/workflow-save already have
island busy guards and are not re-done. Host is the sole authority:
taskGuard drops re-entry per act+target while in flight and
taskDone releases on settle.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARDED = [
    'taskGuard("retry:"+id)',
    'taskGuard("takeover:"+id)',
    'taskGuard("cancel:"+id)',
    'taskGuard("inquirySend:"+id)',
    'taskGuard("marketClaim:"+taskId)',
    'taskGuard("marketAuto:"+taskId)',
    'taskGuard("reassign:"+id+":"+employeeId)',
    'taskGuard("setStatus:"+id+":"+status)',
    'taskGuard("batchCancel")',
]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_task_inflight_guard_exists():
    src = _host()
    assert "var taskInFlight={};" in src
    assert "function taskGuard(key)" in src
    assert "function taskDone(key)" in src
    assert "beauty6-b61" in src


def test_mutating_acts_guarded_and_released():
    src = _host()
    for call in GUARDED:
        assert call in src, call
    # every guarded act releases on settle
    assert src.count("taskDone(") >= len(GUARDED) + 1


def test_readonly_and_island_busy_acts_not_blocked():
    src = _host()
    for call in ['taskGuard("detail', 'taskGuard("assign',
                 'taskGuard("inquiryCreate', 'taskGuard("workflow']:
        assert call not in src, call


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
