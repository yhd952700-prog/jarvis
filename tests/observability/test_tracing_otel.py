"""OTel tracing 真可用回归测试（2026-12-17 P0）。

背景：``src/observability/tracing.py`` 曾有一行未使用的
``from opentelemetry import _logging``，在 opentelemetry-api 1.45.x
（无 ``_logging`` 子模块，logs API 现行名 ``_logs``）下 ImportError，
整个导入块失败、``_OTEL_AVAILABLE=False``，权威 tracing 在真装包环境
也长期走 no-op。本文件证：真装包时可用、span 真创建真导出
（in-memory exporter）、降级路径保留、env 端点懒接线且默认不出网。
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.observability import tracing

pytestmark = pytest.mark.skipif(
    not tracing._OTEL_AVAILABLE,
    reason=f"opentelemetry 未真装包（降级环境）: {tracing._OTEL_IMPORT_ERROR}",
)

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def in_memory_exporter(monkeypatch):
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    exporter = InMemorySpanExporter()
    provider = tracing.setup_tracing(
        service_name="jarvis-test", span_exporter=exporter
    )
    assert provider is not None
    yield exporter
    tracing.shutdown_tracing()


def test_otel_available_when_installed():
    """真装包时降级门必须打开（_logging 坏导入回归）。"""
    import opentelemetry  # noqa: F401 - 装包前提

    assert tracing._OTEL_AVAILABLE is True
    assert tracing._OTEL_IMPORT_ERROR is None


def test_create_span_exports_real_span(in_memory_exporter):
    """既有契约 create_span + end_span：span 真导出，属性/resource 齐全。"""
    span = tracing.create_span(
        "goal.decompose", attributes={tracing.AISpanAttributes.GOAL_ID: "g1"}
    )
    tracing.end_span(span)

    finished = in_memory_exporter.get_finished_spans()
    assert [s.name for s in finished] == ["goal.decompose"]
    exported = finished[0]
    assert exported.attributes["goal_id"] == "g1"
    assert exported.resource.attributes["service.name"] == "jarvis-test"
    assert exported.context.trace_id != 0
    assert exported.context.span_id != 0
    assert exported.instrumentation_scope.name == "jarvis-ai-os"


def test_with_span_parent_child(in_memory_exporter):
    """with 用法 span 真入 current context：子 span 挂父、同 trace。"""
    with tracing.create_span("parent") as parent:
        parent.set_attribute("k", "v")
        with tracing.create_span("child"):
            pass

    finished = {s.name: s for s in in_memory_exporter.get_finished_spans()}
    assert set(finished) == {"parent", "child"}
    assert finished["parent"].attributes["k"] == "v"
    assert finished["child"].parent is not None
    assert finished["child"].parent.span_id == finished["parent"].context.span_id
    assert finished["child"].context.trace_id == finished["parent"].context.trace_id


def test_end_span_error_marks_status_and_exception(in_memory_exporter):
    from opentelemetry.trace import StatusCode

    span = tracing.create_span("task.execute")
    tracing.end_span(span, error=ValueError("boom"))

    (exported,) = in_memory_exporter.get_finished_spans()
    assert exported.status.status_code == StatusCode.ERROR
    assert exported.attributes["error.type"] == "ValueError"
    assert exported.attributes["error.message"] == "boom"
    assert [e.name for e in exported.events] == ["exception"]


def test_with_block_exception_recorded_once(in_memory_exporter):
    from opentelemetry.trace import StatusCode

    span_cm = tracing.create_span("agent.execute")
    with pytest.raises(RuntimeError, match="fail"), span_cm:
        raise RuntimeError("fail")
    # 调用方再 end_span(error=) 收尾不重复记、不崩
    tracing.end_span(span_cm, error=RuntimeError("fail"))

    (exported,) = in_memory_exporter.get_finished_spans()
    assert exported.status.status_code == StatusCode.ERROR
    assert [e.name for e in exported.events] == ["exception"]


def test_setup_metrics_and_track_ai_operation_export(monkeypatch):
    from opentelemetry.sdk.metrics.export import InMemoryMetricReader

    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    reader = InMemoryMetricReader()
    provider = tracing.setup_metrics(
        service_name="jarvis-test", metric_reader=reader
    )
    assert provider is not None
    try:
        tracing.track_ai_operation("completion", model="m1", duration_ms=12.5)
        data = reader.get_metrics_data()
        assert data is not None
        names = {
            metric.name
            for rm in data.resource_metrics
            for sm in rm.scope_metrics
            for metric in sm.metrics
        }
        assert "jarvis_model_calls_total" in names
        assert "jarvis_model_call_latency_ms" in names
    finally:
        tracing.shutdown_tracing()


def test_noop_degradation_path(monkeypatch):
    """依赖真缺失时降级面方法对齐、业务调用不崩。"""
    monkeypatch.setattr(tracing, "_OTEL_AVAILABLE", False)

    assert tracing.setup_tracing() is None
    assert tracing.setup_metrics() is None
    assert tracing.get_meter() is None

    with tracing.create_span("noop.span", attributes={"a": 1}) as span:
        span.set_attribute("b", 2)
        span.record_exception(ValueError("x"))
        span.set_status(None)
        span.add_event("evt")
    span_cm = tracing.create_span("noop.2")
    tracing.end_span(span_cm, error=ValueError("y"))

    tracer = tracing.get_tracer()
    with tracer.start_as_current_span("noop.3") as span:
        span.set_attribute("c", 3)
    tracing.track_ai_operation("completion")  # 不抛


def test_env_lazy_setup_gate(monkeypatch):
    """端点已设才懒初始化且只一次；OTEL_SDK_DISABLED 时不初始化。"""
    calls = []

    class _FakeProvider:
        def get_tracer(self, name):
            return f"tracer:{name}"

    def fake_setup_tracing(service_name, otlp_endpoint):
        calls.append((service_name, otlp_endpoint))
        tracing._tracer_provider = _FakeProvider()
        return tracing._tracer_provider

    monkeypatch.setattr(tracing, "setup_tracing", fake_setup_tracing)
    monkeypatch.setattr(tracing, "_tracer_provider", None)
    monkeypatch.setattr(tracing, "_env_tracing_attempted", False)
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)

    # 端点未设：不出网、不初始化
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    tracing._maybe_setup_from_env("traces")
    assert calls == []

    # 端点已设：懒初始化一次，重复 get_tracer 不再触发
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://tempo:4317")
    assert tracing.get_tracer("svc") == "tracer:svc"
    assert tracing.get_tracer("svc") == "tracer:svc"
    assert calls == [("jarvis-ai-os", "http://tempo:4317")]

    # OTEL_SDK_DISABLED：即使端点已设也不初始化
    calls.clear()
    monkeypatch.setattr(tracing, "_tracer_provider", None)
    monkeypatch.setattr(tracing, "_env_tracing_attempted", False)
    monkeypatch.setenv("OTEL_SDK_DISABLED", "true")
    tracing._maybe_setup_from_env("traces")
    assert calls == []


def _run_fresh_process(code, extra_env):
    env = dict(os.environ)
    env.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)
    env.pop("OTEL_SDK_DISABLED", None)
    env.update(extra_env)
    env["PYTHONPATH"] = str(REPO_ROOT)
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_fresh_process_without_endpoint_creates_no_provider():
    """默认（端点未设）不出网：get_tracer 不建 provider、span 非记录。"""
    result = _run_fresh_process(
        "from src.observability import tracing as t\n"
        "tracer = t.get_tracer()\n"
        "print('available', t._OTEL_AVAILABLE)\n"
        "print('provider', t._tracer_provider)\n"
        "span = tracer.start_span('probe')\n"
        "print('recording', span.is_recording())\n"
        "span.end()\n",
        {},
    )
    assert result.returncode == 0, result.stderr
    assert "available True" in result.stdout
    assert "provider None" in result.stdout
    assert "recording False" in result.stdout


def test_fresh_process_with_endpoint_lazy_wires_provider():
    """端点已设：首次 get_tracer 真建 TracerProvider（OTLP Batch 接线）。"""
    result = _run_fresh_process(
        "from src.observability import tracing as t\n"
        "tracer = t.get_tracer()\n"
        "print('provider', type(t._tracer_provider).__name__)\n"
        "span = tracer.start_span('probe')\n"
        "print('recording', span.is_recording())\n"
        "print('trace_id_nonzero', span.get_span_context().trace_id != 0)\n"
        "span.end()\n"
        "t.shutdown_tracing()\n",
        {"OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4317"},
    )
    assert result.returncode == 0, result.stderr
    assert "provider TracerProvider" in result.stdout
    assert "recording True" in result.stdout
    assert "trace_id_nonzero True" in result.stdout
