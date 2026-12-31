"""heartbeat-check guards (2026-12-27).

Residual heartbeat surfaces: device heartbeat timeout/last_seen/
bindings, routine fire heartbeat + readiness read face, SSE stream
heartbeat ms. Garbage must fail closed: never disable timeout
detection, never prove a device online, never ride repr into
status, never crash the caller.
"""
from __future__ import annotations

import math



def test_device_timeout_env_garbage_never_disables(monkeypatch):
    from src.gateway import device_connection as dc

    for raw, expected in [
        ("inf", 300.0), ("nan", 300.0), ("banana", 300.0),
        ("1e308", 86400.0), ("999999", 86400.0),
        ("10", 60.0), ("-5", 60.0), ("120", 120.0), ("", 300.0),
    ]:
        monkeypatch.setenv(
            "JARVIS_DEVICE_HEARTBEAT_TIMEOUT_SECONDS", raw)
        assert dc.heartbeat_timeout_seconds() == expected, raw


def test_device_last_seen_garbage_is_no_signal():
    from src.gateway import device_connection as dc

    for bad in [float("inf"), float("nan"), True, 10 ** 400,
                "123", {"t": 1}, -5.0, None]:
        assert dc._effective_last_seen(
            {"last_seen_at": bad}, {}) is None, bad
    assert dc._effective_last_seen({"last_seen_at": 123.0}, {}) == 123.0
    # relay candidate judged too; garbage relay does not poison own
    assert dc._effective_last_seen(
        {"last_seen_at": 100.0, "relay_device_id": "r1"},
        {"r1": float("inf")}) == 100.0
    assert dc._effective_last_seen(
        {"relay_device_id": {"token": "x"}}, {}) is None


def test_relay_last_seen_map_bad_entry_does_not_kill_all(monkeypatch):
    from src.gateway import device_connection as dc

    monkeypatch.setattr(
        dc.device_registry, "relay_store_devices",
        lambda: [
            {"last_seen_at": 1.0},
            "junk",
            {"relay_device_id": "a", "last_seen_at": 456.0},
            {"relay_device_id": {"token": "x"}, "last_seen_at": 1.0},
            {"relay_device_id": "b", "last_seen_at": float("nan")},
        ])
    assert dc._relay_last_seen_map() == {"a": 456.0}


def test_bindings_container_identity_never_rides():
    from src.gateway import device_connection as dc

    assert dc.bindings_of(["x"]) == []
    assert dc.bindings_of({"employee_bindings": "alice"}) == []
    out = dc.bindings_of({"employee_bindings": [
        {"agent_id": {"token": "x"}, "space_id": "s"},
        {"agent_id": "bot-1", "space_id": ["s"],
         "bound_by": {"token": "y"}},
        {"agent_id": "bot-2\r\ninjected", "space_id": "s"},
    ]})
    assert out == [{
        "agent_id": "bot-1", "space_id": "",
        "bound_at": None, "bound_by": "",
    }]


def test_evaluate_timeouts_garbage_now_never_transitions(monkeypatch):
    from src.gateway import device_connection as dc

    called = []
    monkeypatch.setattr(
        dc.device_registry, "load",
        lambda: called.append(1) or {"devices": []})
    for bad_now in [float("nan"), float("inf"), "now", {"t": 1}, True]:
        result = dc.evaluate_heartbeat_timeouts(now=bad_now)
        assert result == {"timed_out": [], "notified": []}
    # garbage now falls back to wall clock, still evaluates honestly
    assert called


def test_routine_fire_heartbeat_garbage_never_poisons():
    from src.tasks import routines as r

    saved = dict(r.ROUTINE_FIRE_HEARTBEAT)
    try:
        r.ROUTINE_FIRE_HEARTBEAT.update(
            last_fire_at=None, last_routine_id=None,
            last_status=None, fired_count="banana")
        r.record_routine_fire_heartbeat(
            {"token": "x"}, ["s"], float("nan"))
        hb = r.ROUTINE_FIRE_HEARTBEAT
        assert math.isfinite(hb["last_fire_at"]) and hb["last_fire_at"] > 0
        assert hb["last_routine_id"] == ""
        assert hb["last_status"] == ""
        assert hb["fired_count"] == 1
        r.record_routine_fire_heartbeat("r1", "success", "banana")
        assert r.ROUTINE_FIRE_HEARTBEAT["fired_count"] == 2
        assert r.ROUTINE_FIRE_HEARTBEAT["last_routine_id"] == "r1"
        r.ROUTINE_FIRE_HEARTBEAT["fired_count"] = -9
        r.record_routine_fire_heartbeat("r2", "skipped", 1000.0)
        assert r.ROUTINE_FIRE_HEARTBEAT["fired_count"] == 1
        assert r.ROUTINE_FIRE_HEARTBEAT["last_fire_at"] == 1000.0
    finally:
        r.ROUTINE_FIRE_HEARTBEAT.clear()
        r.ROUTINE_FIRE_HEARTBEAT.update(saved)


def test_stream_heartbeat_ms_garbage_defaults():
    from src.kernels.event import stream_heartbeat_ms

    assert stream_heartbeat_ms(True) == 15000
    assert stream_heartbeat_ms(10 ** 400) == 15000
    assert stream_heartbeat_ms(float("nan")) == 15000
    assert stream_heartbeat_ms({"ms": 5}) == 15000
    assert stream_heartbeat_ms(5000) == 5000
    assert stream_heartbeat_ms("5000") == 5000
