"""熔断判定唯一权威（trigger 分片A，2026-12-19 Hughes 令装入）。

底座 pybreaker 1.4.1（BSD-3-Clause，dist-info LICENSE 实测）：状态机、
连续失败计数、半开成功阈值、冷却后半开全部委托 pybreaker，本模块只做
适配外壳——参数校验、expected_exceptions 过滤、原异常透传、状态名归一、
监听转发与健康面快照。禁止再手写熔断状态机第二实现。

语义迁移登记：closed 状态一次成功清零连续失败计数（pybreaker 语义；
model_gateway router/load_balancer 旧实现为递减 1，现统一清零）。
ProviderHealthRegistry（指数冷却+全冷却仍全试）语义不同，未并入，
登记剩余另行立项。

fail-closed：参数非法抛 ValueError；pybreaker 缺失抛 RuntimeError，
不回落手写状态机。

Daily entry landed patrol-entry-wiring9: text-tools
``circuit-breaker-check`` simulates consecutive failures on a fresh
breaker via this exit (real-backend cutover still owed).
"""

from __future__ import annotations

import threading
import time
import weakref
from typing import Any, Callable, Optional

from src.common import circuit_value as _cv
from src.common import resilience_value as _rv

__all__ = ["BreakerCore", "BreakerShellMixin", "BreakerUnavailable",
           "breaker_snapshot"]


class BreakerUnavailable(RuntimeError):
    """熔断打开期间的拒绝（适配层统一异常，壳层再翻译为自有类型）。"""

    def __init__(self, name: str = "circuit_breaker"):
        self.name = _cv.name_or_empty(name) or "circuit_breaker"
        super().__init__(
            f"Circuit breaker '{self.name}' is OPEN. Calls are rejected.")


class _Excluded(Exception):
    """非 expected 异常的包装：pybreaker exclude 之，不计数不重置。"""

    def __init__(self, original: BaseException):
        self.original = original
        super().__init__(str(original))


_registry: "weakref.WeakSet[BreakerCore]" = weakref.WeakSet()
_registry_lock = threading.Lock()


def _state_name(state: Any) -> str:
    return _cv.judged_state(state)


class BreakerCore:
    """pybreaker 适配核心：判定唯一权威在 pybreaker，本类只做外壳。"""

    def __init__(
        self,
        *,
        fail_max: int = 5,
        reset_timeout: float = 30.0,
        success_threshold: int = 1,
        expected_exceptions: tuple = (Exception,),
        name: str = "default",
        on_state_change: Optional[Callable[[str, str], None]] = None,
    ):
        fail_max = _cv.threshold("fail_max", fail_max)
        success_threshold = _cv.threshold(
            "success_threshold", success_threshold)
        reset_timeout = _cv.reset_timeout(reset_timeout)
        expected_exceptions = _cv.expected_exceptions(expected_exceptions)
        on_state_change = _cv.listener(on_state_change)
        name = _cv.name(name)
        try:
            import pybreaker
        except Exception as exc:  # fail-closed，不回落手写状态机
            raise RuntimeError("pybreaker unavailable for circuit breaking") from exc

        self.name = name
        self.fail_max = fail_max
        self.reset_timeout = reset_timeout
        self.success_threshold = success_threshold
        self._expected = expected_exceptions
        self._on_state_change = on_state_change
        self._opened_at: Optional[float] = None
        self._lock = threading.RLock()
        # 并发准入簿记（I/J v23 实测根因）：pybreaker ``call`` 全程持
        # 其内部锁执行 func——20 路 0.2s 调用被串行成 4.0s、峰值并发
        # 1，half-open 试探更把排队者拖到试探结束才放行/拒绝。本壳
        # 改为准入+记账在锁内、真实执行在锁外：closed 不限并发，
        # half-open 同时试探数封顶 success_threshold（超出立即拒绝，
        # fallback 层走降级），状态迁移递增 epoch，迁移前准入的
        # stale 结果不记账（迟到成功不关已重开的闸、迟到失败不续
        # 冷却）。判定（计数/阈值/迁移）仍全部委托 pybreaker。
        self._epoch = 0
        self._probes_in_flight = 0
        core = self

        class _Listener(pybreaker.CircuitBreakerListener):
            def state_change(self, cb, old_state, new_state):  # noqa: ANN001
                old, new = _state_name(old_state), _state_name(new_state)
                if old != new:
                    core._epoch += 1
                if new == "open":
                    core._opened_at = time.monotonic()
                if old != new and core._on_state_change is not None:
                    try:
                        core._on_state_change(old, new)
                    except Exception:  # noqa: BLE001 监听失败不反噬熔断
                        pass

        self._cb = pybreaker.CircuitBreaker(
            fail_max=fail_max,
            reset_timeout=reset_timeout,
            success_threshold=success_threshold,
            exclude=[_Excluded],
            listeners=[_Listener()],
            name=self.name,
            throw_new_error_on_trip=False,
        )
        self._pybreaker_error = pybreaker.CircuitBreakerError
        with _registry_lock:
            _registry.add(self)

    # -- 状态呈现（迁移判定仍归 pybreaker：到期调其 half_open） ----------
    @property
    def state(self) -> str:
        with self._lock:
            current = _state_name(self._cb.current_state)
            opened_at = _cv.moment(getattr(self, "_opened_at", None))
            try:
                reset_timeout = _cv.reset_timeout(
                    getattr(self, "reset_timeout", None))
            except ValueError:
                reset_timeout = None
            if (current == "open" and opened_at is not None
                    and reset_timeout is not None
                    and time.monotonic() - opened_at >= reset_timeout):
                self._cb.half_open()
                current = _state_name(self._cb.current_state)
            return current

    @property
    def fail_counter(self) -> int:
        return _cv.count(getattr(self._cb, "fail_counter", None))

    @property
    def success_counter(self) -> int:
        return _cv.count(getattr(self._cb, "success_counter", None))

    def can_execute(self) -> bool:
        with self._lock:
            state = self.state
            if state == "open":
                return False
            if state == "half_open":
                return self._probes_in_flight < self.success_threshold
            return True

    # -- 准入/完成（执行在锁外，判定仍归 pybreaker） --------------------
    def admit(self) -> tuple:
        """准入一票：返回 (epoch, is_probe)；open/试探满额抛拒绝。"""
        with self._lock:
            state = self.state
            if state == "open":
                raise BreakerUnavailable(self.name)
            if state == "half_open":
                if self._probes_in_flight >= self.success_threshold:
                    raise BreakerUnavailable(self.name)
                self._probes_in_flight += 1
                return (self._epoch, True)
            return (self._epoch, False)

    def complete(self, ticket: tuple, outcome: str) -> None:
        """记账一票结果：success/failure/neutral，stale 票不记账。"""
        epoch, is_probe = ticket
        with self._lock:
            if is_probe and self._probes_in_flight > 0:
                self._probes_in_flight -= 1
            if epoch != self._epoch:
                return  # 准入后状态已迁移：迟到结果不改判定
            if outcome == "success":
                self._record_success_locked()
            elif outcome == "failure":
                self._record_failure_locked()
            # neutral（非 expected 异常/接线错误）：不计数不重置。

    def _record_success_locked(self) -> None:
        if self.state == "open":
            return  # 冷却未到期时的成功不关闸（旧语义）
        self._cb.call(lambda: None)

    def _record_failure_locked(self) -> None:
        if self.state == "open":
            # 已打开期间再失败：续冷却（旧 router/LB 语义），
            # 迁移判定仍由 pybreaker open() 执行。
            self._cb.open()
            self._opened_at = time.monotonic()
            return
        try:
            self._cb.call(_raise_counted)
        except _CountedFailure:
            pass

    # -- 调用 ------------------------------------------------------------
    def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        func = _cv.callable_func(func)
        ticket = self.admit()
        try:
            result = func(*args, **kwargs)
        except BaseException as exc:
            self.complete(
                ticket,
                "failure" if isinstance(exc, self._expected)
                else "neutral")
            raise
        try:
            result = _rv.reject_awaitable(
                result, "circuit breaker call target")
        except BaseException:
            # async 接线错误不是下游成败：不计数不重置。
            self.complete(ticket, "neutral")
            raise
        self.complete(ticket, "success")
        return result

    # -- 记账式外壳（router/load_balancer：结果已发生，只记账） ----------
    def record_failure(self) -> None:
        with self._lock:
            self._record_failure_locked()

    def record_success(self) -> None:
        with self._lock:
            self._record_success_locked()

    def reset(self) -> None:
        with self._lock:
            self._cb.close()
            self._opened_at = None

    def force_half_open(self) -> None:
        """恢复/壳赋值用：先跳闸（若未开）再进半开，迁移仍归 pybreaker。"""
        with self._lock:
            if self.state == "half_open":
                return
            if self.state == "closed":
                for _ in range(self.fail_max):
                    self.record_failure()
            self._cb.half_open()
            self._opened_at = None


class _CountedFailure(Exception):
    pass


def _raise_counted():
    raise _CountedFailure()


def breaker_snapshot() -> dict:
    """健康面快照：只读计数，不摊内部对象。"""
    with _registry_lock:
        cores = list(_registry)
    counts = {"closed": 0, "open": 0, "half_open": 0}
    open_names = []
    for core in cores:
        try:
            state = core.state
        except Exception:  # noqa: BLE001 健康面不因单核失败中断
            continue
        if state in counts:
            counts[state] += 1
        clean_name = _cv.name_or_empty(getattr(core, "name", None))
        if state == "open" and clean_name and len(open_names) < 20:
            open_names.append(clean_name)
    return {
        "authority": "pybreaker",
        "total": sum(counts.values()),
        **counts,
        "open_names": open_names,
    }


class BreakerShellMixin:
    """熔断壳属性面唯一权威（backend-five20 分片 B）。

    model_gateway router.ModelCircuitBreaker 与 load_balancer.
    EndpointCircuitBreaker 此前各写一份相同的 state 映射
    （closed/open/half_open -> 各自枚举）、state setter
    （CLOSED 清零 / OPEN 按阈值记失败）、failure_count /
    success_count 兼容赋值面。判定仍归 BreakerCore/pybreaker；
    本 mixin 只收壳属性。子类声明 ``_breaker_state_enum`` 与
    ``_breaker_open_threshold()``，可选 ``_on_breaker_reset()``
    钩子（load_balancer 清半开簿记）。
    """

    _core: BreakerCore
    _breaker_state_enum: Any

    def _breaker_open_threshold(self) -> int:  # pragma: no cover
        raise NotImplementedError

    def _on_breaker_reset(self) -> None:
        """CLOSED 赋值后的子类簿记清理（缺省无）。"""

    @property
    def state(self) -> Any:
        enum = self._breaker_state_enum
        return {
            "closed": enum.CLOSED,
            "open": enum.OPEN,
            "half_open": enum.HALF_OPEN,
        }[self._core.state]

    @state.setter
    def state(self, value: Any) -> None:
        enum = self._breaker_state_enum
        if value == enum.CLOSED:
            self._core.reset()
            self._on_breaker_reset()
        elif value == enum.OPEN:
            for _ in range(_cv.threshold(
                    "failure_threshold", self._breaker_open_threshold())):
                self._core.record_failure()
        elif value == enum.HALF_OPEN:
            self._core.force_half_open()
        else:
            raise ValueError("state must be a breaker state enum member")

    @property
    def failure_count(self) -> int:
        return self._core.fail_counter

    @failure_count.setter
    def failure_count(self, value: int) -> None:
        # 兼容旧赋值面：合法非负 int 中只清零生效、其余无操作
        # （判定归 pybreaker）；垃圾/bool 拒绝，False 不得冒充 0 清零。
        if _cv.restore_count("failure_count", value) == 0:
            self._core.reset()

    @property
    def success_count(self) -> int:
        return self._core.success_counter

    @success_count.setter
    def success_count(self, value: int) -> None:
        _cv.restore_count("success_count", value)
        # 判定归 pybreaker，合法 int 旧赋值面保留为无操作
