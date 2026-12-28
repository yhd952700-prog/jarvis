"""Reliability span API —— 薄适配层，span 真相唯一在 OpenTelemetry 权威。

2026-12-19 全球开源扩展融合分片 B：此前本模块手写第二套 span（结构化日志
+ histogram，无真 span、无父子关系、不进 OTel 导出），与
``src.observability.tracing``（OTel 权威）双权威。现删除手写实现：
``TracingSpan``/``Tracer``/``get_tracer`` 公开 API 不变，但每个 span 真创建于
OTel 权威（``create_span``），真入 current context、真导出；适配层只保留
既有 ``jarvis_span_duration_seconds`` histogram 与结构化日志语义，不另建
span 真相。OTel 依赖真缺失时权威层降级 no-op，业务调用不崩。

Example
-------
    tracer = get_tracer()
    with tracer.span("verify_integrity", attributes={"scope": "audit"}):
        verify_audit_integrity()
"""
from __future__ import annotations

import time
from typing import Dict, Optional

from ..common import span_value as _sv
from ..common.reliability_value import identity_or
from ..observability import tracing as _otel
from .metrics import histogram
from .structured_log import get_struct_logger

_span_duration = histogram(
    "jarvis_span_duration_seconds",
    "Duration of traced spans in seconds.",
    "seconds",
)
_tracer_logger = get_struct_logger("jarvis.reliability.tracing")

# OTel attribute 值只接受原语/原语序列；其余类型留在 .attributes 与日志里，
# 不喂给 SDK（免 invalid attribute 警告刷屏、免静默丢弃语义不清）。
_OTEL_ATTR_TYPES = (str, bool, int, float)


def _otel_attributes(attributes: Dict[str, object]) -> Dict[str, object]:
    return _sv.attributes(attributes)


class TracingSpan:
    """一个真 OTel span 的兼容外壳，可作上下文管理器。

    ``__enter__`` 返回本对象（既有契约：``span.name``/``span.attributes``）；
    真 span 在 ``span.otel_span``，且已挂为 OTel current span（子 span
    自动挂父、``TraceContext.current()`` 可读其 trace_id）。
    """

    def __init__(
        self,
        tracer: "Tracer",
        name: str,
        attributes: Optional[Dict[str, object]] = None,
    ) -> None:
        self._tracer = tracer
        self.name = identity_or(name, "span")
        # Local attributes are judged like the OTel/log projection
        # (span-check): a secret-named or container value must not
        # ride span.attributes either.
        self.attributes: Dict[str, object] = _sv.attributes(attributes)
        self._entered = False
        self._exited = False
        self.start: float = 0.0
        self.end: float = 0.0
        self.duration: float = 0.0
        self.otel_span = None
        self._cm = None

    def __enter__(self) -> "TracingSpan":
        if self._entered and not self._exited:
            return self
        self.start = time.perf_counter()
        cm = _otel.create_span(
            self.name,
            scope=self._tracer.name,
            attributes=_otel_attributes(self.attributes),
        )
        try:
            self.otel_span = cm.__enter__()
        except Exception:
            # No fake entered span: a retry must really retry
            # (reliability-check-b).
            self._cm = None
            self.otel_span = None
            raise
        self._cm = cm
        self._entered = True
        self._exited = False
        try:
            _tracer_logger.debug("span_start", span=self.name,
                                 **_otel_attributes(self.attributes))
        except Exception:  # noqa: BLE001 可观测性不打断业务
            pass
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if self._exited:
            return False
        self._exited = True
        try:
            if self._cm is not None:
                # 权威层 __exit__ 记异常/ERROR 状态并真 end span。
                try:
                    self._cm.__exit__(exc_type, exc, tb)
                except Exception:  # noqa: BLE001 不掩盖业务异常
                    pass
                self._cm = None
        finally:
            self.end = time.perf_counter()
            self.duration = _sv.duration_s(self.start, self.end)
            try:
                _span_duration.observe(self.duration)
            except Exception:  # noqa: BLE001
                pass
            try:
                _tracer_logger.info(
                    "span_end",
                    span=self.name,
                    duration_s=round(self.duration, 6),
                    status="error" if exc_type is not None else "ok",
                    **_otel_attributes(self.attributes),
                )
            except Exception:  # noqa: BLE001 不掩盖业务异常
                pass
        return False  # never suppress exceptions

    # 真 span 方法面透传（未进入 with 时 otel_span 为 None，静默 no-op，
    # 与权威层降级面同口径：可观测性不得打断业务）。
    def set_attribute(self, key, value) -> None:
        judged = _sv.attribute_pair(key, value)
        self.attributes.update(judged)
        for clean, clean_value in judged.items():
            if self.otel_span is not None:
                try:
                    self.otel_span.set_attribute(clean, clean_value)
                except Exception:  # noqa: BLE001
                    pass

    def record_exception(self, exception) -> None:
        if self.otel_span is not None and _sv.is_exception(exception):
            try:
                self.otel_span.record_exception(exception)
            except Exception:  # noqa: BLE001
                pass

    def set_status(self, status) -> None:
        if self.otel_span is not None and _sv.status_ok(status):
            try:
                self.otel_span.set_status(status)
            except Exception:  # noqa: BLE001
                pass

    def add_event(self, name, attributes=None) -> None:
        judged_name = _sv.event_name(name)
        if self.otel_span is not None and judged_name:
            try:
                self.otel_span.add_event(
                    judged_name, attributes=_sv.attributes(attributes))
            except Exception:  # noqa: BLE001
                pass

    def get_span_context(self):
        if self.otel_span is None:
            return None
        try:
            return self.otel_span.get_span_context()
        except Exception:  # noqa: BLE001
            return None

    def is_recording(self) -> bool:
        try:
            return bool(self.otel_span is not None
                        and self.otel_span.is_recording())
        except Exception:  # noqa: BLE001
            return False


class Tracer:
    """Creates spans via the OTel authority. Safe to share a single instance."""

    def __init__(self, name: str = "jarvis.reliability") -> None:
        self.name = identity_or(name, "jarvis.reliability")

    def span(self, name: str, attributes: Optional[Dict[str, object]] = None) -> TracingSpan:
        return TracingSpan(self, name, attributes)


_TRACER = Tracer()


def get_tracer(name: Optional[str] = None) -> Tracer:
    """共享实例（无参，既有契约）；带 name 时返回该 instrumentation 名的实例。"""
    if name is None:
        return _TRACER
    return Tracer(name)
