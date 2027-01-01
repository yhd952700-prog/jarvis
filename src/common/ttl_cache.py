"""有界 TTL 缓存唯一权威：cachetools TTLCache（MIT）。

Hughes 2026-12-31「自研逐面换开源，换一面删一面」第一面：
此前本模块 268 行手写 per-entry 时间戳表 + 过期修剪 + FIFO
淘汰（cache-sweep2 自研），与已在锁的 cachetools（MIT，锁
8.0.5，LRU 面 src/common/lru_cache.py 已用）重复。现存储/
过期/淘汰全归 cachetools.TTLCache，手写 _stamps/_prune_expired/
_is_live/FIFO 淘汰已删，不留第二实现。只保留产品契约外壳：
TTL/max_entries 判定（ttl_value/limit_value）、exact scalar
key 判定（cache_value）、注入时钟判定（clock_value）、
dict 形调用面（integrations 13 个适配器 _cached_* 不变）。
cachetools 缺失即 ImportError 诚实失败，绝不回退手写缓存。

过期语义随上游：条目在写入后 ttl 秒到期（cachetools 口径），
重写同 key 刷新到期；超 max_entries 按上游淘汰最旧。
dict 基类只保 isinstance(dict) 调用面，真实存储在 TTLCache；
dict.__setitem__ 绕写不进 TTLCache，读面永不漏出。
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

import cachetools

from .cache_value import cache_key_or_none
from .clock_value import monotonic_reading
from .limit_value import bounded_limit
from .ttl_value import judged_ttl

#: 适配器外部真相缓存默认 TTL（秒）：与 fallback 缓存同口径 300。
DEFAULT_TTL_SECONDS = 300.0
#: 默认条目硬顶：防长驻网关无界增长。
DEFAULT_MAX_ENTRIES = 1024

__all__ = ["BoundedTtlDict", "DEFAULT_MAX_ENTRIES", "DEFAULT_TTL_SECONDS"]


def _judged_config(ttl_seconds: Any, max_entries: Any) -> tuple[float, int] | None:
    ttl = judged_ttl(ttl_seconds)
    if ttl is None or ttl <= 0:
        return None
    entries = bounded_limit(max_entries, high=1000000) \
        if type(max_entries) is int else None
    if entries is None:
        return None
    return ttl, entries


class BoundedTtlDict(dict):
    """dict-shaped bounded TTL cache; storage is cachetools.TTLCache."""

    def __init__(
        self,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        config = _judged_config(ttl_seconds, max_entries)
        if config is None:
            # Preserve the old error split: ttl first, then entries.
            ttl = judged_ttl(ttl_seconds)
            if ttl is None or ttl <= 0:
                raise ValueError("ttl_seconds must be finite and > 0")
            raise ValueError(
                "max_entries must be finite, >= 1 and <= 1000000")
        super().__init__()
        self._ttl, self._max_entries = config
        self._clock = clock
        self._cache: Any = self._new_cache()

    def _timer(self) -> float:
        reading = monotonic_reading(self._clock)
        last = getattr(self, "_timer_last", None)
        if last is not None and reading < last:
            # Backward injected clock: old face expired entries
            # stamped in the future; jump past ttl so upstream
            # expiry clears them instead of extending life.
            reading = last + self._ttl + 1.0
        self._timer_last = reading
        return reading

    def _new_cache(self) -> Any:
        return cachetools.TTLCache(
            maxsize=self._max_entries,
            ttl=self._ttl,
            timer=self._timer,
        )

    @staticmethod
    def _key_ok(key: Any) -> bool:
        # Exact scalar keys only; subclasses impersonated other
        # entries via __eq__/__hash__ (cache-check-b, retained).
        if type(key) is int:
            return -(10 ** 18) <= key <= 10 ** 18
        if type(key) is tuple:
            return len(key) <= 16 and all(
                BoundedTtlDict._key_ok(part) or part is None
                or type(part) is bool for part in key)
        return cache_key_or_none(key) is not None

    def _sync(self) -> Any:
        """Return the TTLCache, re-judging tampered config fail-closed.

        Tampered _ttl/_max_entries fall back to defaults (never
        permanent, never unbounded); a tampered _cache is replaced
        empty. Raw dict-base bypass writes are dropped, never read.
        """
        if super().__len__():
            super().clear()
        config = _judged_config(
            getattr(self, "_ttl", None), getattr(self, "_max_entries", None))
        if config is None:
            config = (DEFAULT_TTL_SECONDS, DEFAULT_MAX_ENTRIES)
        cache = getattr(self, "_cache", None)
        if not isinstance(cache, cachetools.TTLCache):
            self._ttl, self._max_entries = config
            self._cache = self._new_cache()
            return self._cache
        if config != (self._ttl, self._max_entries) or \
                cache.ttl != config[0] or cache.maxsize != config[1]:
            # Tampered config fails closed empty: rebuilding with
            # live entries would reset every TTL (QG P2-2, repeated
            # tamper = infinite renewal). Legit config never
            # changes after construction.
            self._ttl, self._max_entries = config
            self._cache = self._new_cache()
            return self._cache
        return cache

    # -- writes -------------------------------------------------------
    def __setitem__(self, key: Any, value: Any) -> None:
        if not self._key_ok(key):
            raise TypeError("cache key must be exact bounded text/int")
        self._sync()[key] = value

    def __delitem__(self, key: Any) -> None:
        if not self._key_ok(key):
            raise KeyError(key)
        del self._sync()[key]

    def popitem(self):  # type: ignore[override]
        return self._sync().popitem()

    def clear(self) -> None:
        self._sync().clear()

    def pop(self, key: Any, *default: Any) -> Any:
        if len(default) > 1:
            raise TypeError("pop expected at most 2 arguments")
        cache = self._sync()
        if not self._key_ok(key) or key not in cache:
            if default:
                return default[0]
            raise KeyError(key)
        return cache.pop(key)

    def setdefault(self, key: Any, default: Any = None) -> Any:
        cache = self._sync()
        if self._key_ok(key) and key in cache:
            return cache[key]
        self[key] = default
        return default

    def update(self, *args: Any, **kwargs: Any) -> None:
        if len(args) > 1:
            raise TypeError("update expected at most 1 argument")
        items = []
        if args:
            if type(args[0]) is not dict and \
                    not isinstance(args[0], BoundedTtlDict):
                raise TypeError("update requires an exact dict")
            items.extend(dict(args[0]).items()
                         if isinstance(args[0], BoundedTtlDict)
                         else dict.items(args[0]))
        items.extend(kwargs.items())
        if len(items) > 100000:
            raise ValueError("update batch too large")
        for key, _value in items:
            if not self._key_ok(key):
                raise TypeError("cache key must be exact bounded text/int")
        cache = self._sync()
        for key, value in items:
            cache[key] = value

    def __ior__(self, other: Any):  # type: ignore[override]
        if type(other) is dict or isinstance(other, BoundedTtlDict):
            self.update(other)
            return self
        items = []
        try:
            iterator = iter(other)
        except TypeError:
            raise TypeError(
                "unsupported operand for |=: "
                f"{type(other).__name__}") from None
        for pair in iterator:
            if len(items) > 100000:
                raise ValueError("update batch too large")
            if type(pair) not in (tuple, list) or len(pair) != 2:
                raise TypeError("update requires key/value pairs")
            items.append((pair[0], pair[1]))
        self.update(dict(items))
        return self

    def __or__(self, other: Any):  # type: ignore[override]
        if type(other) is not dict \
                and not isinstance(other, BoundedTtlDict):
            return NotImplemented
        result = dict(self._sync().items())
        result.update(dict(other.items())
                      if isinstance(other, BoundedTtlDict) else other)
        return result

    @classmethod
    def fromkeys(cls, iterable, value=None):  # type: ignore[override]
        result = cls()
        count = 0
        for key in iterable:
            count += 1
            if count > 100000:
                raise ValueError("fromkeys batch too large")
            result[key] = value
        return result

    # -- reads --------------------------------------------------------
    def __getitem__(self, key: Any) -> Any:
        if not self._key_ok(key):
            raise KeyError(key)
        return self._sync()[key]

    def __contains__(self, key: Any) -> bool:
        return self._key_ok(key) and key in self._sync()

    def get(self, key: Any, default: Any = None) -> Any:
        if not self._key_ok(key):
            return default
        return self._sync().get(key, default)

    def __len__(self) -> int:
        cache = self._sync()
        cache.expire()
        return len(cache)

    def __iter__(self) -> Iterator[Any]:
        cache = self._sync()
        cache.expire()
        return iter(list(cache.keys()))

    def keys(self):  # type: ignore[override]
        cache = self._sync()
        cache.expire()
        return dict.fromkeys(cache.keys()).keys()

    def items(self):  # type: ignore[override]
        cache = self._sync()
        cache.expire()
        return dict(cache.items()).items()

    def values(self):  # type: ignore[override]
        cache = self._sync()
        cache.expire()
        return dict(cache.items()).values()

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, BoundedTtlDict):
            return dict(self.items()) == dict(other.items())
        return dict(self.items()) == other

    def __ne__(self, other: Any) -> bool:
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def copy(self):  # type: ignore[override]
        return dict(self.items())

    def __repr__(self) -> str:
        return repr(dict(self.items()))

    def __reversed__(self):  # type: ignore[override]
        return reversed(list(self.keys()))
