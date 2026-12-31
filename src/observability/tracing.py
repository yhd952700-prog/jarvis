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
- HTTP 真接线（2026-12-21 架构补强片 B）：gateway ``get_app`` 启动时调
  ``instrument_fastapi_app_from_env``——同 env 门开才 ``setup_tracing`` +
  ``FastAPIInstrumentor.instrument_app``，请求产生 server span（route/status）；
  门关则不建 provider、不埋点，零出网零每请求开销。敏感头/凭证永不入
  span 属性（capture-headers 被强制关，见 ``_NO_HEADER_CAPTURE``）。
  Opik 只限 LLM 本地评估指标（``src/evaluation/llm_eval.py``，track=False），
  本模块是唯一追踪权威，HTTP span 不双写 Opik。Collector/Jaeger 服务端
  不随包（Hughes 2026-12-21 裁定 H 不装），端点由部署环境自备。
"""
from src.common.policy_value import TRUTHY_WORDS

import contextlib
import logging
import os
import threading
import weakref
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from ..common import span_value as _sv
from ..common import tracing_value as _tv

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
# 已埋点的 FastAPI app（弱引用：app 释放即自动摘除）。重复 setup_tracing
# 换 provider 时据此重埋，shutdown_tracing 据此摘埋点。
_instrumented_apps: "weakref.WeakSet" = weakref.WeakSet()

# 敏感头名单：即使上游将来改 capture 语义，这些头也只许打码不许原样入 span。
_SENSITIVE_HEADERS = [
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api-key",
    "x-auth-token",
    "x-access-token",
]
# 强制零头捕获的哨兵：上游 ASGI 中间件对 capture 列表用 ``or env`` 回落
# （传 [] 等于没传，会去读 OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_*，
# env 点名 authorization 就真把凭证写进 span）。传一个含空格、永不可能是
# 合法 HTTP 头名的哨兵，列表非空堵死 env 回落，又永不匹配真实请求头，
# 于是 span 属性里一个头都没有。勿改成 []/None。
_NO_HEADER_CAPTURE = ["x jarvis header capture disabled"]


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
    # 形状判定（tracing-check）：垃圾名/scope/属性/未知 kwargs 绝不
    # repr 进 span、绝不崩业务路径；属性敏感值打码、容器/NaN 丢弃。
    judged_name = _tv.name(name, "span")
    judged_attrs = _tv.attributes(kwargs.get("attributes"))
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, returning no-op span context")
        return _NoopSpanContextmanager(judged_name, judged_attrs)
    # instrumentation scope 是模块名，不是 span 名（此前 get_tracer(name)
    # 把每个 span 名都注册成一个 scope）。
    try:
        tracer = get_tracer(_sv.name(scope, _DEFAULT_SERVICE_NAME))
        span = tracer.start_span(judged_name, attributes=judged_attrs)
    except Exception:  # noqa: BLE001 - 可观测性不得打断业务
        logger.debug("span creation failed, returning no-op", exc_info=True)
        return _NoopSpanContextmanager(judged_name, judged_attrs)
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
    if isinstance(error, BaseException):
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
        setter("error.message", _tv.error_text(error))
    set_status = getattr(target, "set_status", None)
    if callable(set_status) and _OTEL_AVAILABLE:
        set_status(Status(StatusCode.ERROR, _tv.error_text(error)))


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
        self.name = _tv.name(name, "span")
        self.attributes = _tv.attributes(attributes)
        self.span = self
        self._error_recorded = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def set_attribute(self, key, value):
        self.attributes.update(_tv.attributes({key: value})
                               if isinstance(key, str) else {})

    def set_attributes(self, attributes):
        self.attributes.update(_tv.attributes(attributes))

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
        self.__dict__.update(_tv.attributes(kwargs))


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

    labels = {"operation": _tv.name(operation_type),
              "model": _tv.name(model)}
    judged_duration = _tv.duration_ms_or_none(duration_ms)
    try:
        meter = get_meter(_DEFAULT_SERVICE_NAME)
        if meter is None:
            return
        meter.create_counter(
            "jarvis_model_calls_total",
            description="模型调用计数",
            unit="1",
        ).add(1, labels)
        if judged_duration is not None:
            meter.create_histogram(
                "jarvis_model_call_latency_ms",
                description="模型调用延迟 (ms)",
                unit="ms",
            ).record(judged_duration, labels)
    except Exception:  # noqa: BLE001 - 可观测性不得打断业务
        logger.debug("AI operation tracking failed", exc_info=True)


# --- Tracer / Meter / Setup (graceful degradation) ---------------------------
# These are referenced by observability/__init__.py (get_tracer/get_meter/
# setup_tracing/setup_metrics) and by src/gateway/main.py.


class _NoopTracer:
    """No-op tracer used when OpenTelemetry is unavailable."""

    def start_span(self, name, *args, **kwargs):
        return _NoopSpanContextmanager(name, kwargs.get("attributes"))

    def start_as_current_span(self, name, *args, **kwargs):
        return _NoopSpanContextmanager(name, kwargs.get("attributes"))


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


def _sdk_disabled() -> bool:
    # flag-check-b: shadow true spelling must still disable
    # (ad-hoc table kept exporting); canonical word authority.
    from src.common.env_parse import truthy_in

    return truthy_in(os.environ.get("OTEL_SDK_DISABLED", ""),
                     TRUTHY_WORDS)


def _env_endpoint() -> str | None:
    """环境配置的 OTLP 端点；未设或 OTEL_SDK_DISABLED 时为 None（不出网）。"""
    if _sdk_disabled():
        return None
    # 凭证端点/异 scheme/垃圾端点读无端点：不出网、不骑 exporter。
    return _tv.endpoint_or_none(
        os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", ""))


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
    service_name = _tv.name(service_name, _DEFAULT_SERVICE_NAME)
    if span_processor is None and span_exporter is None:
        judged_endpoint = _tv.endpoint_or_none(otlp_endpoint)
        if judged_endpoint is None:
            logger.warning("Tracing setup refused: invalid OTLP endpoint")
            return None
        otlp_endpoint = judged_endpoint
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
    # 已埋点 app 的 tracer 在埋点时绑定旧 provider；换 provider 后必须
    # 重埋，否则请求 span 全丢进已 shutdown 的旧 provider。
    if _instrumented_apps:
        _reinstrument_apps(provider)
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
    service_name = _tv.name(service_name, _DEFAULT_SERVICE_NAME)
    if metric_reader is None:
        judged_endpoint = _tv.endpoint_or_none(otlp_endpoint)
        if judged_endpoint is None:
            logger.warning("Metrics setup refused: invalid OTLP endpoint")
            return None
        otlp_endpoint = judged_endpoint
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
    service_name = _tv.name(os.environ.get("OTEL_SERVICE_NAME", ""), _DEFAULT_SERVICE_NAME)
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
    judged = _sv.name(name, _DEFAULT_SERVICE_NAME)
    if _tracer_provider is not None:
        return _tracer_provider.get_tracer(judged)
    return trace.get_tracer(judged)


def get_meter(name: str = _DEFAULT_SERVICE_NAME):
    """Get a Meter instance (None fallback if OTel is unavailable)."""
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, returning no meter")
        return None
    _maybe_setup_from_env("metrics")
    judged = _sv.name(name, _DEFAULT_SERVICE_NAME)
    if _meter_provider is not None:
        return _meter_provider.get_meter(judged)
    return metrics.get_meter(judged)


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
        "sdk_disabled": _sdk_disabled(),
        "service_name": _tv.name(
            os.environ.get("OTEL_SERVICE_NAME", ""), _DEFAULT_SERVICE_NAME),
        "http_instrumented_apps": len(_instrumented_apps),
    }
    if _OTEL_AVAILABLE:
        status["global_provider_type"] = type(trace.get_tracer_provider()).__name__
    if _OTEL_IMPORT_ERROR:
        status["import_error"] = _OTEL_IMPORT_ERROR
    return status


def shutdown_tracing() -> None:
    """Flush+shutdown 本模块建的 tracer/meter provider 并清状态（测试/关机用）。

    先摘掉全部已埋点 app 的 HTTP 埋点（关后请求不再产生 span，之后可
    重新 instrument），再 shutdown provider。幂等：重复调用无副作用。
    OTel 全局 provider 一经 set 不可 unset；清掉本模块引用后 get_tracer
    回落全局 provider，不崩。
    """
    global _tracer_provider, _meter_provider, _instrumented_apps
    global _env_tracing_attempted, _env_metrics_attempted
    from ..common.halt_value import registry_items

    with _setup_lock:
        apps = registry_items(_instrumented_apps)
        _instrumented_apps = weakref.WeakSet()
        tracer_provider, _tracer_provider = _tracer_provider, None
        meter_provider, _meter_provider = _meter_provider, None
        _env_tracing_attempted = False
        _env_metrics_attempted = False
    for app in apps:
        _uninstrument_app(app)
    for provider in (tracer_provider, meter_provider):
        if provider is not None:
            try:
                provider.shutdown()
            except Exception:  # noqa: BLE001
                logger.debug("provider shutdown failed", exc_info=True)


# --- FastAPI HTTP 埋点接线（2026-12-21 架构补强片 B）-----------------------
# 唯一生产调用方：src/gateway/main.py get_app() -> instrument_fastapi_app_from_env。
# 前端零参与；Opik 限 LLM 本地评估，不在此双写。


# URL 类 span 属性里可能带查询串；上游 redact_url 只打码 4 个签名类参数
# （AWSAccessKeyId/Signature/sig/X-Goog-Signature），?token=/?api_key=
# 等凭证会原样进 http.url。hook 里再 scrub 一遍：敏感参数值打码、
# userinfo 去掉，其余参数保留（排障仍可见非敏感查询）。
_URL_SPAN_ATTRIBUTES = ("http.url", "url.full", "http.target", "url.query")


def _scrub_url_value(value: str) -> str:
    """打码 URL/查询串敏感参数并去 userinfo（判定权威 tracing_value）。"""
    return _tv.scrub_url(value)


def _server_request_hook(span, scope) -> None:
    """请求 span 落属性后、进 app 前：scrub URL 类属性的凭证参数。"""
    try:
        attributes = getattr(span, "attributes", None) or {}
        for key in _URL_SPAN_ATTRIBUTES:
            value = attributes.get(key)
            if isinstance(value, str) and ("?" in value or "@" in value):
                span.set_attribute(key, _scrub_url_value(value))
    except Exception:  # noqa: BLE001 - 可观测性不得抛
        logger.debug("span URL scrub failed", exc_info=True)


def _uninstrument_app(app) -> None:
    """摘掉单个 app 的埋点（容错：可观测性不得抛）。"""
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.uninstrument_app(app)
    except Exception:  # noqa: BLE001
        logger.debug("FastAPI uninstrument failed", exc_info=True)


def _instrument_app_with_provider(app, provider) -> bool:
    """把 app 埋到指定 provider 上（调用方持 _setup_lock 并管注册表）。"""
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except ImportError as e:
        logger.warning(
            "opentelemetry-instrumentation-fastapi unavailable, "
            "HTTP tracing disabled: %s",
            e,
        )
        return False
    try:
        FastAPIInstrumentor.instrument_app(
            app,
            tracer_provider=provider,
            server_request_hook=_server_request_hook,
            # 零头捕获（哨兵堵 env 回落）+ 敏感头打码名单双保险：
            # Authorization/Cookie/API key 等凭证永不入 span 属性。
            http_capture_headers_server_request=list(_NO_HEADER_CAPTURE),
            http_capture_headers_server_response=list(_NO_HEADER_CAPTURE),
            http_capture_headers_sanitize_fields=list(_SENSITIVE_HEADERS),
            # 只留 server span（route/status）；receive/send 内部 span 是噪音。
            exclude_spans=["receive", "send"],
        )
    except Exception as e:  # noqa: BLE001 - 可观测性不得打断业务
        logger.warning("FastAPI instrumentation failed: %s", e)
        return False
    # 上游 instrument_app 只换 build_middleware_stack 不重建已缓存的
    # middleware_stack：app 已服务过（shutdown 后重接 / 换 provider 重埋）
    # 时栈里还是旧的无埋点中间件，必须重建才真生效。启动期埋点时栈为
    # None，首次请求自然构建，不动它。
    if getattr(app, "middleware_stack", None) is not None:
        app.middleware_stack = app.build_middleware_stack()
    return True


def _reinstrument_apps(provider) -> None:
    """provider 更换后把已埋点 app 全部重埋到新 provider（setup_tracing 用）。"""
    with _setup_lock:
        apps = list(_instrumented_apps)
    for app in apps:
        _uninstrument_app(app)
        if not _instrument_app_with_provider(app, provider):
            with _setup_lock:
                _instrumented_apps.discard(app)


def instrument_fastapi_app(
    app,
    *,
    span_exporter=None,
    service_name: str | None = None,
    otlp_endpoint: str | None = None,
) -> bool:
    """给 FastAPI app 真埋 HTTP 追踪（显式调用即 opt-in）。

    provider 已建（setup_tracing/env 懒接线/先前埋点）时复用，不重建、
    不换 exporter；未建时按参数建（``span_exporter`` 注入走同步导出，
    测试 in-memory 即此路；否则 OTLP exporter 挂 ``otlp_endpoint``）。
    重复调用幂等：已埋点直接返回 True，不叠中间件、每请求恰一 span。
    失败（依赖缺失/埋点异常）返回 False 并告警，绝不抛进业务启动。
    """
    # 垃圾 app（list/None/int）先判：WeakSet 含不可哈希/不可弱引用
    # 对象会崩进业务启动，判定后诚实 False。
    try:
        hash(app)
        weakref.ref(app)
    except Exception:  # noqa: BLE001
        logger.warning("FastAPI instrumentation refused: invalid app")
        return False
    if not _OTEL_AVAILABLE:
        logger.debug("OpenTelemetry not available, skipping FastAPI instrumentation")
        return False
    with _setup_lock:
        if app in _instrumented_apps or getattr(
            app, "_is_instrumented_by_opentelemetry", False
        ):
            _instrumented_apps.add(app)
            return True
        provider = _tracer_provider
        if provider is None:
            provider = setup_tracing(
                service_name=_tv.name(
                    service_name or os.environ.get("OTEL_SERVICE_NAME", ""),
                    _DEFAULT_SERVICE_NAME),
                otlp_endpoint=otlp_endpoint
                or _env_endpoint()
                or "http://localhost:4317",
                span_exporter=span_exporter,
            )
            if provider is None:
                return False
        if not _instrument_app_with_provider(app, provider):
            return False
        _instrumented_apps.add(app)
        return True


def instrument_fastapi_app_from_env(app) -> bool:
    """env 门版接线（gateway 启动用）：端点未设/被禁用则什么都不做。

    ``OTEL_EXPORTER_OTLP_ENDPOINT`` 已设且未 ``OTEL_SDK_DISABLED`` 才
    setup_tracing + instrument_app；门关时不建 provider、不导入埋点包、
    不加中间件——零出网、零每请求开销。返回是否已埋点。
    """
    endpoint = _env_endpoint()
    if endpoint is None:
        return False
    return instrument_fastapi_app(app, otlp_endpoint=endpoint)
