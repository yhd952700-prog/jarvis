"""Circuit breaker 语义外壳（trigger 分片A）。

熔断判定唯一权威是 pybreaker（经 src.common.circuit_breaking
BreakerCore 单出口）；本模块只保留既有 API/指标/监听契约：
CircuitBreaker / CircuitState / CircuitOpenError / config / metrics /
register_state_listener。手写状态机已删。
"""

import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Optional, Tuple, Type

from src.common import circuit_value as _cv
from src.common import resilience_value as _rv
from src.common.circuit_breaking import BreakerCore, BreakerUnavailable
from src.resilience.decorator import CallDecoratorMixin


class CircuitState(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


_state_listeners: list = []
_state_listeners_lock = threading.Lock()


def register_state_listener(fn) -> None:
    """登记状态迁移监听器（跳闸时以事件 dict 回调，best-effort）。"""
    _rv.callable_func(fn, "state listener")
    with _state_listeners_lock:
        if fn not in _state_listeners:
            if len(_state_listeners) >= _cv.MAX_LISTENERS:
                raise ValueError("too many state listeners")
            _state_listeners.append(fn)


def _notify_state_listeners(event: dict) -> None:
    with _state_listeners_lock:
        listeners = list(_state_listeners)
    for fn in listeners:
        try:
            _rv.close_awaitable(fn(event))
        except Exception:  # noqa: BLE001 监听失败不反噬熔断
            pass


class CircuitOpenError(Exception):
    """Raised when a call is rejected because the circuit is open."""

    def __init__(self, name: str = "circuit_breaker", message: str = None):
        self.name = _cv.name_or_empty(name) or "circuit_breaker"
        super().__init__(_rv.error_message(
            message,
            f"Circuit breaker '{self.name}' is OPEN. "
            "Calls are rejected."))


@dataclass
class CircuitBreakerMetrics:
    total_calls: int = 0
    success_calls: int = 0
    failure_calls: int = 0
    rejected_calls: int = 0
    state_changes: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    last_state_change_time: Optional[float] = None

    def __post_init__(self) -> None:
        for field in ("total_calls", "success_calls", "failure_calls",
                      "rejected_calls", "state_changes"):
            setattr(self, field, _cv.count(getattr(self, field)))
        for field in ("last_failure_time", "last_success_time",
                      "last_state_change_time"):
            setattr(self, field, _cv.moment(getattr(self, field)))

    def to_dict(self) -> dict:
        # 读面同清洗：存量/篡改后的垃圾计数不骑行进健康面。
        return {
            "total_calls": _cv.count(self.total_calls),
            "success_calls": _cv.count(self.success_calls),
            "failure_calls": _cv.count(self.failure_calls),
            "rejected_calls": _cv.count(self.rejected_calls),
            "state_changes": _cv.count(self.state_changes),
            "last_failure_time": _cv.moment(self.last_failure_time),
            "last_success_time": _cv.moment(self.last_success_time),
            "last_state_change_time": _cv.moment(
                self.last_state_change_time),
        }

    def reset(self) -> None:
        self.__init__()


@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 5
    recovery_timeout: float = 30.0
    half_open_limit: int = 1
    expected_exceptions: Tuple[Type[Exception], ...] = (Exception,)
    name: str = "default"

    def __post_init__(self) -> None:
        self.failure_threshold = _cv.threshold(
            "failure_threshold", self.failure_threshold)
        self.recovery_timeout = _cv.reset_timeout(self.recovery_timeout)
        self.half_open_limit = _cv.threshold(
            "half_open_limit", self.half_open_limit)
        self.expected_exceptions = _cv.expected_exceptions(
            self.expected_exceptions)
        self.name = _cv.name(self.name)


class CircuitBreaker(CallDecoratorMixin):
    """pybreaker 判定 + 既有契约外壳（context manager / decorator / call）。"""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_limit: int = 1,
        expected_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
        name: str = "default",
    ):
        self._config = CircuitBreakerConfig(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            half_open_limit=half_open_limit,
            expected_exceptions=(Exception,) if expected_exceptions is None
            else expected_exceptions,
            name=name,
        )
        self._metrics = CircuitBreakerMetrics()
        self._lock = threading.RLock()
        self._ctx_local = threading.local()
        self._core = BreakerCore(
            fail_max=failure_threshold,
            reset_timeout=recovery_timeout,
            success_threshold=half_open_limit,
            expected_exceptions=self._config.expected_exceptions,
            name=name,
            on_state_change=self._on_state_change,
        )

    def _on_state_change(self, old: str, new: str) -> None:
        with self._lock:
            self._metrics.state_changes += 1
            self._metrics.last_state_change_time = time.monotonic()
            changes = self._metrics.state_changes
        if new == "open":
            _notify_state_listeners({
                "name": self._core.name,
                "state": CircuitState.OPEN.value,
                "state_changes": changes,
            })

    @property
    def config(self) -> CircuitBreakerConfig:
        # 副本：外部改 config 不得与 core 判定脱节/崩 _open_error。
        return CircuitBreakerConfig(
            failure_threshold=self._core.fail_max,
            recovery_timeout=self._core.reset_timeout,
            half_open_limit=self._core.success_threshold,
            expected_exceptions=self._config.expected_exceptions,
            name=self._core.name,
        )

    @property
    def state(self) -> CircuitState:
        return {
            "closed": CircuitState.CLOSED,
            "open": CircuitState.OPEN,
            "half_open": CircuitState.HALF_OPEN,
        }[self._core.state]

    @property
    def metrics(self) -> CircuitBreakerMetrics:
        with self._lock:
            return CircuitBreakerMetrics(**self._metrics.to_dict())

    def _open_error(self) -> CircuitOpenError:
        return CircuitOpenError(
            name=self._core.name,
            message=(
                f"Circuit breaker '{self._core.name}' is OPEN. "
                f"Failures: {self._core.fail_counter}/"
                f"{self._core.fail_max}. "
                f"Retry after: {self._core.reset_timeout:.1f}s"
            ),
        )

    def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        func = _cv.callable_func(func)
        try:
            result = self._core.call(func, *args, **kwargs)
        except BreakerUnavailable:
            with self._lock:
                self._metrics.total_calls += 1
                self._metrics.rejected_calls += 1
            raise self._open_error() from None
        except BaseException as exc:
            if isinstance(exc, self._config.expected_exceptions):
                with self._lock:
                    self._metrics.total_calls += 1
                    self._metrics.failure_calls += 1
                    self._metrics.last_failure_time = time.monotonic()
            raise
        with self._lock:
            self._metrics.total_calls += 1
            self._metrics.success_calls += 1
            self._metrics.last_success_time = time.monotonic()
        return result

    def reset(self) -> None:
        with self._lock:
            self._core.reset()
            self._metrics.reset()

    def __enter__(self) -> "CircuitBreaker":
        # 准入票（I/J v23）：half-open 试探单飞封顶与 call 同一门，
        # 票存 thread-local 栈，同一实例并发/嵌套 with 不串票。
        try:
            ticket = self._core.admit()
        except BreakerUnavailable:
            with self._lock:
                self._metrics.total_calls += 1
                self._metrics.rejected_calls += 1
            raise self._open_error() from None
        stack = getattr(self._ctx_local, "stack", None)
        if stack is None:
            stack = self._ctx_local.stack = []
        stack.append(ticket)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        stack = getattr(self._ctx_local, "stack", None) or []
        ticket = stack.pop() if stack else None
        # 结果记账仍经 BreakerCore/pybreaker：重放成败信号。
        if exc_type is None:
            outcome = "success"
            with self._lock:
                self._metrics.total_calls += 1
                self._metrics.success_calls += 1
                self._metrics.last_success_time = time.monotonic()
        elif issubclass(exc_type, self._config.expected_exceptions):
            outcome = "failure"
            with self._lock:
                self._metrics.total_calls += 1
                self._metrics.failure_calls += 1
                self._metrics.last_failure_time = time.monotonic()
        else:
            outcome = "neutral"
            with self._lock:
                self._metrics.total_calls += 1
        if ticket is not None:
            self._core.complete(ticket, outcome)
        elif outcome == "success":
            self._core.record_success()
        elif outcome == "failure":
            self._core.record_failure()
        return False

    def __repr__(self) -> str:
        return (
            f"CircuitBreaker(name={self._core.name!r}, "
            f"state={self.state.value}, "
            f"failures={self._core.fail_counter}/"
            f"{self._core.fail_max})"
        )
