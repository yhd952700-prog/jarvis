"""限流计数判定唯一权威（trigger 分片A，2026-12-19 Hughes 令装入）。

底座 limits 5.8.0（MIT，dist-info License-Expression 实测）：计数、
窗口到期与 remaining/reset 判定全部委托 limits 策略
（MovingWindow / FixedWindow + MemoryStorage），本模块只做适配外壳——
参数校验、token-bucket 参数映射、结果归一。禁止再手写计数第二实现。

token-bucket 映射（语义迁移登记）：capacity=burst、窗口=
capacity/refill_rate 秒的 moving window。旧连续补充（逐秒滴入）改为
窗口到期返回；burst 上限与长期速率不变，短时恢复粒度变粗。
limits 原生粒度 1 秒，经其 Granularity 扩展点登记 centisecond
（10ms）子类保子秒窗口，策略/存储判定仍全归 limits。

fail-closed：参数非法抛 RateCountingError；limits 缺失同抛，
不回落手写计数。http_limits 请求体大小面非计数语义，不经此出口。

Daily entry landed patrol-entry-wiring8: text-tools
``rate-limit-check`` simulates hits on a fresh counter via this
exit (real-backend cutover still owed).
"""

from __future__ import annotations

import fnmatch
import math
import threading
import time
from dataclasses import dataclass
from typing import Optional

__all__ = ["RateCounter", "RateCountingError", "RateHit", "get_rate_counter",
           "validate_bucket_params"]


class RateCountingError(RuntimeError):
    """限流计数不可用/参数非法（fail-closed，绝不静默放行）。"""


@dataclass(frozen=True)
class RateHit:
    allowed: bool
    remaining: float
    reset_time: float  # epoch 秒
    limit: float


MAX_KEY = 512
MAX_LIMIT = 10 ** 9
MAX_WINDOW_SECONDS = 366 * 86400.0
MAX_BUCKET_AMOUNT = 10 ** 12


def _check_key(key) -> str:
    if (not isinstance(key, str) or not key or len(key) > MAX_KEY
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in key)):
        raise RateCountingError(
            "rate limit key must be bounded single-line text")
    return key


def _check_namespace(namespace) -> str:
    if (not isinstance(namespace, str) or not namespace
            or len(namespace) > 128
            or any(not (ch.isalnum() or ch in "._:-")
                   for ch in namespace)):
        raise RateCountingError(
            "rate limit namespace must be a bounded token")
    return namespace


def _check_positive_number(name: str, value,
                           hi: float = MAX_BUCKET_AMOUNT) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RateCountingError(f"{name} must be a positive finite number")
    try:
        number = float(value)
    except OverflowError:
        raise RateCountingError(
            f"{name} must be a positive finite number") from None
    if not math.isfinite(number) or number <= 0 or number > hi:
        raise RateCountingError(f"{name} must be a positive finite number")
    return number


def validate_bucket_params(capacity, refill_rate, cost=1) -> None:
    _check_positive_number("capacity", capacity)
    _check_positive_number("refill_rate", refill_rate)
    _check_positive_number("cost", cost)


def _check_limit_window(limit, window_seconds) -> tuple[int, float]:
    if (isinstance(limit, bool) or not isinstance(limit, int)
            or limit < 1 or limit > MAX_LIMIT):
        raise RateCountingError("limit must be a bounded positive int")
    return limit, _check_positive_number(
        "window_seconds", window_seconds, hi=MAX_WINDOW_SECONDS)


class RateCounter:
    """limits 适配计数器：一个 MemoryStorage、三策略，key 隔离。"""

    def __init__(self, namespace: str = "jarvis"):
        try:
            from limits.limits import Granularity, RateLimitItem
            from limits.storage import MemoryStorage
            from limits.strategies import (
                FixedWindowRateLimiter,
                MovingWindowRateLimiter,
            )
        except Exception as exc:  # fail-closed，不回落手写计数
            raise RateCountingError(f"limits unavailable for rate counting: {exc!r}") from exc

        class _PerCentisecond(RateLimitItem):
            GRANULARITY = Granularity(0.01, "centisecond")  # type: ignore[arg-type]

        class _NoPerHitTimerStorage(MemoryStorage):  # type: ignore[misc,valid-type]
            """limits MemoryStorage，但绝不逐 hit 建 Timer 线程。

            上游 ``__schedule_expiry`` 在每次 acquire/incr 时检查其
            10ms expiry Timer 是否已死，死了就在**调用线程**上
            ``threading.Timer(...).start()``。网关限流中间件在事件
            循环线程上调 hit，于是几乎每个请求都在循环上建一条
            线程；``Thread.start()`` 末尾 ``_started.wait()`` 无超时，
            正是 D-1「新线程跑不起来则整站僵死」机制（anyio/默认池/
            identity lane 已护，此处漏护）。Windows run 50909924529
            watchdog 栈实证：主线程卡在 rate_limiter ->
            memory.__schedule_expiry -> threading.start，L04/L06
            HTTP 0 约 7 分钟，网关 CPU 仅 13s（非算力饥饿）。

            expiry Timer 只做内存修剪，判定本身按事件时间戳计算、
            不依赖它。修剪改由 RateCounter 在 hit 路径上按间隔
            惰性执行（纯内存 bisect，key 数有桶上限约束），零新线程。
            私有方法名按上游 5.8.0 实测；若上游改名，override 失效
            会被 test_ci_i_win_20261221 的逐 hit 建线程钉子抓住。
            """

            def _MemoryStorage__schedule_expiry(self) -> None:  # noqa: N802
                return None

            def prune_expired(self) -> None:
                self._MemoryStorage__expire_events()

        self._item_cls = _PerCentisecond
        self._namespace = _check_namespace(namespace)
        storage = _NoPerHitTimerStorage()
        # 构造期上游已 start 一条 10ms Timer（构造发生在启动期，
        # 非请求路径）；取消并 join 它，此后本 storage 永不建线程。
        # 只 cancel 不 join 时 Timer 线程异步退出：构造后立刻量
        # 线程数会把这条将死线程算进基线，它在随后首个请求窗内
        # 消失，线程数 28->27 误报「新建线程」（CI 实证，本机
        # 复现同形）。join 后构造返回即无残留线程，确定性成立。
        try:
            storage.timer.cancel()
            storage.timer.join()
        except Exception:  # noqa: BLE001 - 取消失败只多跑一次修剪
            pass
        self._storage = storage
        self._moving = MovingWindowRateLimiter(storage)
        self._fixed = FixedWindowRateLimiter(storage)
        self._lock = threading.RLock()
        self._items: dict = {}
        self._seen: set = set()  # (strategy, item_key, key) 供 pattern 清理
        # 惰性修剪间隔：事件只经 hit 增长，hit 时顺带修剪即有界；
        # 无流量时不修剪也不增长。1s 一次、全 key bisect，成本有界。
        self._prune_interval_s = 1.0
        self._last_prune_at = time.monotonic()

    # -- 内部 ------------------------------------------------------------
    def _item(self, amount: int, window_seconds: float):
        multiples = max(1, round(window_seconds * 100))
        cache_key = (amount, multiples)
        item = self._items.get(cache_key)
        if item is None:
            item = self._item_cls(amount, multiples, namespace=self._namespace)
            self._items[cache_key] = item
        return item

    def _hit(self, strategy, key: str, amount: int,
             window_seconds: float, cost: int, limit: float,
             scale: float = 1.0) -> RateHit:
        item = self._item(amount, window_seconds)
        with self._lock:
            now = time.monotonic()
            if now - self._last_prune_at >= self._prune_interval_s:
                self._last_prune_at = now
                self._storage.prune_expired()
            self._seen.add((strategy, item, key))
            allowed = strategy.hit(item, key, cost=cost)
            stats = strategy.get_window_stats(item, key)
        return RateHit(
            allowed=bool(allowed),
            remaining=max(0.0, stats.remaining / scale),
            reset_time=float(stats.reset_time),
            limit=limit,
        )

    def _bucket_shape(self, capacity, refill_rate, cost):
        validate_bucket_params(capacity, refill_rate, cost)
        scale = 1.0
        if not float(capacity).is_integer() or not float(cost).is_integer():
            scale = 100.0
        amount = int(round(float(capacity) * scale))
        cost_i = int(round(float(cost) * scale))
        if amount < 1 or cost_i < 1:
            raise RateCountingError("capacity/cost below counting resolution")
        if amount > MAX_BUCKET_AMOUNT or cost_i > MAX_BUCKET_AMOUNT:
            raise RateCountingError("capacity/cost above counting bound")
        window = float(capacity) / float(refill_rate)
        if not math.isfinite(window) or window > MAX_WINDOW_SECONDS:
            raise RateCountingError("bucket window above counting bound")
        return amount, window, cost_i, scale

    # -- token bucket 面 ---------------------------------------------------
    def hit_bucket(self, key, *, capacity, refill_rate, cost=1) -> RateHit:
        _check_key(key)
        amount, window, cost_i, scale = self._bucket_shape(capacity, refill_rate, cost)
        return self._hit(self._moving, key, amount, window, cost_i,
                         float(capacity), scale)

    def bucket_remaining(self, key, *, capacity, refill_rate) -> float:
        _check_key(key)
        amount, window, _cost, scale = self._bucket_shape(capacity, refill_rate, 1)
        item = self._item(amount, window)
        with self._lock:
            stats = self._moving.get_window_stats(item, key)
        return max(0.0, stats.remaining / scale)

    def bucket_reset_time(self, key, *, capacity, refill_rate) -> float:
        _check_key(key)
        amount, window, _cost, _scale = self._bucket_shape(capacity, refill_rate, 1)
        item = self._item(amount, window)
        with self._lock:
            return float(self._moving.get_window_stats(item, key).reset_time)

    def clear_bucket(self, key, *, capacity, refill_rate) -> None:
        _check_key(key)
        amount, window, _cost, _scale = self._bucket_shape(capacity, refill_rate, 1)
        item = self._item(amount, window)
        with self._lock:
            self._moving.clear(item, key)
            self._seen.discard((self._moving, item, key))

    # -- 窗口面 ------------------------------------------------------------
    def hit_moving(self, key, *, limit, window_seconds, cost=1) -> RateHit:
        _check_key(key)
        limit, window = _check_limit_window(limit, window_seconds)
        if (isinstance(cost, bool) or not isinstance(cost, int)
                or cost < 1 or cost > MAX_LIMIT):
            raise RateCountingError("cost must be a bounded positive int")
        return self._hit(self._moving, key, limit, window, cost, float(limit))

    def hit_fixed(self, key, *, limit, window_seconds, cost=1) -> RateHit:
        _check_key(key)
        limit, window = _check_limit_window(limit, window_seconds)
        if (isinstance(cost, bool) or not isinstance(cost, int)
                or cost < 1 or cost > MAX_LIMIT):
            raise RateCountingError("cost must be a bounded positive int")
        return self._hit(self._fixed, key, limit, window, cost, float(limit))

    # -- 清理 --------------------------------------------------------------
    def clear_key(self, key) -> int:
        _check_key(key)
        cleared = 0
        with self._lock:
            for strategy, item, seen_key in list(self._seen):
                if seen_key == key:
                    strategy.clear(item, seen_key)
                    self._seen.discard((strategy, item, seen_key))
                    cleared += 1
        return cleared

    def clear_pattern(self, pattern: str) -> int:
        _check_key(pattern)
        cleared = 0
        with self._lock:
            for strategy, item, seen_key in list(self._seen):
                if fnmatch.fnmatch(seen_key, pattern):
                    strategy.clear(item, seen_key)
                    self._seen.discard((strategy, item, seen_key))
                    cleared += 1
        return cleared

    def snapshot(self) -> dict:
        with self._lock:
            keys = {key for _s, _i, key in self._seen}
        return {"authority": "limits", "tracked_keys": len(keys)}


_shared: Optional[RateCounter] = None
_shared_lock = threading.Lock()


def get_rate_counter() -> RateCounter:
    """进程共享计数器（独立桶壳层以 uuid key 隔离，避免多 storage 线程）。"""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = RateCounter(namespace="jarvis-shared")
        return _shared
