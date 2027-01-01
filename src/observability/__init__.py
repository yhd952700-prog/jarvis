"""Observability package for Jarvis AI OS.

OpenTelemetry (Apache-2.0) is the sole tracing/metrics authority:
official API/SDK + OTLP exporter + FastAPI instrumentation, wired in
``src.observability.tracing``. The former hand-written OTel-shaped
span/metric models and JSON store were deleted in OSS face 9
(2026-12-31) -- they were a second authority with zero production
callers; spans/metrics truth lives only in the OTel SDK providers.
"""

__all__ = [
    "setup_tracing",
    "setup_metrics",
    "instrument_fastapi_app",
    "instrument_fastapi_app_from_env",
    "get_tracer",
    "get_meter",
    "create_span",
    "end_span",
    "tracing_status",
]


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
    """获取 OTel Tracer 实例"""
    from .tracing import get_tracer as _get_tracer

    return _get_tracer(name)


def get_meter(name: str):
    """获取 OTel Meter 实例"""
    from .tracing import get_meter as _get_meter

    return _get_meter(name)


def create_span(name: str, scope=None, **kwargs):
    """创建真 OTel span（见 tracing.create_span）"""
    from .tracing import create_span as _create_span

    return _create_span(name, scope=scope, **kwargs)


def end_span(span_context, error=None):
    """结束 span（见 tracing.end_span）"""
    from .tracing import end_span as _end_span

    return _end_span(span_context, error=error)


def tracing_status():
    """tracing 状态快照（布尔/类型名，不含端点值）"""
    from .tracing import tracing_status as _tracing_status

    return _tracing_status()
