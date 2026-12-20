"""Resilience 装饰器 ``__call__`` 唯一权威（backend-five12 分片B）。

Bulkhead / CircuitBreaker / Retry 此前各写一份逐字相同的
装饰器 ``__call__``（wraps 后转 ``self.call``）。本 mixin 是
唯一实现，三类继承之。刻意不并入：rate_limiter 的
``__call__`` 先 acquire 令牌、fallback 的 ``__call__`` 带
回落逻辑，语义不同。
"""
from __future__ import annotations

import functools
from typing import Any, Callable


class CallDecoratorMixin:
    """Use the resilience pattern as a decorator via ``self.call``."""

    def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError

    def __call__(self, func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return self.call(func, *args, **kwargs)

        return wrapper


__all__ = ["CallDecoratorMixin"]
