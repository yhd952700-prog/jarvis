"""负载 shedding：高负载下非关键工作降载，保关键路径（FULLMARKS Phase 2）。

背景（本机 1.5 核，R1 负载常年 11+）：网关在高负载下曾 503 抖动、空载探针
不能证明存活；Phase 1 已有有界导出池（2 worker）与内存看门狗。
此前唯一的过载闸 ``OverloadGuardMiddleware`` 只看在途并发，超限时对除探针
外的**全部**路径一律 503——审批决定同样会被挡住。

本模块把"哪些可降载、哪些绝不能降"写死成表，并以三路信号（并发 / 导出池
队列深度 / RSS，任一超阈即 shed，可配）驱动：

* 关键路径（永不 shed、不计入在途 cap）：探针（health/ready/metrics/
  ready/subsystems/production/preflight）与审批决定类写请求（POST
  ``/v1/approvals/*``、``/v1/gate-approvals/*``、``/v1/approvals-center/*``）。
  审计"写"是内部 checkpointer 写库，不是 HTTP 入口，不受 shedding 影响。
* 非关键（可 shed）：后台导出/导入、审计导出/核验/查询、用量与排程统计、
  诊断包、可观测指标、聊天模型调用、任务台账运维面。
* 未列入表的路径默认放行（fail-open）：不因分类遗漏误伤未分类功能。
* shed 是显性的：503 + ``Retry-After`` + ``X-Jarvis-Load-Shed: 1`` +
  ``{"error": "load_shed", "reason": ...}``，请求**不入队、不静默丢**；
  计数（``shed_total`` / ``shed_by_reason``）与进/出 shed 的 WARNING
  日志让 shedding 态可见。
* 恢复带滞后：进入 shed 后，全部信号回落到阈值的 ``recover_factor``
  （默认 0.8）以下才退出，避免在阈值线上抖动；回落后自动恢复，无需重启。
"""

from __future__ import annotations

import json
import logging
import threading
from typing import Callable, Dict, Optional, Tuple

from ..common.gateway_value import (
    factor_or_default,
    int_or_default,
    method_label,
    path_label,
    scope_or_none,
    shed_reason,
    signal_count,
)
from ..common.env_parse import env_flag as _env_enabled
from ..common.env_parse import env_float as _env_float
from ..common.env_parse import env_int as _env_int

logger = logging.getLogger(__name__)

#: 环境变量开关：默认开；显式 0/false/no/off 才关。
SHED_ENABLED_ENV = "JARVIS_SHED_ENABLED"
SHED_MAX_INFLIGHT_ENV = "JARVIS_SHED_MAX_INFLIGHT"
SHED_MAX_QUEUE_ENV = "JARVIS_SHED_MAX_QUEUE"
SHED_MAX_RSS_MB_ENV = "JARVIS_SHED_MAX_RSS_MB"
SHED_RETRY_AFTER_ENV = "JARVIS_SHED_RETRY_AFTER"
SHED_RECOVER_FACTOR_ENV = "JARVIS_SHED_RECOVER_FACTOR"

DEFAULT_MAX_INFLIGHT = 150
DEFAULT_MAX_QUEUE_DEPTH = 4
DEFAULT_MAX_RSS_MB = 1000
DEFAULT_RETRY_AFTER_S = 5
DEFAULT_RECOVER_FACTOR = 0.8

#: 探针：纯内存路径或独立探针线程池 + 自带超时，满载时仍须如实回答。
PROBE_PATHS = frozenset(
    {
        "/v1/health",
        "/v1/ready",
        "/v1/metrics",
        "/v1/metrics/prometheus",
        "/v1/ready/subsystems",
        "/v1/production/preflight",
    }
)

#: 审批决定类写请求的前缀与整路径：POST 到这些路径是"人点了同意/拒绝"，
#: 满载时也必须落盘，绝不能以"系统忙"为由丢掉一次决定。
CRITICAL_WRITE_PREFIXES = (
    "/v1/approvals/",
    "/v1/gate-approvals/",
    "/v1/approvals-center/",
)
CRITICAL_WRITE_EXACT = frozenset(
    {"/v1/approvals", "/v1/gate-approvals", "/v1/approvals-center"}
)

#: 非关键面（前缀匹配；另见 SHEDDABLE_EXACT）：后台导出/导入、审计的
#: HTTP 查询与导出/核验、统计类查询、诊断包、聊天模型调用（负载源）、
#: 任务台账运维面。审计"写"是内部 checkpointer 写库，不走 HTTP，
#: 不在此表里，也不受 shedding 影响。
SHEDDABLE_PREFIXES = (
    "/v1/accounts/backup/export",
    "/v1/accounts/backup/import",
    # owner 新面与旧 accounts 面同一 handler 双挂（api196 B片复核
    # 2026-12-25）：降载分类须等价，迁新面的调用方不丢 shedding。
    "/v1/owner/backup/export",
    "/v1/owner/backup/import",
    "/v1/audit/",
    "/v1/usage/",
    "/v1/scheduler/",
    "/v1/diagnostics/bundle",
    "/v1/observability/metrics",
    "/v1/chat",
    "/tasks/",
)
SHEDDABLE_EXACT = frozenset(
    {
        "/v1/usage",
        "/v1/scheduler",
        "/tasks",
    }
)

#: 信号原因码（同时是计数键与 503 响应体的 reason 后缀）。
REASON_IN_FLIGHT = "in_flight"
REASON_QUEUE_DEPTH = "queue_depth"
REASON_RSS = "rss"


def classify(path: str, method: str = "GET") -> str:
    """把一次请求分进 ``critical`` / ``sheddable`` / ``passthrough``。

    未列入表的路径返回 ``passthrough``（默认放行，不误伤未分类功能）。
    """
    # Garbage path/method never crashes and never reads as critical.
    path = path_label(path, default="/")
    if not path.startswith("/"):
        path = "/" + path
    if path in PROBE_PATHS:
        return "critical"
    if method_label(method) == "POST" and (
        path in CRITICAL_WRITE_EXACT
        or path.startswith(CRITICAL_WRITE_PREFIXES)
    ):
        return "critical"
    if path in SHEDDABLE_EXACT or path.startswith(SHEDDABLE_PREFIXES):
        return "sheddable"
    return "passthrough"


def default_rss_fn() -> int:
    """默认 RSS 读数：内存看门狗的同一路读数（psutil 唯一权威）。"""
    try:
        from .memory_watchdog import read_rss_bytes

        return read_rss_bytes()
    except Exception:  # noqa: BLE001 - 读不到就不触发 RSS 信号
        return 0


def shed_response_body(
    reason: str, retry_after: int, max_in_flight: int
) -> dict:
    """shed 响应的 JSON 体（显性：原因 + 重试时间 + 关键路径不受影响）。"""
    clean_reason = shed_reason(reason)
    clean_retry = int_or_default(retry_after, DEFAULT_RETRY_AFTER_S, low=1)
    clean_max = int_or_default(max_in_flight, DEFAULT_MAX_INFLIGHT, low=1)
    return {
        "status": "busy",
        "status_label": "繁忙",
        "reason": f"load_shed:{clean_reason}",
        "error": "load_shed",
        "user_message": (
            "系统负载过高：非关键请求已降载（未排队、未丢失），"
            f"请 {clean_retry} 秒后重试；审批决定与探针不受影响。"
        ),
        "retry_after": clean_retry,
        "max_in_flight": clean_max,
    }


class LoadShedder:
    """三信号负载 shed 判定器（线程安全；无 I/O，只读注入的信号函数）。

    任一信号超阈即进入 shedding；退出须全部信号回落到阈值 *
    ``recover_factor`` 以下（滞后，防阈值线抖动）。计数与进/出日志
    让 shedding 态可见；判定本身永不抛异常（信号函数失败按"无信号"计）。
    """

    def __init__(
        self,
        *,
        enabled: bool = True,
        max_in_flight: int = DEFAULT_MAX_INFLIGHT,
        max_queue_depth: int = DEFAULT_MAX_QUEUE_DEPTH,
        max_rss_bytes: int = DEFAULT_MAX_RSS_MB * 1024 * 1024,
        retry_after: int = DEFAULT_RETRY_AFTER_S,
        recover_factor: float = DEFAULT_RECOVER_FACTOR,
        queue_depth_fn: Optional[Callable[[], int]] = None,
        rss_fn: Optional[Callable[[], int]] = None,
    ) -> None:
        # Only a true True enables; "false" must never read as on.
        self.enabled = enabled is True
        self.max_in_flight = int_or_default(
            max_in_flight, DEFAULT_MAX_INFLIGHT, low=1)
        self.max_queue_depth = int_or_default(
            max_queue_depth, DEFAULT_MAX_QUEUE_DEPTH, low=0)
        self.max_rss_bytes = int_or_default(
            max_rss_bytes, DEFAULT_MAX_RSS_MB * 1024 * 1024, low=0)
        self.retry_after = int_or_default(
            retry_after, DEFAULT_RETRY_AFTER_S, low=1)
        self.recover_factor = factor_or_default(
            recover_factor, DEFAULT_RECOVER_FACTOR)
        self._queue_depth_fn = queue_depth_fn if callable(queue_depth_fn) else None
        self._rss_fn = rss_fn if callable(rss_fn) else default_rss_fn
        self._lock = threading.Lock()
        self._in_flight = 0
        self.shedding = False
        self.shed_total = 0
        self.shed_by_reason: Dict[str, int] = {}
        self.shed_transitions = 0
        self.last_reason: Optional[str] = None
        self.last_transition_at: Optional[float] = None

    @classmethod
    def from_env(cls, **overrides) -> "LoadShedder":
        """按环境变量建 shedder（网关接线用；测试直接传参）。"""
        import time

        _ = time  # 占位：from_env 不依赖时间
        kwargs = {
            "enabled": _env_enabled(SHED_ENABLED_ENV, True),
            "max_in_flight": _env_int(SHED_MAX_INFLIGHT_ENV, DEFAULT_MAX_INFLIGHT),
            "max_queue_depth": _env_int(SHED_MAX_QUEUE_ENV, DEFAULT_MAX_QUEUE_DEPTH),
            "max_rss_bytes": _env_int(SHED_MAX_RSS_MB_ENV, DEFAULT_MAX_RSS_MB)
            * 1024
            * 1024,
            "retry_after": _env_int(SHED_RETRY_AFTER_ENV, DEFAULT_RETRY_AFTER_S),
            "recover_factor": _env_float(
                SHED_RECOVER_FACTOR_ENV, DEFAULT_RECOVER_FACTOR
            ),
        }
        kwargs.update(overrides)
        return cls(**kwargs)

    # -- 信号 ---------------------------------------------------------- #

    def set_in_flight(self, count: int) -> None:
        """由持有在途计数的中间件同步当前在途数（关键路径不计入）。"""
        clean = signal_count(count)
        if clean is None:
            return  # garbage keeps the last true count
        with self._lock:
            self._in_flight = clean

    @property
    def in_flight(self) -> int:
        with self._lock:
            return self._in_flight

    def queue_depth(self) -> Optional[int]:
        """当前导出池队列深度；未接信号函数时返回 None（该路信号跳过）。"""
        if self._queue_depth_fn is None:
            return None
        try:
            return signal_count(self._queue_depth_fn())
        except Exception:  # noqa: BLE001 - 信号失败按无信号计，不杀网关
            logger.warning("load shed queue-depth signal failed")
            return None

    def rss_bytes(self) -> int:
        try:
            return signal_count(self._rss_fn()) or 0
        except Exception:  # noqa: BLE001 - 信号失败按无信号计
            logger.warning("load shed rss signal failed")
            return 0

    def _tripped_reason(self) -> Optional[str]:
        if self._in_flight >= self.max_in_flight:
            return REASON_IN_FLIGHT
        depth = self.queue_depth()
        if depth is not None and depth >= self.max_queue_depth:
            return REASON_QUEUE_DEPTH
        if self.max_rss_bytes > 0 and self.rss_bytes() >= self.max_rss_bytes:
            return REASON_RSS
        return None

    def _all_below_recover(self) -> bool:
        if self._in_flight >= self.max_in_flight * self.recover_factor:
            return False
        depth = self.queue_depth()
        if depth is not None and depth >= self.max_queue_depth * self.recover_factor:
            return False
        if (
            self.max_rss_bytes > 0
            and self.rss_bytes() >= self.max_rss_bytes * self.recover_factor
        ):
            return False
        return True

    # -- 判定 ---------------------------------------------------------- #

    def evaluate(self) -> Optional[str]:
        """刷新 shedding 状态；返回当前原因（未 shed 时返回 None）。

        中间件对每个请求都调一次（信号读取是 /proc 与队列 qsize，便宜），
        这样恢复也能在只有关键流量时被观测到。
        """
        import time

        with self._lock:
            if not self.enabled:
                if self.shedding:
                    self.shedding = False
                    self.last_reason = None
                    self.last_transition_at = time.time()
                    self.shed_transitions += 1
                    logger.warning(
                        "LOAD SHED OFF (disabled): shedding cleared"
                    )
                return None
            if not self.shedding:
                reason = self._tripped_reason()
                if reason is None:
                    return None
                self.shedding = True
                self.last_reason = reason
                self.last_transition_at = time.time()
                self.shed_transitions += 1
                logger.warning(
                    "LOAD SHED ON: reason=%s in_flight=%d max_in_flight=%d "
                    "queue_depth=%s max_queue=%d rss_mb=%.1f max_rss_mb=%.1f",
                    reason,
                    self._in_flight,
                    self.max_in_flight,
                    self.queue_depth(),
                    self.max_queue_depth,
                    self.rss_bytes() / 1024 / 1024,
                    self.max_rss_bytes / 1024 / 1024,
                )
                return reason
            if self._all_below_recover():
                self.shedding = False
                self.last_reason = None
                self.last_transition_at = time.time()
                self.shed_transitions += 1
                logger.warning(
                    "LOAD SHED OFF (recovered): in_flight=%d queue_depth=%s "
                    "rss_mb=%.1f",
                    self._in_flight,
                    self.queue_depth(),
                    self.rss_bytes() / 1024 / 1024,
                )
                return None
            return self._tripped_reason() or self.last_reason

    def should_shed(self, path: str, method: str = "GET") -> Tuple[bool, Optional[str]]:
        """该请求是否应被 shed；是则计数（显性，不静默丢）。"""
        if classify(path, method) != "sheddable":
            return False, None
        reason = self.evaluate()
        if reason is None:
            return False, None
        with self._lock:
            self.shed_total += 1
            self.shed_by_reason[reason] = self.shed_by_reason.get(reason, 0) + 1
        logger.debug(
            "load shed: %s %s reason=%s shed_total=%d",
            method,
            path,
            reason,
            self.shed_total,
        )
        return True, reason

    def status(self) -> dict:
        """当前状态（诊断用；不含任何敏感信息）。"""
        with self._lock:
            return {
                "enabled": self.enabled,
                "shedding": self.shedding,
                "last_reason": self.last_reason,
                "max_in_flight": self.max_in_flight,
                "max_queue_depth": self.max_queue_depth,
                "max_rss_mb": round(self.max_rss_bytes / 1024 / 1024, 1),
                "retry_after": self.retry_after,
                "recover_factor": self.recover_factor,
                "in_flight": self._in_flight,
                "queue_depth": self.queue_depth(),
                "rss_mb": round(self.rss_bytes() / 1024 / 1024, 1),
                "shed_total": self.shed_total,
                "shed_by_reason": dict(self.shed_by_reason),
                "shed_transitions": self.shed_transitions,
            }


class LoadShedMiddleware:
    """独立的 shed 中间件（纯 ASGI；测试与小部署用）。

    生产网关走 ``OverloadGuardMiddleware``（已集成同一 ``LoadShedder``，
    共享在途计数）；本中间件自持有途计数，只对非关键请求计数。
    关键路径与未分类路径直接放行。
    """

    def __init__(self, app, shedder: Optional[LoadShedder] = None):
        self.app = app
        self.shedder = shedder or get_load_shedder()
        self._in_flight = 0
        self._lock = threading.Lock()

    async def __call__(self, scope, receive, send):
        clean_scope = scope_or_none(scope)
        if clean_scope is None or clean_scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = path_label(clean_scope.get("path"))
        method = method_label(clean_scope.get("method"), default="GET")
        self.shedder.evaluate()
        if classify(path, method) != "sheddable":
            await self.app(scope, receive, send)
            return
        shed, reason = self.shedder.should_shed(path, method)
        if shed:
            await self._send_shed(scope, receive, send, reason or REASON_IN_FLIGHT)
            return
        with self._lock:
            self._in_flight += 1
            self.shedder.set_in_flight(self._in_flight)
        try:
            await self.app(scope, receive, send)
        finally:
            with self._lock:
                self._in_flight -= 1
                self.shedder.set_in_flight(self._in_flight)

    async def _send_shed(self, scope, receive, send, reason: str) -> None:
        body = json.dumps(
            shed_response_body(reason, self.shedder.retry_after, self.shedder.max_in_flight),
            ensure_ascii=False,
        ).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": 503,
                "headers": [
                    (b"content-type", b"application/json; charset=utf-8"),
                    (b"retry-after", str(self.shedder.retry_after).encode("ascii")),
                    (b"x-jarvis-load-shed", b"1"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


#: 进程内单例（网关接线用；测试用 ``reset_load_shedder`` 重建）。
_shedder_lock = threading.Lock()
_shedder: Optional[LoadShedder] = None


def get_load_shedder(**overrides) -> LoadShedder:
    """进程内单例 shedder（懒建；首次调用的 overrides 生效）。"""
    global _shedder
    with _shedder_lock:
        if _shedder is None:
            _shedder = LoadShedder.from_env(**overrides)
        return _shedder


def reset_load_shedder() -> None:
    """测试用：丢弃单例（下次 get 时重建）。"""
    global _shedder
    with _shedder_lock:
        _shedder = None
