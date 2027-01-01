"""Route I/J v25: self-heal watchdog bounded external calls.

Probed before writing: a hung probe blocked check_once indefinitely
(>8s timeout kill) and later components were never checked or
restarted; restart/record/estop callables had the same unbounded
path. Fix: every external callable runs bounded in a daemon thread,
a still-running call for the same key is never duplicated (no thread
pile-up, no double-restart), hung probe reports unknown/timeout,
hung restart consumes budget and reports RestartTimeout, hung estop
fails closed, hung record does not stall the round.
LLM tool-choice/garak remain NOT_VERIFIED.
"""
from __future__ import annotations

import threading
import time

from src.reliability.self_heal import Component, SelfHealWatchdog


def _wd(components, **kw):
    kw.setdefault("probe_timeout_s", 0.2)
    kw.setdefault("restart_timeout_s", 0.2)
    kw.setdefault("record_timeout_s", 0.2)
    return SelfHealWatchdog(components=components, **kw)


def test_hung_probe_does_not_block_later_components():
    hang = threading.Event()
    restarted = []
    wd = _wd([
        Component("a", "A", lambda: (hang.wait(5), {"state": "ok"})[1]),
        Component("b", "B", lambda: {"state": "down"},
                  restart=lambda: restarted.append(1) or {"ok": True}),
    ])
    t0 = time.monotonic()
    report = wd.check_once()
    assert time.monotonic() - t0 < 2.0
    by_id = {c["id"]: c for c in report["components"]}
    assert by_id["a"]["state"] == "unknown"
    assert "超时" in by_id["a"]["detail"]
    assert by_id["b"]["action"] == "restarted"
    assert restarted == [1]
    hang.set()


def test_hung_probe_not_duplicated_next_round():
    hang = threading.Event()
    calls = []
    wd = _wd([Component(
        "a", "A",
        lambda: (calls.append(1), hang.wait(5), {"state": "ok"})[2])])
    wd.check_once()
    t0 = time.monotonic()
    report = wd.check_once()  # in-flight: returns fast, no new probe
    assert time.monotonic() - t0 < 0.15
    assert calls == [1]
    assert report["components"][0]["state"] == "unknown"
    hang.set()


def test_hung_restart_bounded_budget_consumed_no_double():
    hang = threading.Event()
    calls = []
    wd = _wd([Component(
        "b", "B", lambda: {"state": "down"},
        restart=lambda: (calls.append(1), hang.wait(5), {"ok": True})[2])])
    t0 = time.monotonic()
    report = wd.check_once()
    assert time.monotonic() - t0 < 2.0
    entry = report["components"][0]
    assert entry["action"] == "restart_failed"
    assert entry["restart_error"] == "RestartTimeout"
    assert entry["auto_restarts_in_window"] == 1
    report2 = wd.check_once()
    assert report2["components"][0]["action"] == "restart_in_flight"
    assert calls == [1]  # never double-restart while first still runs
    hang.set()


def test_hung_estop_fails_closed():
    hang = threading.Event()
    restarted = []
    wd = _wd(
        [Component("b", "B", lambda: {"state": "down"},
                   restart=lambda: restarted.append(1) or {"ok": True})],
        estop_active=lambda: (hang.wait(5), False)[1])
    t0 = time.monotonic()
    report = wd.check_once()
    assert time.monotonic() - t0 < 2.0
    assert report["components"][0]["action"] == "blocked_estop"
    assert restarted == []
    hang.set()


def test_hung_record_does_not_stall_round():
    hang = threading.Event()
    wd = _wd([Component("b", "B", lambda: {"state": "down"})],
             record=lambda payload: hang.wait(5))
    t0 = time.monotonic()
    report = wd.check_once()
    assert time.monotonic() - t0 < 2.0
    assert report["overall"] == "down"
    assert report["incidents"]
    hang.set()


def test_fast_paths_unchanged_and_garbage_timeouts_default():
    wd = _wd([Component("a", "A", lambda: {"state": "ok"})],
             probe_timeout_s=float("nan"), restart_timeout_s=-1,
             record_timeout_s="x")
    report = wd.check_once()
    assert report["overall"] == "ok"
    assert report["components"][0]["action"] == "none"


def test_probe_exception_still_reported_unknown():
    def boom():
        raise RuntimeError("nope")

    wd = _wd([Component("a", "A", boom)])
    report = wd.check_once()
    assert report["components"][0]["state"] == "unknown"
    assert "RuntimeError" in report["components"][0]["detail"]
