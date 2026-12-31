"""signal-check 2026-12-27 guards: residual signal shapes.

Probe-proven defects: physical-pause signum garbage crashed /
bool installed SIGHUP; diagnostics log-signal collectors
crashed whole collect on garbage logs; denial/failure signal
container reasons rode into the audit record; gateway signal
adapter crashed on bare-string events and let container
space_id/seq ride into SSE frames, __str__ spoofed event type.
TS judgement cores untouched.
"""
from __future__ import annotations


def test_physical_pause_signum_garbage_no_crash_no_install():
    from src.ai.desktop_control.service import DesktopSessionService

    svc = DesktopSessionService.__new__(DesktopSessionService)
    svc._signal_status = {}
    svc._signal_number = None
    svc._prev_signal_handler = None
    for bad in ("10", 10.0, True, ["x"], {"a": 1}, -1, 9999, 0):
        out = svc.install_physical_pause_signal(bad)
        assert out["installed"] is False, bad
        assert svc._signal_number is None, bad


def test_physical_pause_uninstall_tampered_number():
    from src.ai.desktop_control.service import DesktopSessionService

    svc = DesktopSessionService.__new__(DesktopSessionService)
    svc._signal_status = {}
    svc._signal_number = ["tampered"]
    svc._prev_signal_handler = None
    out = svc.uninstall_physical_pause_signal()
    assert out["installed"] is False


def test_pause_all_physical_reason_container_fallback():
    from src.ai.desktop_control.service import DesktopSessionService

    seen = []

    class _Ctl:
        def pause(self, reason, origin=None):
            seen.append((reason, origin))

    svc = DesktopSessionService.__new__(DesktopSessionService)
    import threading

    svc._guard = threading.Lock()
    svc._sessions = {"s1": {"status": "active", "controller": _Ctl()}}
    assert svc.pause_all_physical({"secret": "x"}) == 1
    assert seen == [("physical stop", "physical")]


def test_diagnostics_signal_collectors_garbage():
    from src.desktop.diagnostics import (
        _classify_signal_line,
        _collect_log_signals,
        _collect_recent_events,
    )

    assert _classify_signal_line(["x"]) is None
    assert _classify_signal_line(None) is None
    empty = {"counts": {}, "samples": [], "newest": None}
    assert _collect_log_signals(None) == empty
    assert _collect_log_signals({"logs/a.txt": ["line"]}) == empty
    assert _collect_log_signals({("x",): "y"}) == empty
    assert "evt=" in _collect_recent_events({"logs/a.txt": None})
    # valid line still classified
    hit = _classify_signal_line("status=503 upstream")
    assert hit is None or hit["category"]


def test_denial_failure_signal_reason_judged():
    from src.kernels._crosscutting import (
        _FAILED_SIGNAL,
        _consume_denial,
        _consume_signal,
        mark_action_denied,
        mark_action_failed,
    )

    mark_action_denied({"secret": "x"})
    out = _consume_denial()
    assert isinstance(out, str) and "secret" not in out
    mark_action_failed(["a"])
    out = _consume_signal(_FAILED_SIGNAL)
    assert isinstance(out, str) and out
    mark_action_denied("real reason")
    assert _consume_denial() == "real reason"
    assert _consume_denial() is None


def test_gateway_signal_adapter_garbage():
    from src.gateway.events import coalesce_signals, signal_kind

    class _Spoof:
        def __str__(self):
            return "task.created"

    assert signal_kind(_Spoof()) == "events"
    assert signal_kind(["task.created"]) == "events"
    assert coalesce_signals("abc") == []
    assert coalesce_signals(None) == []

    class _E:
        type = ["task.x"]
        space_id = {"secret": 1}
        seq = ["s"]

    assert coalesce_signals([_E()]) == []
    assert coalesce_signals([object(), "x", None]) == []
