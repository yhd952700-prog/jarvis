"""beauty6-b60 guards: calendar mutating acts must not double-fire.

Calendar island buttons (create event / CalDAV sync / save wrap-up /
confirm delete / import .ics) had no in-flight guard in island or
host, and host calendarBridge fired the async adapter call on every
click: double-clicking create made duplicate events, double-clicking
save wrap-up created duplicate follow-up tasks. Host is the sole
authority: calGuard drops re-entry per mutating act while in flight
and calDone releases on settle.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTATING = ["calCreate", "calDelete", "caldavSync", "meetWrapSave"]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_calendar_inflight_guard_exists():
    src = _host()
    assert "var calInFlight={};" in src
    assert "function calGuard(act)" in src
    assert "function calDone(act)" in src
    assert "beauty6-b60" in src


def test_mutating_acts_guarded_and_released():
    src = _host()
    for act in MUTATING:
        assert 'if(act==="%s"){if(calGuard(act))return;' % act in src, act
    assert 'if(calGuard("calImport"))return;' in src
    # every guarded act releases on settle (4 acts + import)
    assert src.count("calDone(act)") >= 4
    assert 'calDone("calImport")' in src


def test_readonly_acts_not_blocked():
    src = _host()
    for act in ["calDue", "calExport", "meetUpcoming", "meetGoogle"]:
        assert 'if(act==="%s"){if(calGuard' % act not in src, act


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
