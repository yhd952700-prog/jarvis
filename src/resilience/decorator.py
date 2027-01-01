"""Resilience 装饰器 ``__call__`` 唯一权威（backend-five12 分片B）。

Bulkhead / CircuitBreaker / Retry 此前各写一份逐字相同的
装饰器 ``__call__``（wraps 后转 ``self.call``）。本 mixin 是
唯一实现，三类继承之。刻意不并入：rate_limiter 的
``__call__`` 先 acquire 令牌、fallback 的 ``__call__`` 带
回落逻辑，语义不同。
"""
from __future__ import annotations

import dataclasses
import functools

from src.common import resilience_value as _rv
from typing import Any, Callable


class CallDecoratorMixin:
    """Use the resilience pattern as a decorator via ``self.call``.

    ``config`` 属性亦在此唯一实现（backend-five14）：bulkhead /
    circuit_breaker / retry / rate_limiter 此前各写一份逐字相同
    的 ``return self._config``。rate_limiter 的 ``__call__`` 先
    acquire 令牌，保留自有覆写，只继承 config。
    """

    _config: Any

    @property
    def config(self) -> Any:
        """Get a copy of the pattern configuration.

        Mutating the returned config must not widen the live
        pattern (circuit-check copy口径, now sole authority here).

        ci-red6: rate_limiter had re-grown its own ``config``
        override returning the re-judged config, breaking the
        single authority.  A subclass ``_judged_config`` hook is
        honoured here instead (it already returns a fresh copy).
        """
        judged = getattr(type(self), "_judged_config", None)
        if callable(judged):
            return judged(self)
        if dataclasses.is_dataclass(self._config):
            return dataclasses.replace(self._config)
        return self._config

    def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError

    def __call__(self, func: Callable) -> Callable:
        _rv.callable_func(func, "decorated target")

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return self.call(func, *args, **kwargs)

        return wrapper


__all__ = ["CallDecoratorMixin"]
