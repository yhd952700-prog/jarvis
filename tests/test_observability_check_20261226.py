"""observability-check 20261226 guard: residual observability shapes.

Scope: src/observability/http_latency.py (metrics/tracing judged
by earlier checks). The hand-written span/metric models + JSON
store were deleted in OSS face 9 -- span/metric truth is the
OpenTelemetry SDK alone. Garbage must never crash the request path.
"""
import math

from src.observability import http_latency as hl


def test_http_latency_garbage_never_crashes_or_poisons():
    hl.reset_http_latency()
    try:
        hl.record_http_latency(["/x"], 200, 0.1)       # container endpoint
        hl.record_http_latency("/a", 200, float("nan"))
        hl.record_http_latency("/a", 200, float("inf"))
        hl.record_http_latency("/a", 200, -5)
        hl.record_http_latency("/a", "500", 0.1)       # fabricated status
        hl.record_http_latency("/a", 500.9, 0.1)
        hl.record_http_latency("/a", 200, 0.1)
        snap = hl.http_latency_snapshot()
        assert snap["total_requests"] == 4
        assert snap["by_status"] == {"2xx": 2, "other": 2}
        for summary in snap["endpoints"].values():
            assert all(math.isfinite(v) for v in summary.values())
        assert hl.endpoint_template(
            {"route": type("R", (), {"path": "/a\r\nInjected: 1"})()}
        ) == hl.UNMATCHED_ENDPOINT_LABEL
        assert hl.endpoint_template(
            {"route": type("R", (), {"path": "/v1/goals/{id}"})()}
        ) == "/v1/goals/{id}"
        hl.register_http_metrics_hooks("nope", 42)
        assert hl.http_prometheus_recorder() is None
        assert hl.metric_collector_getter() is None
    finally:
        hl.register_http_metrics_hooks(None, None)
        hl.reset_http_latency()
