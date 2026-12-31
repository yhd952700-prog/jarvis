"""Advanced rate limiting 语义外壳（trigger 分片A）。

限流计数判定唯一权威是 limits（经 src.common.rate_counting
RateCounter 单出口：token bucket->moving window 映射、sliding->
moving window、fixed->fixed window）；本模块保留策略/层级/结果/
表头契约。手写计数与内存后端状态机已删。
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from src.common.callback_value import judged_callbacks, register_callback
from src.common.listeners import ListenerRegistryMixin
from src.common.limit_value import (
    judged_header_int, judged_rate_key, judged_rate_limit,
    judged_rate_window,
)
from src.common.rate_counting import RateCounter


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class RateLimitStrategy(str, Enum):
    """Rate limiting strategies."""

    TOKEN_BUCKET = "token_bucket"
    SLIDING_WINDOW = "sliding_window"
    FIXED_WINDOW = "fixed_window"


class RateLimitTier(str, Enum):
    """Rate limit tiers for different user plans."""

    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class RateLimitStatus(str, Enum):
    """Status of a rate limit check."""

    ALLOWED = "allowed"
    LIMITED = "limited"
    EXCEEDED = "exceeded"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""

    allowed: bool
    status: RateLimitStatus
    limit: int
    remaining: int
    reset_time: float  # Unix timestamp when the limit resets
    retry_after: Optional[float] = None  # Seconds to wait before retrying
    key: str = ""
    strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RateLimitConfig:
    """Configuration for a rate limit rule."""

    name: str
    limit: int  # Maximum number of requests
    window: int  # Time window in seconds
    strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET
    burst: int = 0  # Additional burst capacity (for token bucket)
    scope: str = "global"  # Scope: global, user, ip, endpoint
    tier: RateLimitTier = RateLimitTier.FREE


@dataclass
class RateLimitHeaders:
    """Standard rate limit HTTP headers."""

    limit: int
    remaining: int
    reset: int  # Unix timestamp (seconds)
    retry_after: Optional[int] = None

    def to_dict(self) -> dict[str, str]:
        """Convert to HTTP headers dictionary."""
        headers = {
            "X-RateLimit-Limit": str(self.limit),
            "X-RateLimit-Remaining": str(self.remaining),
            "X-RateLimit-Reset": str(self.reset),
        }
        if self.retry_after is not None:
            headers["Retry-After"] = str(self.retry_after)
        return headers


# ---------------------------------------------------------------------------
# Backend shell + strategy shells (counting authority: limits)
# ---------------------------------------------------------------------------


class RateLimitBackend(ABC):
    """后端外壳接口：只暴露计数器与清理，判定归 limits。"""

    counter: RateCounter

    @abstractmethod
    def reset(self, key: str) -> None:
        ...

    @abstractmethod
    def reset_all(self, pattern: Optional[str] = None) -> int:
        ...


class MemoryRateLimitBackend(RateLimitBackend):
    """进程内后端外壳：持有一个 RateCounter（limits MemoryStorage）。"""

    def __init__(self) -> None:
        self.counter = RateCounter(namespace="jarvis-security")

    def reset(self, key: str) -> None:
        self.counter.clear_key(key)

    def reset_all(self, pattern: Optional[str] = None) -> int:
        if pattern is None:
            return self.counter.clear_pattern("*")
        return self.counter.clear_pattern(pattern)

    def cleanup_expired(self) -> int:
        # limits MemoryStorage 自行到期清理，无手写过期簿记。
        return 0


def _result(hit, *, key, strategy, limit, metadata=None) -> RateLimitResult:
    now = time.time()
    return RateLimitResult(
        allowed=hit.allowed,
        status=RateLimitStatus.ALLOWED if hit.allowed else RateLimitStatus.LIMITED,
        limit=limit,
        remaining=int(hit.remaining),
        reset_time=hit.reset_time,
        retry_after=None if hit.allowed else max(0.0, hit.reset_time - now),
        key=key,
        strategy=strategy,
        metadata=metadata or {},
    )


def _judged_check(key, limit, window):
    k = judged_rate_key(key)
    lim = judged_rate_limit(limit)
    win = judged_rate_window(window)
    if k is None or lim is None or win is None:
        raise ValueError("invalid rate limit key/limit/window")
    return k, lim, win


class TokenBucketLimiter:
    """Token bucket 壳：capacity=limit+burst、refill=limit/window。"""

    def __init__(self, backend: RateLimitBackend) -> None:
        self._backend = backend

    def check(self, key: str, limit: int, window: int, burst: int = 0,
              tokens_requested: int = 1) -> RateLimitResult:
        key, limit, window = _judged_check(key, limit, window)
        if isinstance(burst, bool) or not isinstance(burst, int) \
                or not 0 <= burst <= 1_000_000:
            raise ValueError("burst must be a bounded non-negative int")
        if isinstance(tokens_requested, bool) \
                or not isinstance(tokens_requested, int) \
                or not 1 <= tokens_requested <= 1_000_000:
            raise ValueError("tokens_requested must be a bounded positive int")
        capacity = limit + burst
        hit = self._backend.counter.hit_bucket(
            key, capacity=capacity, refill_rate=limit / window,
            cost=tokens_requested)
        return _result(hit, key=key, strategy=RateLimitStrategy.TOKEN_BUCKET,
                       limit=capacity,
                       metadata={"burst": burst, "refill_rate": limit / window})


class SlidingWindowLimiter:
    """Sliding window 壳：limits moving window 精确对应。"""

    def __init__(self, backend: RateLimitBackend) -> None:
        self._backend = backend

    def check(self, key: str, limit: int, window: int) -> RateLimitResult:
        key, limit, window = _judged_check(key, limit, window)
        hit = self._backend.counter.hit_moving(
            key, limit=limit, window_seconds=window)
        return _result(hit, key=key, strategy=RateLimitStrategy.SLIDING_WINDOW,
                       limit=limit)


class FixedWindowLimiter:
    """Fixed window 壳：limits fixed window 精确对应。"""

    def __init__(self, backend: RateLimitBackend) -> None:
        self._backend = backend

    def check(self, key: str, limit: int, window: int) -> RateLimitResult:
        key, limit, window = _judged_check(key, limit, window)
        hit = self._backend.counter.hit_fixed(
            key, limit=limit, window_seconds=window)
        return _result(hit, key=key, strategy=RateLimitStrategy.FIXED_WINDOW,
                       limit=limit)


# ---------------------------------------------------------------------------
# Tiered Rate Limits
# ---------------------------------------------------------------------------


class TieredRateLimits:
    """Tiered rate limit configurations for different user plans."""

    def __init__(self) -> None:
        self._configs: dict[str, dict[RateLimitTier, RateLimitConfig]] = defaultdict(dict)
        self._init_default_tiers()

    def _init_default_tiers(self) -> None:
        """Initialize default tiered rate limits."""
        # API requests per minute
        self.set_limit(
            "api_requests",
            RateLimitTier.FREE,
            RateLimitConfig(
                name="api_requests",
                limit=60,
                window=60,
                strategy=RateLimitStrategy.TOKEN_BUCKET,
                burst=20,
                scope="user",
                tier=RateLimitTier.FREE,
            ),
        )
        self.set_limit(
            "api_requests",
            RateLimitTier.PRO,
            RateLimitConfig(
                name="api_requests",
                limit=600,
                window=60,
                strategy=RateLimitStrategy.TOKEN_BUCKET,
                burst=200,
                scope="user",
                tier=RateLimitTier.PRO,
            ),
        )
        self.set_limit(
            "api_requests",
            RateLimitTier.ENTERPRISE,
            RateLimitConfig(
                name="api_requests",
                limit=6000,
                window=60,
                strategy=RateLimitStrategy.TOKEN_BUCKET,
                burst=1000,
                scope="user",
                tier=RateLimitTier.ENTERPRISE,
            ),
        )

        # Model inference per minute
        self.set_limit(
            "model_inference",
            RateLimitTier.FREE,
            RateLimitConfig(
                name="model_inference",
                limit=10,
                window=60,
                strategy=RateLimitStrategy.SLIDING_WINDOW,
                scope="user",
                tier=RateLimitTier.FREE,
            ),
        )
        self.set_limit(
            "model_inference",
            RateLimitTier.PRO,
            RateLimitConfig(
                name="model_inference",
                limit=100,
                window=60,
                strategy=RateLimitStrategy.SLIDING_WINDOW,
                scope="user",
                tier=RateLimitTier.PRO,
            ),
        )
        self.set_limit(
            "model_inference",
            RateLimitTier.ENTERPRISE,
            RateLimitConfig(
                name="model_inference",
                limit=1000,
                window=60,
                strategy=RateLimitStrategy.SLIDING_WINDOW,
                scope="user",
                tier=RateLimitTier.ENTERPRISE,
            ),
        )

        # Login attempts (fixed window, lower limits)
        self.set_limit(
            "login_attempts",
            RateLimitTier.FREE,
            RateLimitConfig(
                name="login_attempts",
                limit=5,
                window=300,  # 5 minutes
                strategy=RateLimitStrategy.FIXED_WINDOW,
                scope="ip",
                tier=RateLimitTier.FREE,
            ),
        )
        self.set_limit(
            "login_attempts",
            RateLimitTier.PRO,
            RateLimitConfig(
                name="login_attempts",
                limit=10,
                window=300,
                strategy=RateLimitStrategy.FIXED_WINDOW,
                scope="ip",
                tier=RateLimitTier.PRO,
            ),
        )
        self.set_limit(
            "login_attempts",
            RateLimitTier.ENTERPRISE,
            RateLimitConfig(
                name="login_attempts",
                limit=20,
                window=300,
                strategy=RateLimitStrategy.FIXED_WINDOW,
                scope="ip",
                tier=RateLimitTier.ENTERPRISE,
            ),
        )

    def set_limit(
        self,
        limit_name: str,
        tier: RateLimitTier,
        config: RateLimitConfig,
    ) -> None:
        """Set a rate limit configuration for a specific tier."""
        name = judged_rate_key(limit_name)
        if name is None or not isinstance(tier, RateLimitTier) \
                or not isinstance(config, RateLimitConfig) \
                or judged_rate_limit(config.limit) is None \
                or judged_rate_window(config.window) is None \
                or not isinstance(config.strategy, RateLimitStrategy) \
                or isinstance(config.burst, bool) \
                or not isinstance(config.burst, int) \
                or not 0 <= config.burst <= 1_000_000:
            raise ValueError("invalid rate limit configuration")
        self._configs[name][tier] = config

    def get_limit(
        self,
        limit_name: str,
        tier: RateLimitTier = RateLimitTier.FREE,
    ) -> Optional[RateLimitConfig]:
        """Get the rate limit config for a specific tier and limit name."""
        name = judged_rate_key(limit_name)
        if name is None or not isinstance(tier, RateLimitTier):
            return None
        return self._configs.get(name, {}).get(tier)

    def list_limits(self) -> list[str]:
        """List all available rate limit names."""
        return list(self._configs.keys())

    def get_all_tiers(self, limit_name: str) -> dict[RateLimitTier, RateLimitConfig]:
        """Get all tier configurations for a limit name."""
        name = judged_rate_key(limit_name)
        return dict(self._configs.get(name, {})) if name else {}


# ---------------------------------------------------------------------------
# Rate Limit Manager
# ---------------------------------------------------------------------------


class RateLimitManager(ListenerRegistryMixin):
    """Main rate limit manager coordinating strategies and backends.

    Provides a unified interface for rate limiting with support for
    multiple scopes (user, IP, endpoint), strategies, and tiered plans.
    """

    def __init__(
        self,
        backend: Optional[RateLimitBackend] = None,
        tiered_limits: Optional[TieredRateLimits] = None,
    ) -> None:
        """Initialize the rate limit manager.

        Args:
            backend: Storage backend. Defaults to in-memory.
            tiered_limits: Tiered rate limit configurations.
        """
        self._backend = backend or MemoryRateLimitBackend()
        self._tiered = tiered_limits or TieredRateLimits()

        self._token_bucket = TokenBucketLimiter(self._backend)
        self._sliding_window = SlidingWindowLimiter(self._backend)
        self._fixed_window = FixedWindowLimiter(self._backend)

        self._listeners: list[Callable[[RateLimitResult], None]] = []
        self._notification_threshold = 0.8  # Notify at 80% of limit

    # ---- Core check methods ----

    def check(
        self,
        key: str,
        limit: int,
        window: int,
        strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET,
        burst: int = 0,
    ) -> RateLimitResult:
        """Perform a rate limit check with the specified strategy.

        Args:
            key: Unique key for this rate limit (e.g. "user:123:api").
            limit: Maximum requests/tokens.
            window: Time window in seconds.
            strategy: Rate limiting strategy.
            burst: Burst capacity (token bucket only).

        Returns:
            RateLimitResult with the decision.
        """
        if isinstance(strategy, str) and not isinstance(
                strategy, RateLimitStrategy):
            try:
                strategy = RateLimitStrategy(strategy)
            except ValueError:
                raise ValueError("unknown rate limit strategy") from None
        if strategy == RateLimitStrategy.TOKEN_BUCKET:
            result = self._token_bucket.check(key, limit, window, burst)
        elif strategy == RateLimitStrategy.SLIDING_WINDOW:
            result = self._sliding_window.check(key, limit, window)
        elif strategy == RateLimitStrategy.FIXED_WINDOW:
            result = self._fixed_window.check(key, limit, window)
        else:
            raise ValueError("unknown rate limit strategy")

        # Notify listeners
        self._notify_listeners(result)

        return result

    def check_tiered(
        self,
        limit_name: str,
        identifier: str,
        tier: RateLimitTier = RateLimitTier.FREE,
        scope: Optional[str] = None,
    ) -> RateLimitResult:
        """Check a named rate limit for a specific user tier.

        Args:
            limit_name: Name of the rate limit (e.g. "api_requests").
            identifier: User/IP identifier.
            tier: User plan tier.
            scope: Override scope from config.

        Returns:
            RateLimitResult.
        """
        name = judged_rate_key(limit_name)
        ident = judged_rate_key(identifier)
        if name is None or ident is None:
            raise ValueError("invalid rate limit name/identifier")
        config = self._tiered.get_limit(name, tier)
        if config is None:
            # Fall back to free tier
            config = self._tiered.get_limit(name, RateLimitTier.FREE)
            if config is None:
                raise ValueError("unknown rate limit")
        key_scope = judged_rate_key(scope) if scope else judged_rate_key(
            config.scope)
        if key_scope is None:
            raise ValueError("invalid rate limit scope")
        key = f"{key_scope}:{ident}:{name}"

        return self.check(
            key=key,
            limit=config.limit,
            window=config.window,
            strategy=config.strategy,
            burst=config.burst,
        )

    # ---- Scope-specific convenience methods ----

    def check_user(
        self,
        user_id: str,
        limit_name: str,
        tier: RateLimitTier = RateLimitTier.FREE,
    ) -> RateLimitResult:
        """Check a per-user rate limit."""
        return self.check_tiered(limit_name, user_id, tier, scope="user")

    def check_ip(
        self,
        ip_address: str,
        limit_name: str,
        tier: RateLimitTier = RateLimitTier.FREE,
    ) -> RateLimitResult:
        """Check a per-IP rate limit."""
        return self.check_tiered(limit_name, ip_address, tier, scope="ip")

    def check_endpoint(
        self,
        endpoint: str,
        identifier: str,
        limit: int,
        window: int,
        strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET,
    ) -> RateLimitResult:
        """Check a per-endpoint rate limit."""
        ep, ident = judged_rate_key(endpoint), judged_rate_key(identifier)
        if ep is None or ident is None:
            raise ValueError("invalid endpoint/identifier")
        return self.check(f"endpoint:{ep}:{ident}", limit, window, strategy)

    def check_global(
        self,
        limit_name: str,
        limit: int,
        window: int,
        strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET,
    ) -> RateLimitResult:
        """Check a global (system-wide) rate limit."""
        name = judged_rate_key(limit_name)
        if name is None:
            raise ValueError("invalid rate limit name")
        return self.check(f"global:{name}", limit, window, strategy)

    # ---- Headers ----

    @staticmethod
    def make_headers(result: RateLimitResult) -> RateLimitHeaders:
        """Create HTTP headers from a rate limit result."""
        retry = judged_header_int(result.retry_after) \
            if result.retry_after is not None else None
        return RateLimitHeaders(
            limit=judged_header_int(result.limit),
            remaining=judged_header_int(result.remaining),
            reset=judged_header_int(result.reset_time),
            retry_after=retry or None,
        )

    # ---- Notifications ----

    def add_listener(self, callback: Callable[[RateLimitResult], None]) -> None:
        """Add a listener for rate limit events.

        Listeners are called after every rate limit check and can be used
        for logging, alerts, or analytics.
        """
        self._listeners = register_callback(self._listeners, callback)

    def _notify_listeners(self, result: RateLimitResult) -> None:
        """Notify all registered listeners."""
        for listener in judged_callbacks(self._listeners):
            try:
                listener(result)
            except Exception:
                # Never let a listener break the rate limiter
                pass

    # ---- Management ----

    def reset(self, key: str) -> None:
        """Reset rate limit state for a specific key."""
        judged = judged_rate_key(key)
        if judged is not None:
            self._backend.reset(judged)

    def _reset_scope(self, scope: str, identity: str) -> int:
        ident = judged_rate_key(identity)
        if ident is None or any(c in ident for c in "*?[]"):
            return 0
        return self._backend.reset_all(f"{scope}:{ident}:*")

    def reset_user(self, user_id: str) -> int:
        """Reset all rate limits for a user."""
        return self._reset_scope("user", user_id)

    def reset_ip(self, ip_address: str) -> int:
        """Reset all rate limits for an IP."""
        return self._reset_scope("ip", ip_address)

    def get_tiered_limits(self) -> TieredRateLimits:
        """Get the tiered rate limits configuration."""
        return self._tiered

    def get_backend(self) -> RateLimitBackend:
        """Get the current backend (for advanced operations)."""
        return self._backend
