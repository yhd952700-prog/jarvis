"""Rate limiter 语义外壳（trigger 分片A）。

限流计数判定唯一权威是 limits（经 src.common.rate_counting
RateCounter 单出口）；本模块只保留既有 API/指标契约。
token-bucket 映射与语义迁移见 rate_counting 模块头。
"""

import functools
import os
import threading
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Optional

from src.common import resilience_value as rv
from src.common.rate_counting import get_rate_counter, validate_bucket_params
from src.resilience.decorator import CallDecoratorMixin


class RateLimitUnit(Enum):
    PER_SECOND = "per_second"
    PER_MINUTE = "per_minute"
    PER_HOUR = "per_hour"


class RateLimitExceededError(Exception):
    def __init__(self, name: str = "rate_limiter", message: str = None):
        try:
            name = rv.name(name)
        except ValueError:
            name = "rate_limiter"
        self.name = name
        super().__init__(rv.error_message(
            message, f"Rate limit exceeded for '{name}'."))


@dataclass
class RateLimiterMetrics:
    total_requests: int = 0
    allowed_requests: int = 0
    rejected_requests: int = 0
    total_wait_time: float = 0.0
    max_wait_time: float = 0.0

    def to_dict(self) -> dict:
        return {
            "total_requests": rv.count(self.total_requests),
            "allowed_requests": rv.count(self.allowed_requests),
            "rejected_requests": rv.count(self.rejected_requests),
            "total_wait_time": rv.duration(self.total_wait_time),
            "max_wait_time": rv.duration(self.max_wait_time),
        }

    def reset(self) -> None:
        self.__init__()


@dataclass
class RateLimiterConfig:
    rate: float = 10.0
    unit: RateLimitUnit = RateLimitUnit.PER_SECOND
    burst_capacity: float = 10.0
    name: str = "default"

    def __post_init__(self):
        self.rate = rv.number(
            self.rate, "rate", lo=0.0, hi=rv.MAX_RATE, lo_open=True)
        if isinstance(self.unit, str):
            try:
                self.unit = RateLimitUnit(self.unit)
            except ValueError:
                raise ValueError(
                    "unit must be a RateLimitUnit") from None
        if not isinstance(self.unit, RateLimitUnit):
            raise ValueError("unit must be a RateLimitUnit")
        self.burst_capacity = rv.number(
            self.burst_capacity, "burst_capacity",
            lo=0.0, hi=rv.MAX_RATE, lo_open=True)
        self.name = rv.name(self.name)

    @property
    def refill_rate(self) -> float:
        if self.unit == RateLimitUnit.PER_SECOND:
            return self.rate
        if self.unit == RateLimitUnit.PER_MINUTE:
            return self.rate / 60.0
        if self.unit == RateLimitUnit.PER_HOUR:
            return self.rate / 3600.0
        return self.rate


class TokenBucketRateLimiter(CallDecoratorMixin):
    """limits 计数 + 既有契约外壳（try_acquire / acquire / decorator）。"""

    def __init__(
        self,
        rate: float = 10.0,
        unit: RateLimitUnit = RateLimitUnit.PER_SECOND,
        burst_capacity: float = 10.0,
        name: str = "default",
    ):
        self._config = RateLimiterConfig(
            rate=rate, unit=unit, burst_capacity=burst_capacity, name=name,
        )
        validate_bucket_params(burst_capacity, self._config.refill_rate)
        self._counter = get_rate_counter()
        self._key = f"resilience:{name}:{uuid.uuid4().hex}"
        self._metrics = RateLimiterMetrics()
        self._lock = threading.Lock()
        self._waiters = 0

    # config: inherited sole authority (CallDecoratorMixin),
    # which honours _judged_config below.

    @staticmethod
    def _max_waiters() -> int:
        raw = (os.environ.get(
            "JARVIS_RATE_LIMIT_MAX_WAITERS") or "").strip()
        try:
            value = int(raw) if raw else 64
        except ValueError:
            value = 64
        return max(1, min(4096, value))

    @property
    def metrics(self) -> RateLimiterMetrics:
        with self._lock:
            return RateLimiterMetrics(**self._metrics.to_dict())

    def _judged_config(self) -> RateLimiterConfig:
        # Mutated fields must not widen the limiter: re-judge the
        # live config at every use (sole judgement in __post_init__).
        return RateLimiterConfig(
            rate=self._config.rate, unit=self._config.unit,
            burst_capacity=self._config.burst_capacity,
            name=self._config.name)

    @property
    def available_tokens(self) -> float:
        config = self._judged_config()
        return float(self._counter.bucket_remaining(
            self._key, capacity=config.burst_capacity,
            refill_rate=config.refill_rate,
        ))

    def _hit(self, tokens: float):
        config = self._judged_config()
        return self._counter.hit_bucket(
            self._key, capacity=config.burst_capacity,
            refill_rate=config.refill_rate, cost=tokens,
        )

    def try_acquire(self, tokens: float = 1.0) -> bool:
        hit = self._hit(tokens)
        with self._lock:
            self._metrics.total_requests += 1
            if hit.allowed:
                self._metrics.allowed_requests += 1
            else:
                self._metrics.rejected_requests += 1
        return hit.allowed

    def _check_tokens_fit(self, tokens: float) -> None:
        config = self._judged_config()
        validate_bucket_params(
            config.burst_capacity, config.refill_rate, tokens)
        if float(tokens) > config.burst_capacity:
            raise ValueError("tokens exceed burst_capacity; never fits")

    def acquire(self, tokens: float = 1.0, timeout: Optional[float] = None) -> bool:
        timeout = rv.timeout_or_none(timeout)
        self._check_tokens_fit(tokens)
        start = time.monotonic()
        with self._lock:
            self._metrics.total_requests += 1
        # Bounded waiters (I/J v74): acquire() admitted every
        # caller into the poll loop without limit (probe: 20/20
        # waiting on an exhausted bucket), so a stalled refill
        # piled caller threads without bound.  The first hit is
        # free; only a caller that must actually wait takes a
        # waiter slot, and a full queue fails fast (False,
        # counted rejected) instead of joining the pile.  The
        # slot is released on every exit.
        slot_held = False
        try:
            while True:
                hit = self._hit(tokens)
                if hit.allowed:
                    with self._lock:
                        self._metrics.allowed_requests += 1
                        waited = time.monotonic() - start
                        self._metrics.total_wait_time += waited
                        self._metrics.max_wait_time = max(
                            self._metrics.max_wait_time, waited)
                    return True
                if not slot_held:
                    with self._lock:
                        if self._waiters >= self._max_waiters():
                            self._metrics.rejected_requests += 1
                            return False
                        self._waiters += 1
                        slot_held = True
                wait = max(0.001, hit.reset_time - time.time())
                if timeout is not None:
                    remaining = timeout - (time.monotonic() - start)
                    if remaining <= 0:
                        with self._lock:
                            self._metrics.rejected_requests += 1
                        return False
                    wait = min(wait, remaining)
                time.sleep(min(wait, 0.05))
        finally:
            if slot_held:
                with self._lock:
                    self._waiters = max(0, self._waiters - 1)

    def wait_time(self, tokens: float = 1.0) -> float:
        self._check_tokens_fit(tokens)
        if self.available_tokens >= tokens:
            return 0.0
        config = self._judged_config()
        reset = self._counter.bucket_reset_time(
            self._key, capacity=config.burst_capacity,
            refill_rate=config.refill_rate,
        )
        return max(0.0, reset - time.time())

    def reset(self) -> None:
        config = self._judged_config()
        self._counter.clear_bucket(
            self._key, capacity=config.burst_capacity,
            refill_rate=config.refill_rate,
        )
        with self._lock:
            self._metrics.reset()

    def __call__(self, func: Callable) -> Callable:
        rv.callable_func(func, "rate-limited target")

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if not self.acquire():
                # Waiter queue full (v74): never run the target
                # unthrottled over a refused acquire.
                raise RateLimitExceededError(name=self._config.name)
            return rv.reject_awaitable(
                func(*args, **kwargs), "rate-limited target")
        return wrapper

    def __repr__(self) -> str:
        return (
            f"TokenBucketRateLimiter(name={self._config.name!r}, "
            f"rate={self._config.rate}/{self._config.unit.value}, "
            f"burst={self._config.burst_capacity}, "
            f"tokens={self.available_tokens:.2f})"
        )


def rate_limited(
    rate: float = 10.0,
    unit: RateLimitUnit = RateLimitUnit.PER_SECOND,
    burst_capacity: float = 10.0,
    name: str = "default",
    blocking: bool = True,
) -> Callable:
    blocking = rv.flag(blocking, "blocking")
    limiter = TokenBucketRateLimiter(
        rate=rate, unit=unit, burst_capacity=burst_capacity, name=name,
    )

    def decorator(func: Callable) -> Callable:
        rv.callable_func(func, "rate-limited target")

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if blocking:
                if not limiter.acquire():
                    raise RateLimitExceededError(name=name)
            elif not limiter.try_acquire():
                raise RateLimitExceededError(
                    name=name,
                    message=(f"Rate limit exceeded for "
                             f"'{limiter.config.name}': {rate} per "
                             f"{limiter.config.unit.value}"),
                )
            return rv.reject_awaitable(
                func(*args, **kwargs), "rate-limited target")
        return wrapper
    return decorator
