"""Fix batch K2 guards (connected 4,5,6, 2026-12-26).

4 health must not die with event loop (already pure-memory
bounded probe; guard pins it). 5 failing background calls wired
or stopped: federation has no backend route, rss/mail need a
Space -- no silent 404/422 polling. 6 permission/approval lines
show last known, not long 同步中… on every refresh/switch.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")
HEALTH = (ROOT / "src/gateway/health.py").read_text(encoding="utf-8")


def test_k2_health_probe_pure_memory_bounded():
    assert "纯内存路径" in HEALTH
    assert "_PROBE_TIMEOUT_SECONDS = 2.0" in HEALTH
    assert "_PROBE_TIMEOUT_SECONDS" in HEALTH


def test_k2_no_dead_background_calls():
    # federation: no backend route exists; stop calling it
    assert "/v1/federation/status" not in INDEX
    assert "A.opsFederation()" not in HOST
    assert "尚未接通" in HOST
    # rss/mail are Space-scoped: no Space, no request
    assert "rssNoSpace" in HOST
    assert "mailNoSpace" in HOST
    assert "先选一个空间" in HOST
    # subsystems 503 report is the real state, not a failure
    assert "e.status===503" in INDEX


def test_k2_permission_lines_last_known():
    # refresh keeps last known values instead of resetting
    assert "permLastKnown" in INDEX
    assert "同步中…" in INDEX  # ci55 perm last-known fallback wording
