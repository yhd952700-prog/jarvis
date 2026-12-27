"""beauty6-b49 guards: multi-window storage-event sync (30类#26 多窗口).

Defect: the only storage listener handled perf keys; employees (KEY) and
companies (SKEY) written in one window never reached another open window,
so the stale window's next save silently overwrote the newer data.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_storage_sync_listener_covers_employees_and_companies():
    assert "jcStorageSync" in HOST
    assert 'JarvisClean.on(window,"storage",jcStorageSync)' in HOST
    assert "e.key!==KEY&&e.key!==SKEY" in HOST


def test_storage_sync_guards_live_and_bad_shapes():
    # live mode reads the real backend, never local storage state
    assert "if(LIVE||!e||" in HOST
    # malformed / wrong-shape payloads are ignored, current state kept
    assert "Array.isArray(p.employees)" in HOST
    assert "Array.isArray(cs)" in HOST


def test_storage_sync_rerenders_without_echo_write():
    assert "renderAll();renderSpaceList();" in HOST
    # renderAll schedules saveSoon; the sync path must cancel it so the
    # receiving window does not write back and clobber / ping-pong
    assert "clearTimeout(_saveT)" in HOST


def test_storage_sync_clears_stale_selection():
    assert "if(sel&&!emp(sel))sel=" in HOST
    assert "curCo=null" in HOST
