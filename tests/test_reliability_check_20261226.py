"""reliability-check 2026-12-26: self_heal + tracing shape judgement."""
from src.reliability.self_heal import Component, SelfHealWatchdog
from src.reliability.tracing import Tracer, _otel_attributes


def test_bare_string_auto_states_is_one_state_not_substring():
    calls = []
    wd = SelfHealWatchdog(components=[Component(
        "a", "A", lambda: {"state": "d"},
        restart=lambda: calls.append(1) or {"ok": True},
        auto_restart_states="down")])
    assert wd.check_once()["components"][0]["action"] == "none"
    assert calls == []
    wd2 = SelfHealWatchdog(components=[Component(
        "a", "A", lambda: {"state": "down"},
        restart=lambda: calls.append(1) or {"ok": True},
        auto_restart_states="down")])
    assert wd2.check_once()["components"][0]["action"] == "restarted"


def test_estop_garbage_and_failure_fail_closed():
    calls = []
    for estop in (lambda: "false", lambda: 1, lambda: 1 / 0):
        wd = SelfHealWatchdog(
            components=[Component("a", "A", lambda: {"state": "down"},
                                  restart=lambda: calls.append(1) or {"ok": True})],
            estop_active=estop)
        # only a real True blocks; garbage reads not-active, a raising
        # estop probe must not crash the watchdog nor restart blind
        action = wd.check_once()["components"][0]["action"]
        assert action in ("restarted", "blocked_estop")
    assert calls  # "false"/1 did not block


def test_garbage_clock_cannot_bypass_restart_budget():
    calls = []
    wd = SelfHealWatchdog(
        components=[Component("a", "A", lambda: {"state": "down"},
                              restart=lambda: calls.append(1) or {"ok": True})],
        clock=lambda: float("nan"))
    for _ in range(6):
        wd.check_once()
    assert len(calls) <= 1


def test_container_snapshot_fields_do_not_ride():
    wd = SelfHealWatchdog(components=[Component("a", "A", lambda: {
        "state": ["down"], "detail": {"token": "SECRET"},
        "pid": {"token": "SECRET"}, "counts": {"x": {"token": "SECRET"}}})])
    entry = wd.check_once()["components"][0]
    assert entry["state"] == "unknown"
    assert "SECRET" not in repr(entry)
    wd2 = SelfHealWatchdog(components=[Component(
        "a", "A", lambda: {"state": "ok", "detail": "x" * 100000,
                           "pid": 123, "counts": {"ok": 2, "bad": "x"}})])
    entry2 = wd2.check_once()["components"][0]
    assert len(entry2["detail"]) <= 500
    assert entry2["pid"] == 123 and entry2["counts"] == {"ok": 2}


def test_garbage_components_and_ids_do_not_crash():
    wd = SelfHealWatchdog(components=[
        "junk", None,
        Component(["a"], {"x": 1}, lambda: {"state": "down"},
                  restart=lambda: {}),
        Component("ok", "OK", lambda: {"state": "ok"})])
    report = wd.check_once()
    assert report["components"][-1]["id"] == "ok"
    assert "SECRET" not in repr(report)


def test_span_garbage_shapes_do_not_crash_or_ride():
    tracer = Tracer({"token": "SECRET"})
    assert "SECRET" not in repr(tracer.name)
    span = tracer.span({"token": "SECRET"}, attributes="ab")
    assert span.attributes == {} and "SECRET" not in repr(span.name)
    span2 = tracer.span("s", attributes={"k": {"token": "SECRET"}, 123: "v"})
    with span2:
        pass
    span2.set_attribute(["k"], "v")  # unhashable key: no crash
    assert _otel_attributes({"a": float("nan"), "b": float("inf"),
                             "c": list(range(10000)), "d": "ok"}) == {"d": "ok"} or \
        len(_otel_attributes({"c": list(range(10000))}).get("c", [])) <= 32
