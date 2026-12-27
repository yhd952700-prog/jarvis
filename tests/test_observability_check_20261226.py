"""observability-check 20261226 guard: residual observability shapes.

Scope: src/observability/models.py + store.py + http_latency.py
(metrics/tracing/api_usage judged by earlier checks). Garbage must
never ride into a span/metric/store file or crash the request path,
one bad stored row must not wipe the store, and a metric must
round-trip (Metric.from_dict was missing: any store holding a
metric lost every span on reload).
"""
import json
import math

import pytest

from src.observability import http_latency as hl
from src.observability.models import (
    Metric,
    Resource,
    ScopeSpans,
    Span,
)
from src.observability.store import ObservabilityStore


def test_span_from_dict_garbage_fail_closed():
    assert Span.from_dict(["x"]).name == ""
    span = Span.from_dict({
        "span_id": {"token": "s3cr3t"}, "trace_id": ["t"],
        "name": {"x": 1}, "kind": "banana", "status": "false",
        "attributes": "nope", "start_time": "soon",
        "dropped_attributes_count": "many",
        "parent_span_id": {"token": "x"},
    })
    data = span.to_dict()
    assert isinstance(data["span_id"], str) and "s3cr3t" not in data["span_id"]
    assert isinstance(data["trace_id"], str)
    assert data["name"] == "" and data["kind"] == "internal"
    assert data["status"] == "unspecified" and data["attributes"] == {}
    assert isinstance(data["start_time"], int)
    assert data["dropped_attributes_count"] == 0
    assert data["parent_span_id"] is None
    json.dumps(data, allow_nan=False)


def test_span_set_attribute_judged():
    span = Span(span_id="a", trace_id="b", name="n")
    span.set_attribute(["k"], 1)  # unhashable: no crash, no ride
    span.set_attribute("api_key", "s3cr3t")
    span.set_attribute("count", float("nan"))
    span.set_attribute("ok", 3)
    assert span.attributes.get("api_key") == "REDACTED"
    assert "count" not in span.attributes
    assert span.attributes["ok"] == 3
    assert span.get_attribute(["k"], "d") == "d"


def test_metric_round_trip_and_garbage_observation():
    metric = Metric(name="m1")
    metric.add_observation(1.5, {"region": "hk"})
    metric.add_observation(float("nan"))
    metric.add_observation(float("inf"))
    metric.add_observation("2")
    metric.add_observation(2.0, {"k": {"token": "x"}})
    data = metric.to_dict()
    json.dumps(data, allow_nan=False)
    assert [p["value"] for p in data["double_data_points"]] == [1.5, 2.0]
    assert "token" not in json.dumps(data)
    restored = Metric.from_dict(data)
    assert restored.name == "m1"
    assert [p.value for p in restored.double_data_points] == [1.5, 2.0]
    assert Metric.from_dict("junk").name == "unknown"
    assert Metric.from_dict({"name": {"token": "x"}}).name == "unknown"


def test_scope_and_resource_garbage():
    assert ScopeSpans(scope="nope", spans=["x"]).to_dict()["spans"] == []
    assert Resource(attributes="nope").attributes["service.name"]
    scope = ScopeSpans(scope=None)
    scope.add("junk")
    scope.add(Span(span_id="a", trace_id="b", name="n"))
    assert len(scope.to_dict()["spans"]) == 1


def test_store_metric_round_trip_keeps_spans(tmp_path):
    path = str(tmp_path / "spans.json")
    store = ObservabilityStore(path)
    store.emit_span(Span(span_id="s1", trace_id="t1", name="n1"))
    store.emit_metric(Metric(name="m1"))
    reloaded = ObservabilityStore(path)
    assert list(reloaded._spans) == ["s1"]
    assert list(reloaded._metrics) == ["m1"]


def test_store_tampered_rows_skip_not_wipe(tmp_path):
    path = tmp_path / "spans.json"
    path.write_text(json.dumps({
        "spans": {
            "good": {"span_id": "good", "trace_id": "t", "name": "n"},
            "bad": "junk",
        },
        "metrics": {"m": "junk", "ok": {"name": "ok"}},
        "hash_alg": None,
    }))
    store = ObservabilityStore(str(path))
    assert list(store._spans) == ["good"]
    assert list(store._metrics) == ["ok"]


def test_store_garbage_calls_fail_closed(tmp_path):
    store = ObservabilityStore(str(tmp_path / "spans.json"))
    store.emit_span(Span(span_id="s1", trace_id="t1", name="n1"))
    with pytest.raises(TypeError):
        store.emit_span("nope")
    with pytest.raises(TypeError):
        store.emit_metric("nope")
    with pytest.raises(ValueError):
        ObservabilityStore({"token": "x"})
    assert store.get_span(["x"]) is None
    assert store.get_metric(["x"]) is None
    assert store.list_spans("name") == []
    # Missing attribute key is not a match.
    assert store.list_spans({"attributes": {"color": "red"}}) == []
    assert store.filter_by_time_range("a", "b") == []
    assert store.filter_by_attribute(["k"], 1) == []
    assert store.get_stats()["total_spans"] == 1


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
