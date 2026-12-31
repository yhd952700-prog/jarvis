"""Observability Module for Jarvis AI OS

Provides:
- Span data model for distributed tracing
- Metric data model for performance monitoring
- Store for persistence and integrity
- Convenience functions
"""

from .models import (
    Span,
    SpanContext,
    AttributeValue,
    ObservabilityEvent,
    Link,
    Resource,
    InstrumentationScope,
    ScopeSpans,
    Metric,
    MetricPoint,
    ResourceMetrics,
    SeverityNumber,
    SpanKind,
    Status,
)

from .store import (
    ObservabilityStore,
    emit_metric,
    emit_span,
    get_observability_store,
)
__all__ = ["Span", "SpanContext", "AttributeValue", "ObservabilityEvent", "Link", "Resource", "InstrumentationScope", "ScopeSpans", "Metric", "MetricPoint", "ResourceMetrics", "SpanKind", "Status", "ObservabilityStore", "emit_metric", "emit_span", "get_observability_store"]


def setup_tracing(
    service_name: str = "jarvis-ai-os",
    otlp_endpoint: str = "http://localhost:4317",
    span_exporter=None,
    span_processor=None,
):
    """设置 OpenTelemetry 链路追踪（真挂 exporter；返回 TracerProvider 或 None）"""
    from .tracing import setup_tracing as _setup_tracing
    return _setup_tracing(
        service_name=service_name,
        otlp_endpoint=otlp_endpoint,
        span_exporter=span_exporter,
        span_processor=span_processor,
    )


def setup_metrics(
    service_name: str = "jarvis-ai-os",
    otlp_endpoint: str = "http://localhost:4317",
    metric_reader=None,
):
    """设置 OpenTelemetry 指标（真挂 reader；返回 MeterProvider 或 None）"""
    from .tracing import setup_metrics as _setup_metrics
    return _setup_metrics(
        service_name=service_name,
        otlp_endpoint=otlp_endpoint,
        metric_reader=metric_reader,
    )


def instrument_fastapi_app(app, **kwargs):
    """给 FastAPI app 真埋 HTTP 追踪（见 tracing.instrument_fastapi_app）"""
    from .tracing import instrument_fastapi_app as _instrument

    return _instrument(app, **kwargs)


def instrument_fastapi_app_from_env(app):
    """env 门版 HTTP 接线（gateway 启动用；门关零出网零开销）"""
    from .tracing import instrument_fastapi_app_from_env as _instrument

    return _instrument(app)


def get_tracer(name: str):
    """获取 Tracer 实例"""
    from .tracing import get_tracer as _get_tracer
    return _get_tracer(name)


def get_meter(name: str):
    """获取 Meter 实例"""
    from .tracing import get_meter as _get_meter
    return _get_meter(name)


# Convenience exports
Severity = SeverityNumber
