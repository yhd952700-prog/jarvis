"""Tests for src.reliability.tracing —— OTel 权威的薄适配（分片 B）。

断言真 span：reliability API 创建的 span 必须经 in-memory exporter 真导出
（此前手写实现只打日志+histogram，无 span 可导出），父子关系、异常状态、
duration histogram 与公开 API 语义保持。
"""
from __future__ import annotations

import time

import pytest

from src.observability import tracing as otel_tracing
from src.reliability import metrics
from src.reliability.tracing import TracingSpan, Tracer, get_tracer

pytestmark = pytest.mark.skipif(
    not otel_tracing._OTEL_AVAILABLE,
    reason=f"opentelemetry 未真装包（降级环境）: {otel_tracing._OTEL_IMPORT_ERROR}",
)


@pytest.fixture
def in_memory_exporter(monkeypatch):
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    exporter = InMemorySpanExporter()
    provider = otel_tracing.setup_tracing(
        service_name="jarvis-test", span_exporter=exporter
    )
    assert provider is not None
    yield exporter
    otel_tracing.shutdown_tracing()


def test_span_is_real_otel_span_and_exports(in_memory_exporter):
    tracer = Tracer()
    before = metrics.histogram("jarvis_span_duration_seconds").sample()
    with tracer.span("work", attributes={"k": "v", "n": 3}) as span:
        assert isinstance(span, TracingSpan)
        assert span.is_recording()
        context = span.get_span_context()
        assert context is not None and context.trace_id != 0
        # 真入 OTel current context：权威层读到的 trace_id 与本 span 一致
        assert otel_tracing.current_trace_id() == format(context.trace_id, "032x")
        time.sleep(0.001)
    after = metrics.histogram("jarvis_span_duration_seconds").sample()
    assert after > before  # duration histogram 语义保留
    assert span.duration > 0

    (exported,) = in_memory_exporter.get_finished_spans()
    assert exported.name == "work"
    assert exported.attributes["k"] == "v"
    assert exported.attributes["n"] == 3
    assert exported.instrumentation_scope.name == "jarvis.reliability"
    assert exported.resource.attributes["service.name"] == "jarvis-test"


def test_nested_spans_parent_child(in_memory_exporter):
    tracer = get_tracer()
    with tracer.span("parent"):
        with tracer.span("child"):
            pass
    finished = {s.name: s for s in in_memory_exporter.get_finished_spans()}
    assert set(finished) == {"parent", "child"}
    assert finished["child"].parent is not None
    assert finished["child"].parent.span_id == finished["parent"].context.span_id
    assert finished["child"].context.trace_id == finished["parent"].context.trace_id


def test_span_does_not_suppress_exceptions_and_marks_error(in_memory_exporter):
    from opentelemetry.trace import StatusCode

    tracer = Tracer()
    with pytest.raises(ValueError, match="kaboom"), tracer.span("boom"):
        raise ValueError("kaboom")

    (exported,) = in_memory_exporter.get_finished_spans()
    assert exported.status.status_code == StatusCode.ERROR
    assert [e.name for e in exported.events] == ["exception"]


def test_get_tracer_returns_shared_instance():
    assert get_tracer() is get_tracer()
    assert get_tracer("jarvis.custom").name == "jarvis.custom"


def test_span_is_reusable_object():
    tracer = Tracer()
    span = tracer.span("named")
    assert isinstance(span, TracingSpan)
    assert span.name == "named"
    assert span.attributes == {}
    assert span.otel_span is None  # 未进入 with 前不创建真 span
    assert span.is_recording() is False


def test_non_otel_attribute_types_kept_locally(in_memory_exporter):
    """非原语属性不喂 SDK、不崩、真 span 照常导出；span-check
    起容器值也不留在 .attributes（secret 容器不得骑行本地面）。"""
    tracer = Tracer()
    payload = {"nested": True}
    with tracer.span("attrs", attributes={"payload": payload, "ok": "yes"}) as span:
        assert "payload" not in span.attributes
        assert span.attributes["ok"] == "yes"
    (exported,) = in_memory_exporter.get_finished_spans()
    assert exported.attributes["ok"] == "yes"
    assert "payload" not in exported.attributes
