"""span-check guards (2026-12-27): residual span shapes fail-closed."""
from src.reliability.tracing import get_tracer


def test_span_attributes_judged_no_secret_ride():
    s = get_tracer().span("x", attributes={
        "token": "SECRET1", "big": {"a": "SECRET2"},
        "n": float("nan"), "ok": "v"})
    assert "SECRET" not in repr(s.attributes)
    assert s.attributes.get("ok") == "v"
    with s:
        s.set_attribute("password", "SECRET3")
        s.set_attribute({"k": "SECRET4"}, "v")
    assert "SECRET" not in repr(s.attributes)


def test_span_event_exception_status_judged():
    s = get_tracer().span("x")
    with s:
        # garbage must not crash business nor ride
        s.add_event({"secret": "SECRET5"}, attributes={"token": "SECRET6"})
        s.record_exception("notexc SECRET7")
        s.set_status({"secret": "SECRET8"})
        s.add_event("real_event", attributes={"ok": 1})


def test_span_exit_idempotent_and_tamper_safe():
    s = get_tracer().span("y")
    s.__enter__()
    s.__exit__(None, None, None)
    d1 = s.duration
    s.__exit__(None, None, None)
    assert s.duration == d1
    s2 = get_tracer().span("z")
    s2.start = "garbage"
    s2.__exit__(None, None, None)  # must not crash
    assert s2.duration >= 0
    s3 = get_tracer().span("w")
    with s3:
        pass
    assert s3.duration >= 0 and s3.is_recording() is False
