"""能力层可观测性基础设施（Phase 增强 · 第 12 轮七维审计推荐项）。

解决审计发现的真实缺口：**能力层粒度可观测性缺失**——此前 `src/ai/*`
编排层几乎不打日志，横切关注点全下沉到 kernel action 边界（`@kernel_action`）。
本模块在不改变任何既有行为的前提下，为能力层提供：

- ``get_logger(name)``：返回 ``jarvis.*`` 命名空间下的标准 ``logging.Logger``，
  自动注入 trace / correlation id 到每条日志记录（无需显式传参）。
- ``TraceContext``：调用链上下文，跨函数/协程透传 ``trace_id`` 与
  ``correlation_id``。span 真相唯一在 OpenTelemetry 权威
  （``src.observability.tracing``，2026-12-19 分片 B）：``trace_id`` 缺省
  读 OTel current span context，显式 ``set(trace_id=...)`` 仅作既有调用方
  注入/覆盖；``correlation_id`` 非 OTel 概念，保留 contextvar 透传。
- ``observe(phase)``：函数/方法装饰器，自动记录 ENTER（DEBUG）/ EXIT（INFO，
  含耗时与 outcome）/ ERROR（异常原样抛出，不改控制流）。
- ``recent_traces()``：进程内 capped 环形缓冲，记录最近 N 条能力层调用事件，
  供驾驶舱"最近动态"等消费（可选）。

设计原则：零外部依赖、纯增量、不改既有行为；不对生成器使用 ``@observe``
（生成器语义下 trace 上下文会提前重置），生成器路径改用手动埋点。
"""

from __future__ import annotations

import functools
import logging
import threading
import time
import uuid
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Callable, List, Optional

from ..common import tracing_value as _tv

# ----------------------------------------------------------------------------
# 1. 调用链上下文（跨调用透传 trace_id / correlation_id）
# ----------------------------------------------------------------------------
_trace_id: ContextVar[Optional[str]] = ContextVar("jarvis_trace_id", default=None)
_correlation_id: ContextVar[Optional[str]] = ContextVar("jarvis_correlation_id", default=None)


@dataclass
class TraceContext:
    """可在线程/协程间透传的调用链上下文。"""

    trace_id: Optional[str] = None
    correlation_id: Optional[str] = None

    @classmethod
    def current(cls) -> "TraceContext":
        trace_id = _trace_id.get()
        if trace_id is None:
            # 缺省读 OTel 权威的 current span（真 span 在场时日志/审计与
            # 导出 span 同一 trace_id）；惰性 import 保本模块零硬依赖，
            # 权威层不可用/无 span 时回落 None，行为与此前一致。
            try:
                from ..observability.tracing import current_trace_id

                trace_id = current_trace_id()
            except Exception:  # noqa: BLE001 - 可观测性不得打断业务
                trace_id = None
        return cls(trace_id=_tv.trace_id_or_none(trace_id),
                   correlation_id=_tv.trace_id_or_none(_correlation_id.get()))

    @classmethod
    def set(
        cls,
        trace_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> None:
        # 垃圾 id（容器/CRLF/超长）忽略不入上下文，绝不日志伪造。
        judged_trace = _tv.trace_id_or_none(trace_id)
        if judged_trace is not None:
            _trace_id.set(judged_trace)
        judged_corr = _tv.trace_id_or_none(correlation_id)
        if judged_corr is not None:
            _correlation_id.set(judged_corr)

    @classmethod
    def new_trace_id(cls) -> str:
        return uuid.uuid4().hex[:16]

    @classmethod
    def reset(cls) -> None:
        _trace_id.set(None)
        _correlation_id.set(None)


# ----------------------------------------------------------------------------
# 2. 日志器（注入 trace / correlation id）
# ----------------------------------------------------------------------------
_CONFIGURED = False
_ROOT_NAME = "jarvis"


class _TraceFilter(logging.Filter):
    """在每条记录上挂 trace_id / correlation_id，供 Formatter 引用。"""

    def filter(self, record: logging.LogRecord) -> bool:
        # 显式传入的合法 id 优先于上下文，绝不静默覆盖（I/J v19 实测：
        # log_event(correlation_id=...) 曾被上下文 cid 顶掉，串联误导）；
        # 垃圾 id 回落上下文/"-"，与 logging_config.CorrelationFilter 同口径。
        ctx = TraceContext.current()
        record.trace_id = (_tv.trace_id_or_none(
            getattr(record, "trace_id", None)) or ctx.trace_id or "-")
        record.correlation_id = (_tv.trace_id_or_none(
            getattr(record, "correlation_id", None))
            or ctx.correlation_id or "-")
        return True


def _ensure_configured() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    root = logging.getLogger(_ROOT_NAME)
    # 只有在"全局日志根本没配"（脚本 / 单测直接调用）时才补一个兜底
    # console。网关与桌面壳已经由 ``config/logging.yaml`` 给 root 配好
    # handler：这时再往 ``jarvis`` 上挂一个，会让每条记录向 stdout 输出
    # 两份（一份绕过 RedactingFormatter），桌面壳又把 stdout 原样写入
    # ``desktop-gateway.log`` —— 完整 API Key 就是这样变成明文的。
    # 兜底通道同样必须走 RedactingFormatter，否则只是把泄漏挪到脚本场景。
    if not logging.getLogger().handlers:
        from ..logging_config import RedactingFormatter

        handler = logging.StreamHandler()
        handler.setFormatter(
            RedactingFormatter(
                "%(asctime)s %(levelname)s %(name)s [tid=%(trace_id)s cid=%(correlation_id)s] %(message)s"
            )
        )
        # 关键：把 _TraceFilter 挂到 handler 上（而不是仅 logger）—— 任何
        # propagate 路径走过的 record 都会被注入 trace_id/correlation_id，
        # 避免根 Formatter 在非 jarvis.* logger（如 src.kernels.*）冒泡时抛
        # Formatting field not found。
        handler.addFilter(_TraceFilter())
        root.addHandler(handler)
    root.setLevel(logging.INFO)
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """返回 ``jarvis.<name>`` 下的 logger，已挂 trace 注入 filter。"""
    _ensure_configured()
    logger = logging.getLogger(f"{_ROOT_NAME}.{_tv.logger_name(name)}")
    if not any(isinstance(f, _TraceFilter) for f in logger.filters):
        logger.addFilter(_TraceFilter())
    logger.propagate = True
    return logger


# ----------------------------------------------------------------------------
# 3. 调用记录环形缓冲（可选消费：驾驶舱"最近动态"等）
# ----------------------------------------------------------------------------
@dataclass
class TraceRecord:
    ts: float
    phase: str
    outcome: str
    elapsed_ms: float
    trace_id: str


_recent: List[TraceRecord] = []
_MAX_RECENT = 200
_recent_lock = threading.Lock()


def recent_traces(limit: int = 50) -> List[TraceRecord]:
    """返回最近 ``limit`` 条能力层调用记录（按时间升序）。"""
    judged = _tv.limit_clamp(limit, default=50, maximum=_MAX_RECENT)
    if judged == 0:
        return []
    with _recent_lock:
        return list(_recent[-judged:])


def _record(phase: str, outcome: str, elapsed_ms: float, trace_id: str) -> None:
    with _recent_lock:
        _recent.append(TraceRecord(
            time.time(), _tv.name(phase), _tv.name(outcome, "unknown"),
            _tv.duration_ms_or_none(elapsed_ms) or 0.0,
            _tv.trace_id_or_none(trace_id) or "-"))
        if len(_recent) > _MAX_RECENT:
            del _recent[: len(_recent) - _MAX_RECENT]


# ----------------------------------------------------------------------------
# 4. observe 装饰器
# ----------------------------------------------------------------------------
def _redact_for_repr(value: Any, depth: int = 0) -> Any:
    """日志 repr 前按敏感键名脱敏（判定权威 tracing_value）。

    敏感键下整值掩码（list/int/嵌套 dict 同样），深度溢出读占位，
    绝不把深层秘密原样返回。
    """
    return _tv.redact_for_repr(value, depth)


def _safe_repr(args: tuple, kwargs: dict, limit: int = 160) -> str:
    try:
        s = (f"args={_redact_for_repr(args)} "
             f"kwargs={_redact_for_repr(kwargs)}")
    except Exception:
        s = "<unrepr>"
    return s if len(s) <= limit else s[:limit] + "..."


def _outcome_of(result: Any) -> str:
    if isinstance(result, dict):
        st = result.get("status")
        if st is not None:
            return _tv.name(st, "unknown")
    # 结果对象/字典带显式 success 时与它对齐（R2 安全轨修复二）：
    # ActionResult.success=False（如未知工具被拒）此前因「非 None」
    # 被记成 ok=ok，日志口径与结果口径不一致。只认 bool 型 success，
    # 不改任何执行语义；无此字段的结果维持原口径。
    success = result.get("success") if isinstance(result, dict) else getattr(result, "success", None)
    if isinstance(success, bool):
        return "ok" if success else "failed"
    return "ok" if result is not None else "none"


def observe(phase: str, level: int = logging.INFO) -> Callable:
    """装饰函数/方法：记录 ENTER(DEBUG) / EXIT(INFO) / ERROR，并写入环形缓冲。

    不用于生成器函数（生成器语义下 trace 上下文会提前重置）。
    """

    judged_phase = _tv.name(phase)
    judged_level = _tv.level_or_default(level, logging.INFO)

    def decorator(fn: Callable) -> Callable:
        # Resolve the logger once per decorated function, not per
        # call: get_logger re-judges the name and rescans filters
        # on every invocation, and hot getters run several times
        # per history read (database-a05b79bc5eea). The logger
        # object is the same one get_logger would return each
        # time (logging registry singleton per name).
        _logger_box: List[Optional[logging.Logger]] = [None]

        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            logger = _logger_box[0]
            if logger is None:
                logger = get_logger(fn.__module__.split(".")[-1])
                _logger_box[0] = logger
            ctx = TraceContext.current()
            trace_id = ctx.trace_id or TraceContext.new_trace_id()
            token = _trace_id.set(trace_id)
            start = time.perf_counter()
            # _safe_repr redacts/judges every argument string; computing
            # it eagerly paid that judgement on every call even with
            # DEBUG disabled (ci40266: 40k conversation appends timed
            # out in _safe_repr). Log output is unchanged when DEBUG
            # is enabled.
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug(
                    "ENTER %s %s", judged_phase, _safe_repr(args, kwargs))
            try:
                result = fn(*args, **kwargs)
                elapsed = (time.perf_counter() - start) * 1000
                outcome = _outcome_of(result)
                logger.log(judged_level, "EXIT  %s ok=%s elapsed_ms=%.1f", judged_phase, outcome, elapsed)
                _record(judged_phase, outcome, elapsed, trace_id)
                return result
            except Exception as exc:  # 原样抛出，仅补一条 ERROR 日志
                elapsed = (time.perf_counter() - start) * 1000
                logger.log(logging.ERROR, "ERROR %s exc=%s elapsed_ms=%.1f",
                           judged_phase, type(exc).__name__, elapsed)
                _record(judged_phase, f"error:{type(exc).__name__}", elapsed, trace_id)
                raise
            finally:
                _trace_id.reset(token)

        return wrapper

    return decorator
