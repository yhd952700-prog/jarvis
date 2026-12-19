"""OpenTelemetry 链路追踪模块 for jarvis AI OS

Provides OpenTelemetry tracing setup with graceful degradation
when optional dependencies are not fully available.

真可用口径（2026-12-17 P0 修复）：
- 依赖真装包时 ``_OTEL_AVAILABLE`` 必须为 True，span 真创建、真导出；
  降级 no-op 只留给依赖真缺失的环境。
- ``setup_tracing`` 真挂 exporter：默认 OTLP（gRPC，``OTEL_EXPORTER_OTLP_PROTOCOL``
  可切 http/protobuf）+ BatchSpanProcessor，Resource 带 service.name；
  测试/嵌入可注入 ``span_exporter``（SimpleSpanProcessor 同步导出）或
  ``span_processor``。
- 生产接线：``OTEL_EXPORTER_OTLP_ENDPOINT`` 已设（且未 ``OTEL_SDK_DISABLED``）
  时，首次 ``get_tracer``/``create_span`` 懒初始化——端点未设则不出网
  （egress 默认关），span 走 OTel 全局 provider（宿主已 set 时尊重宿主）。
"""

import contextlib
import logging
import os
import threading
from typing import Any, Dict, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# Try to import OpenTelemetry components gracefully.
# 注意：opentelemetry-api 1.45.x 没有 ``_logging`` 子模块（logs API 现行名是
# ``_logs``，本模块不用 logs）。此前一行未使用的 ``from opentelemetry import
# _logging`` 让整个导入块在真装包环境也 ImportError，权威 tracing 长期走
# no-op 降级——不要把未用导入塞进这个降级门里。
try:
    from opentelemetry import metrics, trace
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        BatchSpanProcessor,
        SimpleSpanProcessor,
    )
    from opentelemetry.trace import Status, StatusCode

    _OTEL_AVAILABLE = True
    _OTEL_IMPORT_ERROR: str | None = None
except ImportError as e:
    _OTEL_AVAILABLE = False
    _OTEL_IMPORT_ERROR = str(e)


_DEFAULT_SERVICE_NAME = "jarvis-ai-os"
_setup_lock = threading.RLock()
_tracer_provider = None
_meter_provider = None
_env_tracing_attempted = False
_env_metrics_attempted = False


# Tracing utility functions for AI operation tracking
def create_span(name: str, scope: Optional[str] = None, **kwargs):
    """创建一个追踪 span

    Args:
        name: Span 名称
        scope: instrumentation scope 名（模块名）；缺省服务名。适配层
            （如 src.reliability.tracing）传自己的模块名，span 来源可辨。
        **kwargs: 追踪属性（如 ``attributes={...}``，透传给 start_span）

    返回上下文管理器：既可 ``with create_span(...) as span:``（span 真入
    current context，子 span 自动挂父），也可沿用既有契约
    ``span = create_span(...); ...; end_span(span[, error=e])``。
    """
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, returning no-op span context")
        return _NoopSpanContextmanager(name, kwargs.get("attributes", {}))
    # instrumentation scope 是模块名，不是 span 名（此前 get_tracer(name)
    # 把每个 span 名都注册成一个 scope）。
    tracer = get_tracer(scope or _DEFAULT_SERVICE_NAME)
    span = tracer.start_span(name, **kwargs)
    return _SpanContextmanager(span)


def end_span(span_context, error: Optional[BaseException] = None):
    """结束一个 span

    Args:
        span_context: 由 create_span 返回的上下文管理器
        error: 可选的异常。传入时会在 span 上记录异常并把状态标记为 ERROR。

    ``error`` 参数是**必需的兼容面**：``src/ai/employee.py`` 与
    ``src/ai/goal_task_graph.py`` 的失败分支一直调用 ``end_span(span, error=e)``，
    而本函数此前只接受 1 个位置参数，于是**每一条失败路径在收尾时自己先崩**：
    ``TypeError: end_span() got an unexpected keyword argument 'error'``。
    后果不是"少了点可观测性"，而是失败被二次异常顶替 —— 调用方拿到的是一个
    与真实原因无关的 TypeError，真实的 task/provider 错误被吞掉。
    （2026-10-04 实测：goal_task_graph._execute_task_audited 的 except 分支
    100% 抛此 TypeError，而不是返回它自己写好的 {"status":"failed"} 结果。）
    记录异常本身必须容错：可观测性永远不能反过来打断业务路径。
    """
    if span_context is None:
        return
    if error is not None:
        try:
            _record_error(span_context, error)
        except Exception:  # noqa: BLE001 - 可观测性不得抛
            logger.debug("failed to record error on span", exc_info=True)
    try:
        if hasattr(span_context, '__exit__'):
            span_context.__exit__(None, None, None)
    except Exception:  # noqa: BLE001 - 同上，收尾也不得抛
        logger.debug("failed to end span", exc_info=True)


def _record_error(span_context, error: BaseException) -> None:
    """把异常写进 span（record_exception + ERROR 状态 + error.* 属性）。

    同一 span 只记一次：``with`` 块抛错时 __exit__ 已记，调用方再
    ``end_span(span, error=e)`` 不重复记。
    """
    if getattr(span_context, "_error_recorded", False):
        return
    # 裸 span 对象可能不许设属性，记不上标记也不影响记录本身
    with contextlib.suppress(Exception):
        span_context._error_recorded = True
    # _SpanContextmanager 包了一层，真正的 span 在 .span 上。
    target = getattr(span_context, "span", span_context)
    record = getattr(target, "record_exception", None)
    if callable(record):
        record(error)
    setter = getattr(target, "set_attribute", None)
    if callable(setter):
        setter("error.type", type(error).__name__)
        setter("error.message", str(error))
    set_status = getattr(target, "set_status", None)
    if callable(set_status) and _OTEL_AVAILABLE:
        set_status(Status(StatusCode.ERROR, str(error)))


class _SpanContextmanager:
    """Span 上下文管理器封装

    ``__enter__`` 把 span 真挂为 current context（子 span 挂父、日志可取
    trace_id）；不进 ``with``、直接 ``end_span`` 收尾的既有契约同样成立。
    ``__exit__`` 幂等：重复收尾不重复 end。
    """

    def __init__(self, span):
        self.span = span
        self._use_cm = None
        self._ended = False
        self._error_recorded = False

    def __enter__(self):
        if _OTEL_AVAILABLE and self.span is not None:
            # record/status 由 _record_error 统一记，关掉 use_span 的自动记录防重复
            self._use_cm = trace.use_span(
                self.span,
                end_on_exit=False,
                record_exception=False,
                set_status_on_exception=False,
            )
            self._use_cm.__enter__()
        return self.span

    def __exit__(self, exc_type=None, exc=None, tb=None):
        try:
            if exc is not None:
                try:
                    _record_error(self, exc)
                except Exception:  # noqa: BLE001 - 可观测性不得抛
                    logger.debug("failed to record error on span", exc_info=True)
        finally:
            if self._use_cm is not None:
                self._use_cm.__exit__(exc_type, exc, tb)
                self._use_cm = None
            if not self._ended:
                self._ended = True
                if self.span is not None and hasattr(self.span, 'end'):
                    self.span.end()
        return False


class _NoopSpanContextmanager:
    """No-op span context manager when OTel is not available.

    方法面与真 span 对齐（set_attribute/record_exception/set_status/...），
    降级时业务代码照常调用不崩。
    """

    def __init__(self, name: str, attributes: Dict[str, Any]):
        self.name = name
        self.attributes = attributes
        self.span = self
        self._error_recorded = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def set_attribute(self, key, value):
        self.attributes[key] = value

    def set_attributes(self, attributes):
        self.attributes.update(attributes or {})

    def add_event(self, *args, **kwargs):
        pass

    def record_exception(self, *args, **kwargs):
        pass

    def set_status(self, *args, **kwargs):
        pass

    def end(self, *args, **kwargs):
        pass

    def get_span_context(self):
        return None

    def is_recording(self):
        return False


class AISpanAttributes:
    """AI 操作追踪属性类

    可直接通过类属性访问预定义键：
    - AISpanAttributes.GOAL_ID -> "goal_id"
    - AISpanAttributes.TASK_ID -> "task_id"
    - AISpanAttributes.MODEL_NAME -> "model_name"
    - AISpanAttributes.OPERATION_TYPE -> "operation_type"

    也可实例化并传入自定义属性：
    - attrs = AISpanAttributes(goal_id="my-goal", extra="value")
    """

    GOAL_ID = "goal_id"
    TASK_ID = "task_id"
    MODEL_NAME = "model_name"
    OPERATION_TYPE = "operation_type"
    AGENT_TYPE = "agent_type"
    AGENT_TASK = "agent_task"

    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


def get_AISpanInstance(**kwargs):
    """创建 AISpanAttributes 实例的便捷函数

    用法：attrs = get_AISpanInstance(goal_id="my-goal")
    """
    return AISpanAttributes(**kwargs)


def track_ai_operation(operation_type: str, model: Optional[str] = None,
                       duration_ms: Optional[float] = None, **kwargs):
    """追踪 AI 操作指标

    Args:
        operation_type: 操作类型 (e.g., 'completion', 'embedding', 'classification')
        model: 使用的模型名称
        duration_ms: 耗时 (ms)
        **kwargs: 额外属性
    """
    if not _OTEL_AVAILABLE:
        logger.debug(f"OTel not available, skipping AI operation tracking: {operation_type}")
        return

    meter = get_meter(_DEFAULT_SERVICE_NAME)
    if meter is None:
        return

    # Record model call count
    model_count = meter.create_counter(
        "jarvis_model_calls_total",
        description="模型调用计数",
        unit="1",
    )
    model_count.add(1, {"operation": operation_type, "model": model or "unknown"})

    # Record latency if provided
    if duration_ms is not None:
        model_latency = meter.create_histogram(
            "jarvis_model_call_latency_ms",
            description="模型调用延迟 (ms)",
            unit="ms",
        )
        model_latency.record(duration_ms, {"operation": operation_type, "model": model or "unknown"})


# --- Tracer / Meter / Setup (graceful degradation) ---------------------------
# These are referenced by observability/__init__.py (get_tracer/get_meter/
# setup_tracing/setup_metrics) and by src/gateway/main.py.


class _NoopTracer:
    """No-op tracer used when OpenTelemetry is unavailable."""

    def start_span(self, name, *args, **kwargs):
        return _NoopSpanContextmanager(name, kwargs.get("attributes", {}))

    def start_as_current_span(self, name, *args, **kwargs):
        return _NoopSpanContextmanager(name, kwargs.get("attributes", {}))


def _otlp_exporter(kind: str, endpoint: str):
    """按 OTEL_EXPORTER_OTLP_PROTOCOL 建 OTLP exporter（默认 gRPC）。

    kind: "traces" | "metrics"。http/protobuf 时端点无路径则补 /v1/<kind>
    （HTTP exporter 对 endpoint 原样使用，不自动补路径）。
    """
    protocol = os.environ.get("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc").strip().lower()
    if protocol.startswith("http"):
        if not urlparse(endpoint).path.strip("/"):
            endpoint = endpoint.rstrip("/") + f"/v1/{kind}"
        if kind == "traces":
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter,
            )

            return OTLPSpanExporter(endpoint=endpoint)
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
            OTLPMetricExporter,
        )

        return OTLPMetricExporter(endpoint=endpoint)
    if kind == "traces":
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )

        return OTLPSpanExporter(endpoint=endpoint)
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import (
        OTLPMetricExporter,
    )

    return OTLPMetricExporter(endpoint=endpoint)


def _env_endpoint() -> str | None:
    """环境配置的 OTLP 端点；未设或 OTEL_SDK_DISABLED 时为 None（不出网）。"""
    if os.environ.get("OTEL_SDK_DISABLED", "").strip().lower() in ("1", "true", "yes"):
        return None
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    return endpoint or None


def setup_tracing(
    service_name: str = _DEFAULT_SERVICE_NAME,
    otlp_endpoint: str = "http://localhost:4317",
    span_exporter=None,
    span_processor=None,
):
    """Set up OpenTelemetry tracing（真挂 exporter；不可用时 graceful no-op）。

    默认：OTLP exporter（``otlp_endpoint``）+ BatchSpanProcessor。
    注入 ``span_exporter`` 时用 SimpleSpanProcessor 同步导出（测试
    in-memory exporter 即走此路）；注入 ``span_processor`` 时原样挂载。
    返回建好的 TracerProvider（降级/失败返回 None）。
    重复调用会 shutdown 旧 provider 并换新。
    """
    global _tracer_provider
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, skipping tracing setup")
        return None
    try:
        provider = TracerProvider(
            resource=Resource.create({"service.name": service_name})
        )
        if span_processor is not None:
            provider.add_span_processor(span_processor)
        elif span_exporter is not None:
            provider.add_span_processor(SimpleSpanProcessor(span_exporter))
        else:
            provider.add_span_processor(
                BatchSpanProcessor(_otlp_exporter("traces", otlp_endpoint))
            )
    except Exception as e:  # noqa: BLE001 - 可观测性不得打断业务
        logger.warning("Tracing setup failed: %s", e)
        return None
    with _setup_lock:
        old, _tracer_provider = _tracer_provider, provider
        # 全局 provider 只设一次：宿主/先前 setup 已设 SDK provider 时不覆盖
        # （OTel 会警告且忽略），本模块 get_tracer 始终走 _tracer_provider。
        if not isinstance(trace.get_tracer_provider(), TracerProvider):
            trace.set_tracer_provider(provider)
    if old is not None and old is not provider:
        try:
            old.shutdown()
        except Exception:  # noqa: BLE001
            logger.debug("old tracer provider shutdown failed", exc_info=True)
    return provider


def setup_metrics(
    service_name: str = _DEFAULT_SERVICE_NAME,
    otlp_endpoint: str = "http://localhost:4317",
    metric_reader=None,
):
    """Set up OpenTelemetry metrics（真挂 reader；不可用时 graceful no-op）。

    默认：PeriodicExportingMetricReader + OTLP metric exporter。
    注入 ``metric_reader``（如测试 InMemoryMetricReader）时原样挂载。
    返回建好的 MeterProvider（降级/失败返回 None）。
    """
    global _meter_provider
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, skipping metrics setup")
        return None
    try:
        if metric_reader is None:
            from opentelemetry.sdk.metrics.export import (
                PeriodicExportingMetricReader,
            )

            metric_reader = PeriodicExportingMetricReader(
                _otlp_exporter("metrics", otlp_endpoint)
            )
        provider = MeterProvider(
            metric_readers=[metric_reader],
            resource=Resource.create({"service.name": service_name}),
        )
    except Exception as e:  # noqa: BLE001 - 可观测性不得打断业务
        logger.warning("Metrics setup failed: %s", e)
        return None
    with _setup_lock:
        old, _meter_provider = _meter_provider, provider
        if not isinstance(metrics.get_meter_provider(), MeterProvider):
            metrics.set_meter_provider(provider)
    if old is not None and old is not provider:
        try:
            old.shutdown()
        except Exception:  # noqa: BLE001
            logger.debug("old meter provider shutdown failed", exc_info=True)
    return provider


def _maybe_setup_from_env(signal: str) -> None:
    """OTEL_EXPORTER_OTLP_ENDPOINT 已设时懒初始化该信号（各一次）。

    端点未设/被禁用则什么都不做且不标记已尝试（环境后设仍可生效）；
    初始化失败只试一次，不在热路径反复重试。tracing/metrics 各自懒初始化，
    只用 tracer 不会白起 metrics reader 线程。
    """
    global _env_tracing_attempted, _env_metrics_attempted
    if not _OTEL_AVAILABLE:
        return
    if signal == "traces" and (_tracer_provider is not None or _env_tracing_attempted):
        return
    if signal == "metrics" and (_meter_provider is not None or _env_metrics_attempted):
        return
    endpoint = _env_endpoint()
    if endpoint is None:
        return
    service_name = os.environ.get("OTEL_SERVICE_NAME", "").strip() or _DEFAULT_SERVICE_NAME
    with _setup_lock:
        if signal == "traces" and _tracer_provider is None and not _env_tracing_attempted:
            _env_tracing_attempted = True
            setup_tracing(service_name=service_name, otlp_endpoint=endpoint)
        if signal == "metrics" and _meter_provider is None and not _env_metrics_attempted:
            _env_metrics_attempted = True
            setup_metrics(service_name=service_name, otlp_endpoint=endpoint)


def get_tracer(name: str = _DEFAULT_SERVICE_NAME):
    """Get a Tracer instance (no-op fallback if OTel is unavailable)."""
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, returning no-op tracer")
        return _NoopTracer()
    _maybe_setup_from_env("traces")
    if _tracer_provider is not None:
        return _tracer_provider.get_tracer(name)
    return trace.get_tracer(name)


def get_meter(name: str = _DEFAULT_SERVICE_NAME):
    """Get a Meter instance (None fallback if OTel is unavailable)."""
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, returning no meter")
        return None
    _maybe_setup_from_env("metrics")
    if _meter_provider is not None:
        return _meter_provider.get_meter(name)
    return metrics.get_meter(name)


def current_trace_id() -> Optional[str]:
    """OTel current span 的 trace_id（32 位 hex）；无有效 span 时 None。

    供日志/审计的 correlation 透传读真 span 上下文（src.ai.observability
    TraceContext 缺省走此路），调用方不必直接 import opentelemetry。
    """
    if not _OTEL_AVAILABLE:
        return None
    try:
        span_context = trace.get_current_span().get_span_context()
    except Exception:  # noqa: BLE001 - 可观测性不得抛
        return None
    if span_context is None or not span_context.is_valid:
        return None
    return format(span_context.trace_id, "032x")


def tracing_status() -> Dict[str, Any]:
    """tracing 状态快照，供诊断 API 读（/v1/ready/subsystems 等）。

    只报布尔/类型名，不报端点值等配置内容。``provider_configured`` 指
    本模块已建 TracerProvider（setup_tracing 或 env 懒接线）；未建时 span
    走 OTel 全局 provider（宿主已 set 时尊重宿主，``global_provider`` 报
    其类型名），端点未设默认不出网。
    """
    status: Dict[str, Any] = {
        "available": _OTEL_AVAILABLE,
        "provider_configured": _tracer_provider is not None,
        "provider_type": type(_tracer_provider).__name__ if _tracer_provider else None,
        "endpoint_configured": _env_endpoint() is not None,
        "sdk_disabled": os.environ.get("OTEL_SDK_DISABLED", "").strip().lower()
        in ("1", "true", "yes"),
        "service_name": os.environ.get("OTEL_SERVICE_NAME", "").strip()
        or _DEFAULT_SERVICE_NAME,
    }
    if _OTEL_AVAILABLE:
        status["global_provider_type"] = type(trace.get_tracer_provider()).__name__
    if _OTEL_IMPORT_ERROR:
        status["import_error"] = _OTEL_IMPORT_ERROR
    return status


def shutdown_tracing() -> None:
    """Flush+shutdown 本模块建的 tracer/meter provider 并清状态（测试/关机用）。

    OTel 全局 provider 一经 set 不可 unset；清掉本模块引用后 get_tracer
    回落全局 provider，不崩。
    """
    global _tracer_provider, _meter_provider
    global _env_tracing_attempted, _env_metrics_attempted
    with _setup_lock:
        tracer_provider, _tracer_provider = _tracer_provider, None
        meter_provider, _meter_provider = _meter_provider, None
        _env_tracing_attempted = False
        _env_metrics_attempted = False
    for provider in (tracer_provider, meter_provider):
        if provider is not None:
            try:
                provider.shutdown()
            except Exception:  # noqa: BLE001
                logger.debug("provider shutdown failed", exc_info=True)
