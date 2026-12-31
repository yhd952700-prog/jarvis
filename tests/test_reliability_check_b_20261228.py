"""reliability-check-b guards (2026-12-28).

Residual shapes after reliability首批/watchdog a-d/span: evil
components container crashing the whole watchdog, future restart
timestamps blocking the bounded budget, stale history presented as
in-window count, tracing observability failures masking business
exceptions / fake entered span after enter failure.
"""
import pytest

from src.reliability.self_heal import Component, SelfHealWatchdog
import src.reliability.tracing as tr


class _EvilList(list):
    def __iter__(self):
        raise RuntimeError("boom-iter")


def _comp(state="ok", restart=None):
    return Component("a", "a", lambda: {"state": state}, restart=restart)


def test_evil_components_container_does_not_crash_watchdog():
    w = SelfHealWatchdog(components=_EvilList([_comp()]))
    report = w.check_once()
    assert report["components"] == []
    # exact list still works and is capped before materializing
    many = [Component(f"c{i}", f"c{i}", lambda: {"state": "ok"})
            for i in range(500)]
    w2 = SelfHealWatchdog(components=many)
    assert len(w2.check_once()["components"]) == 64


def test_future_restart_timestamp_does_not_block_budget():
    now = [1000.0]
    w = SelfHealWatchdog(
        components=[_comp("down", restart=lambda: {"ok": True})],
        clock=lambda: now[0])
    w._restarts["a"] = [999999999.0]
    entry = w.check_once()["components"][0]
    assert entry["action"] == "restarted"
    assert w._restarts["a"] == [1000.0]


def test_stale_history_not_presented_as_in_window():
    now = [10000.0]
    w = SelfHealWatchdog(components=[_comp("ok")], clock=lambda: now[0])
    w._restarts["a"] = [100.0, 200.0, 9900.0]
    entry = w.check_once()["components"][0]
    assert entry["auto_restarts_in_window"] == 1


def test_tracing_exit_log_failure_never_masks_business():
    orig = tr._tracer_logger

    class BadLog:
        def debug(self, *a, **k):
            pass

        def info(self, *a, **k):
            raise RuntimeError("log-boom")

    tr._tracer_logger = BadLog()
    try:
        with pytest.raises(ValueError, match="business"):
            with tr.get_tracer().span("x"):
                raise ValueError("business")
        # clean exit also survives log failure
        with tr.get_tracer().span("y"):
            pass
    finally:
        tr._tracer_logger = orig


def test_tracing_enter_failure_no_fake_span_and_passthrough_soft():
    orig_create = tr._otel.create_span

    class BadCM:
        def __enter__(self):
            raise RuntimeError("otel-boom")

        def __exit__(self, *a):
            return False

    tr._otel.create_span = lambda *a, **k: BadCM()
    try:
        span = tr.get_tracer().span("z")
        with pytest.raises(RuntimeError, match="otel-boom"):
            span.__enter__()
        # retry must try again, not return a fake entered span
        with pytest.raises(RuntimeError, match="otel-boom"):
            span.__enter__()
    finally:
        tr._otel.create_span = orig_create

    span = tr.get_tracer().span("w")

    class BadOtel:
        def set_attribute(self, *a):
            raise RuntimeError("boom")

        def record_exception(self, *a):
            raise RuntimeError("boom")

        def set_status(self, *a):
            raise RuntimeError("boom")

        def add_event(self, *a, **k):
            raise RuntimeError("boom")

        def get_span_context(self):
            raise RuntimeError("boom")

        def is_recording(self):
            raise RuntimeError("boom")

    span.otel_span = BadOtel()
    span.set_attribute("k", "v")
    span.record_exception(ValueError("e"))
    span.set_status(object())
    span.add_event("ev")
    assert span.get_span_context() is None
    assert span.is_recording() is False
