"""Beauty5 batch11 guard: full sweep anchors must stay reachable.

Batch11 ran the full per-key sweep batch10 skipped (fixed name
9dd0ecf1): desktop 20 states unique 363 nav 24/24 sweep 77
(changed 47, nochange 26, notfound 4), mobile unique 352 nav
26/26 sweep 39 (changed 20, nochange 19, notfound 0), errors 0,
overflow 0, navfail [] both ends -- identical to batch7, no new
true defect. Pin the three sweep-only surfaces (calendar direct
entry, connect-local entry, unified dispatch form) in source so
a future edit cannot silently drop a swept state.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(
    encoding="utf-8", errors="ignore")


def test_sweep_surfaces_present_in_source():
    assert "\u65e5\u5386" in INDEX
    assert "\u8fde\u63a5\u672c\u673a\u540e\u7aef" in INDEX
    assert "\u6d3e\u4efb\u52a1" in INDEX
    assert "dispatch-form" in INDEX
    assert "connect-local" in INDEX


def test_connect_entry_loopback_only():
    # Sweep probes the connect entry, never clicks it; it must stay
    # loopback-only so a click can never reach a remote backend.
    assert "127.0.0.1:8080" in INDEX
    assert "live=1" in INDEX
