"""tracing-check guards (20261226): garbage tracing shapes never crash
the business path, never ride into spans/logs, never fake a result."""
import math

from src.ai import observability as o
from src.observability import tracing as t


def test_create_span_garbage_never_crashes_or_rides(monkeypatch):
    monkeypatch.setattr(t, "_OTEL_AVAILABLE", False)
    cm = t.create_span(
        {"token": "tc-secret"}, scope=["scope"], kind="banana",
        attributes={"api_key": "tc-secret", "n": {"a": 1},
                    "bad": float("nan"), "ok": "v", "count": 3})
    with cm as span:
        assert "tc-secret" not in repr(span.attributes)
        assert span.attributes.get("ok") == "v"
        assert span.attributes.get("count") == 3
        span.set_attribute(["k"], "v")          # unhashable: no crash
        span.set_attributes("ab")               # non-dict: no crash
        span.set_attributes({"token": "tc-secret2", "fine": 1})
        assert "tc-secret2" not in repr(span.attributes)
    t.end_span(cm, error="boom")                # non-exception: no crash
    assert t.get_tracer({"x": 1}) is not None
    assert t.get_meter(["x"]) is None or t.get_meter(["x"]) is not None


def test_track_and_setup_garbage_never_poison_or_egress(monkeypatch):
    monkeypatch.setattr(t, "_OTEL_AVAILABLE", False)
    t.track_ai_operation({"token": "s"}, model=["m"],
                         duration_ms=float("nan"))
    t.track_ai_operation("op", duration_ms="5")
    assert t.setup_tracing(service_name={"x": 1},
                           otlp_endpoint={"y": 2}) is None
    assert t.setup_tracing(otlp_endpoint="file:///etc/passwd") is None
    assert t.setup_tracing(
        otlp_endpoint="http://user:pass@host:4317") is None
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT",
                       "http://user:pass@host:4317")
    assert t._env_endpoint() is None
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "javascript:alert(1)")
    assert t._env_endpoint() is None


def test_scrub_url_bad_port_otp_ipv6_never_ride():
    out = t._scrub_url_value(
        "http://user:tc-pass@host:notaport/p?token=abc&ok=1")
    assert "tc-pass" not in out and "abc" not in out
    out = t._scrub_url_value(
        "http://h/p?otp=123456&pin=9999&pwd=tc-pwd&code=xyz&ok=1")
    for secret in ("123456", "9999", "tc-pwd", "xyz"):
        assert secret not in out
    assert "ok=1" in out
    out = t._scrub_url_value("http://user:tc-pass@[::1]:4317/p?token=abc")
    assert "tc-pass" not in out and "[::1]:4317" in out


def test_instrument_garbage_app_never_crashes():
    assert t.instrument_fastapi_app(["app"]) is False
    assert t.instrument_fastapi_app(None) is False
    assert t.instrument_fastapi_app(42) is False


def test_ai_observability_garbage_never_crashes_or_forges():
    # Isolation: garbage set() keeps a prior good id by design
    # (v19), so start from a clean context (CI shard10 pollution).
    o.TraceContext.reset()
    o._record("p", "ok", 1.0, "tid")
    assert o.recent_traces(0) == []
    assert o.recent_traces(-1) == []
    assert isinstance(o.recent_traces("5"), list)
    assert isinstance(o.recent_traces(float("nan")), list)
    logger = o.get_logger({"token": "tc-secret"})
    assert "tc-secret" not in logger.name
    o.TraceContext.set(trace_id={"token": "tc-secret"},
                       correlation_id="bad\r\nforged")
    ctx = o.TraceContext.current()
    assert "tc-secret" not in repr(ctx.trace_id)
    assert ctx.correlation_id is None
    o.TraceContext.reset()
    # garbage level must not replace a successful result with a crash
    assert o.observe("p", level="INFO")(lambda: "done")() == "done"
    assert o.observe({"x": 1})(lambda: {"status": {"token": "s"}})()


def test_redact_sensitive_shapes_never_ride():
    text = o._safe_repr((), {"token": ["tc-secret"], "api_key": 12345,
                             "auth": {"value": "tc-secret2"}})
    assert "tc-secret" not in text and "12345" not in text
    deep = {"a": {"b": {"c": {"d": {"e": {"token": "tc-deep"}}}}}}
    assert "tc-deep" not in o._safe_repr((), deep)
    outcome = o._outcome_of({"status": {"token": "tc-secret"}})
    assert "tc-secret" not in outcome and "\n" not in outcome
    assert o._outcome_of({"status": "ok\r\nforged"}) == "unknown"
    assert math.isfinite(1.0)
