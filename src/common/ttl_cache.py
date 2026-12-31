"""有界 TTL 缓存 dict 唯一权威（cache-sweep2 2026-12-26）。

integrations 13 个适配器的 ``_cached_*`` 此前是裸 dict：外部系统
（Airtable/Asana/Box/...）是真相源，他端改了/删了，本端 ``get_*``
永远回旧值，且条目只增不减。统一走本类：写入打 monotonic 时间戳，
读/查/计数时过期即失效（下次 get 回源），条目数有硬顶、超顶按
写入序淘汰最旧。dict 子类保持既有 ``in``/``[]``/``del``/``len``
调用面不变；disconnect 重置也必须用本类工厂，不得退回裸 dict。
"""

from __future__ import annotations

import time

from .clock_value import monotonic_or_none, monotonic_reading
from .ttl_value import judged_ttl
from .cache_value import cache_key_or_none
from .limit_value import bounded_limit
from typing import Any, Callable, Dict, Iterator

#: 适配器外部真相缓存默认 TTL（秒）：与 fallback 缓存同口径 300。
DEFAULT_TTL_SECONDS = 300.0
#: 默认条目硬顶：防长驻网关无界增长。
DEFAULT_MAX_ENTRIES = 1024


class BoundedTtlDict(dict):
    """dict + per-entry TTL + FIFO cap. Expired == absent."""

    def __init__(
        self,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        # ttl-check-d: exact/canonical TTL via the TTL authority;
        # evil float/int subclass hooks forged ttl/max_entries.
        ttl = judged_ttl(ttl_seconds)
        if ttl is None or ttl <= 0:
            raise ValueError("ttl_seconds must be finite and > 0")
        entries = bounded_limit(max_entries, high=1000000) \
            if type(max_entries) is int else None
        if entries is None:
            raise ValueError("max_entries must be finite, >= 1 and <= 1000000")
        super().__init__()
        self._ttl = ttl
        self._max_entries = entries
        self._clock = clock
        self._stamps: Dict[Any, float] = {}

    # -- internal -----------------------------------------------------
    @staticmethod
    def _key_ok(key: Any) -> bool:
        # cache-check-b: exact scalar keys only; subclasses
        # impersonated other entries via __eq__/__hash__.
        if type(key) is int:
            return -(10 ** 18) <= key <= 10 ** 18
        if type(key) is tuple:
            return len(key) <= 16 and all(
                BoundedTtlDict._key_ok(part) or part is None
                or type(part) is bool for part in key)
        return cache_key_or_none(key) is not None

    def _judged_state(self) -> None:
        # ttl-check-e: tampered internals re-judged on every face;
        # _ttl=inf kept entries forever, _ttl=str/_stamps garbage
        # crashed reads, _max_entries tamper unbound the cap.
        ttl = judged_ttl(getattr(self, "_ttl", None))
        self._ttl = ttl if ttl is not None and ttl > 0 \
            else DEFAULT_TTL_SECONDS
        entries = bounded_limit(self._max_entries, high=1000000) \
            if type(getattr(self, "_max_entries", None)) is int \
            else None
        self._max_entries = entries if entries is not None \
            else DEFAULT_MAX_ENTRIES
        if type(getattr(self, "_stamps", None)) is not dict:
            self._stamps = {}

    def _prune_expired(self) -> None:
        self._judged_state()
        now = monotonic_reading(self._clock)
        expired = [k for k, at in self._stamps.items()
                   if monotonic_or_none(at) is None or at > now
                   or now - at > self._ttl]
        for key in expired:
            self._stamps.pop(key, None)
            super().pop(key, None)
        # Raw entries without a stamp (dict.__setitem__ bypass or
        # tampered stamps) are expired == absent, never leaked.
        for key in list(super().keys()):
            if key not in self._stamps or not self._key_ok(key):
                super().pop(key, None)
                self._stamps.pop(key, None)

    def _is_live(self, key: Any) -> bool:
        self._judged_state()
        if not self._key_ok(key):
            return False
        at = self._stamps.get(key)
        if monotonic_or_none(at) is None:
            self._stamps.pop(key, None)
            super().pop(key, None)
            return False
        now = monotonic_reading(self._clock)
        if at > now or now - at > self._ttl:
            self._stamps.pop(key, None)
            super().pop(key, None)
            return False
        return True

    # -- writes -------------------------------------------------------
    def __setitem__(self, key: Any, value: Any) -> None:
        if not self._key_ok(key):
            raise TypeError("cache key must be exact bounded text/int")
        self._prune_expired()
        # Re-insert so FIFO order tracks last write.
        super().pop(key, None)
        super().__setitem__(key, value)
        self._stamps[key] = monotonic_reading(self._clock)
        while super().__len__() > self._max_entries:
            oldest = next(iter(self))
            super().__delitem__(oldest)
            self._stamps.pop(oldest, None)

    def __delitem__(self, key: Any) -> None:
        if not self._key_ok(key):
            raise KeyError(key)
        super().__delitem__(key)
        self._stamps.pop(key, None)

    def popitem(self):  # type: ignore[override]
        # ttl-check-d: dict.popitem returned expired entries.
        self._prune_expired()
        item = super().popitem()
        self._stamps.pop(item[0], None)
        return item

    def __eq__(self, other: Any) -> bool:
        # ttl-check-d: expired entries compared equal to live.
        self._prune_expired()
        return super().__eq__(other)

    def __ne__(self, other: Any) -> bool:
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __reversed__(self):  # type: ignore[override]
        self._prune_expired()
        return super().__reversed__()

    @classmethod
    def fromkeys(cls, iterable, value=None):  # type: ignore[override]
        # Bounded scan; keys judged by __setitem__ as before.
        result = cls()
        count = 0
        for key in iterable:
            count += 1
            if count > 100000:
                raise ValueError("fromkeys batch too large")
            result[key] = value
        return result

    def clear(self) -> None:
        super().clear()
        self._stamps.clear()

    def pop(self, key: Any, *default: Any) -> Any:
        if len(default) > 1:
            raise TypeError("pop expected at most 2 arguments")
        if not self._is_live(key):
            if default:
                return default[0]
            raise KeyError(key)
        self._stamps.pop(key, None)
        return super().pop(key)

    def setdefault(self, key: Any, default: Any = None) -> Any:
        if self._is_live(key):
            return super().__getitem__(key)
        self[key] = default
        return default

    def update(self, *args: Any, **kwargs: Any) -> None:
        if len(args) > 1:
            raise TypeError("update expected at most 1 argument")
        items = []
        if args:
            if type(args[0]) is not dict:
                raise TypeError("update requires an exact dict")
            items.extend(dict.items(args[0]))
        items.extend(kwargs.items())
        if len(items) > 100000:
            raise ValueError("update batch too large")
        for key, value in items:
            if not self._key_ok(key):
                raise TypeError("cache key must be exact bounded text/int")
        for key, value in items:
            self[key] = value

    def __ior__(self, other: Any):  # type: ignore[override]
        # ttl-check-e: dict.__ior__ bypassed __setitem__ -- no
        # stamp (entry born dead), expired leak, key/max skipped.
        if type(other) is dict or isinstance(other, BoundedTtlDict):
            self.update(dict(other.items())
                        if isinstance(other, BoundedTtlDict)
                        else other)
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
        self._prune_expired()
        result = dict(super().items())
        result.update(dict(other.items())
                      if isinstance(other, BoundedTtlDict)
                      else other)
        return result

    # -- reads --------------------------------------------------------
    def __getitem__(self, key: Any) -> Any:
        if not self._is_live(key):
            raise KeyError(key)
        return super().__getitem__(key)

    def __contains__(self, key: Any) -> bool:
        return self._is_live(key)

    def get(self, key: Any, default: Any = None) -> Any:
        if not self._is_live(key):
            return default
        return super().__getitem__(key)

    def __len__(self) -> int:
        self._prune_expired()
        return super().__len__()

    def __iter__(self) -> Iterator[Any]:
        self._prune_expired()
        return super().__iter__()

    def keys(self):  # type: ignore[override]
        self._prune_expired()
        return super().keys()

    def items(self):  # type: ignore[override]
        self._prune_expired()
        return super().items()

    def values(self):  # type: ignore[override]
        self._prune_expired()
        return super().values()
