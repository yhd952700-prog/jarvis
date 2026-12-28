"""
Cache Implementation for Jarvis AI OS

Provides:
- In-memory cache with LRU/FIFO/LFU/TTL eviction policies
- Multi-tier cache (memory + redis + disk) with a **real** cascade
- Cache statistics and monitoring (per tier)
- Cache entry expiration and cleanup

诚实性说明（Phase 8，2026-09-14）
--------------------------------
重写 ``MultiTierCache`` 之前的实测缺陷（详见 ``docs/CACHE-LAYER-DESIGN.md``）：
docstring 宣称 ``memory -> redis -> disk``，但 ``put(tier=REDIS/DISK)`` **没有 else 分支**，
静默什么都不做却让调用方以为写成功；``get()`` 永不查 redis/disk；``stats()`` 只返回 memory
却自称 "all tiers"；``_ensure_initialized`` 只翻一个 flag。

现在三层都是真的：**disk 层零依赖可真机验证**，**redis 层 guarded import + 可注入 client**。
未启用的层被写时**抛 :class:`CacheTierUnavailableError` 并说明如何启用**，不再假装成功。
``LRUCache`` / ``CacheEntry`` / ``CacheStats`` / ``BatchCache`` 保持不变。

内存层 LRU 排序/淘汰唯一权威（2026-12-19 全球扩展第五批分片 B）：
``cachetools.LRUCache``（MIT，锁 8.0.0）真替换手写 dict + order list
（O(n) ``list.remove``/``pop(0)``）；per-entry TTL、stats 计数与
Batch/MultiTier 契约仍是本模块产品语义，不建第二 LRU 实现。
"""

import dataclasses
import hashlib
import json
import os
import stat
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional

from cachetools import Cache as _CachetoolsCache
from cachetools import LRUCache as _CachetoolsLRUCache

from src.common.atomic_value import (
    json_payload_text_or_none, strict_json_loads)
from src.common.cache_value import (
    MAX_CACHE_BLOB_BYTES,
    batch_keys_or_raise,
    cache_dir_or_raise,
    cache_key_or_none,
    cache_key_or_raise,
    cache_max_size,
    cache_prefix_or_raise,
    cache_timestamp_or_none,
    cache_tier_or_none,
    redacted_redis_url,
    redis_flag,
    redis_glob_literal,
    redis_keys_or_empty,
    redis_ping_ok,
    redis_url_or_none,
)
from src.common.expiry import epoch_expired, finite_epoch
from src.common.ttl_value import judged_ttl, ttl_or_raise

from .cache_models import CacheEntry, CacheStats, CacheTier


def _checked_ttl(ttl: Optional[float]) -> Optional[float]:
    # ttl-check: negative/huge/container TTL rejected (value never
    # rides into the error); ttl=0 is judged immediate expiry.
    if ttl is None:
        return None
    return ttl_or_raise(ttl, "ttl")


class CacheTierUnavailableError(RuntimeError):
    """某个缓存层不可用（未启用 / 依赖缺失 / 连不上）。

    抛出它而不是静默丢弃写入，是本模块的硬纪律：一个"写成功但其实没存"的缓存
    会在读回时才暴露，且无从定位。
    """


class LRUCache:
    """Least Recently Used cache implementation.

    LRU ordering/eviction is delegated to ``cachetools.LRUCache`` — the
    sole authority for which entry is evicted. This wrapper keeps only
    the product contract cachetools does not provide: per-entry TTL
    (``CacheEntry.expiry``), hit/miss/expired stats, thread safety
    (cachetools caches are not thread-safe), and the historical
    ``cache``/``order`` observation surface.

    ``order`` invariant: keys ordered least- to most-recently-used.
    cachetools tracks recency in a private OrderedDict while its data
    dict keeps insertion order, so a hit/update re-inserts the entry
    (delete + set, O(1) under the lock, size unchanged, no eviction)
    to keep data order identical to LRU order.
    """

    def __init__(self, max_size: int = 128):
        # cache-check: bool/float/string/huge caps fail closed;
        # zero keeps its shipped meaning (put rejects).
        self.max_size = cache_max_size(max_size)
        max_size = self.max_size
        # ValueError on negative max_size (fail-closed at construction;
        # the hand-written version only failed later, inside put).
        self._store: _CachetoolsLRUCache = _CachetoolsLRUCache(maxsize=max_size)
        # RLock, not Lock: ``BatchCache.put_batch`` holds this lock across the
        # loop and then calls ``put``, which re-acquires it. With a plain Lock
        # that nested acquisition deadlocked on *every* call (Phase 8 tests
        # caught it: BatchCache had zero callers and zero tests until now).
        self._lock = threading.RLock()
        self.stats = CacheStats(max_size=max_size)

    # -- observation surface (historical contract, read-only) -------------
    @property
    def cache(self) -> Dict[str, CacheEntry]:
        """Snapshot of live entries; mutating it cannot corrupt the store."""
        with self._lock:
            return {key: self._peek(key) for key in self._store}

    @property
    def order(self) -> List[str]:
        """Keys from least- to most-recently-used."""
        with self._lock:
            return list(self._store.keys())

    def _peek(self, key: str) -> CacheEntry:
        """Entry lookup without marking it recently used.

        ``cachetools.Cache.__getitem__`` is the base-class lookup;
        ``LRUCache.__getitem__`` would also touch recency, which
        ``contains``/``BatchCache.get_batch`` must not do.
        Caller must hold ``self._lock`` and have checked membership.
        """
        return _CachetoolsCache.__getitem__(self._store, key)

    def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache."""
        if cache_key_or_none(key) is None:
            return None
        with self._lock:
            if key in self._store:
                entry = self._peek(key)
                if type(entry) is not CacheEntry:
                    del self._store[key]
                    return None
                if entry.is_expired():
                    del self._store[key]
                    self.stats.cache_misses += 1
                    self.stats.expired_count += 1
                    return None

                # Mark most-recently-used (see class docstring invariant).
                del self._store[key]
                self._store[key] = entry
                entry.touch()

                self.stats.total_requests += 1
                self.stats.cache_hits += 1
                return entry.value

            self.stats.total_requests += 1
            self.stats.cache_misses += 1
            return None

    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Put a value into the cache.

        Eviction of the least-recently-used entry when full is
        cachetools' decision. ``max_size=0`` raises ``ValueError``
        (cachetools: value too large) instead of the old ``IndexError``.
        """
        key = cache_key_or_raise(key)
        ttl = _checked_ttl(ttl)
        with self._lock:
            now = time.time()
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=now,
                accessed_at=now,
                expiry=(now + ttl) if ttl is not None else None,
                ttl=ttl,
            )
            if key in self._store:
                # Re-insert so the updated key becomes most-recently-used
                # exactly once (S3-5 duplicate-order regression cannot
                # recur: there is no hand-maintained order list anymore).
                del self._store[key]
            self._store[key] = entry

    def delete(self, key: str) -> bool:
        """Delete a key from the cache."""
        if cache_key_or_none(key) is None:
            return False
        with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    def contains(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        if cache_key_or_none(key) is None:
            return False
        with self._lock:
            if key in self._store:
                entry = self._peek(key)
                return type(entry) is CacheEntry and not entry.is_expired()
            return False

    def cleanup(self) -> int:
        """Remove expired entries. Returns count of removed entries."""
        with self._lock:
            expired_keys = [
                key for key in self._store
                if type(self._peek(key)) is not CacheEntry
                or self._peek(key).is_expired()
            ]
            for key in expired_keys:
                del self._store[key]
                self.stats.expired_count += 1
            return len(expired_keys)

    def get_stats(self) -> CacheStats:
        """Get cache statistics."""
        with self._lock:
            self.stats.current_size = len(self._store)
            # Copy: a live stats object lets callers poison counters.
            return dataclasses.replace(self.stats)


def _redact_url(url: Optional[str]) -> str:
    """Redis URL safe for logs/errors (cache_value sole authority).

    redis-check: the old local copy kept the username, so a
    secret-shaped username rode verbatim into exceptions.
    """
    return redacted_redis_url(url)


class DiskCache:
    """A genuine file-backed cache tier.

    Each key becomes one JSON file named ``sha256(key).json`` inside
    ``directory``.  Writes are atomic (temp file + :func:`os.replace`) so a
    crash mid-write can never leave a half-written entry that later reads as
    corrupt.  TTL is stored as an absolute ``expiry`` timestamp.
    """

    def __init__(self, directory: str, default_ttl: Optional[int] = None):
        self.directory = os.path.abspath(cache_dir_or_raise(directory))
        if os.path.islink(self.directory):
            raise ValueError("cache directory must not be a symlink")
        os.makedirs(self.directory, exist_ok=True)
        if os.path.islink(self.directory) \
                or not os.path.isdir(self.directory):
            raise ValueError("cache directory must be a directory")
        self.default_ttl = _checked_ttl(default_ttl)
        self._lock = threading.Lock()
        self.stats = CacheStats()

    # -- internals ---------------------------------------------------------
    def _path(self, key: str) -> str:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return os.path.join(self.directory, digest + ".json")

    def _read(self, path: str,
              expected_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
        # cache-check-b: strict bounded JSON, no symlink follow,
        # stored key must match the addressed key (poison row is a
        # miss), garbage expiry never reads permanent.
        try:
            st = os.lstat(path)
            if not stat.S_ISREG(st.st_mode) \
                    or st.st_size > MAX_CACHE_BLOB_BYTES:
                return None
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            try:
                raw = os.read(fd, MAX_CACHE_BLOB_BYTES + 1)
            finally:
                os.close(fd)
            if len(raw) > MAX_CACHE_BLOB_BYTES:
                return None
            ok, data = strict_json_loads(raw.decode("utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            return None
        if not ok or type(data) is not dict:
            return None
        if cache_key_or_none(data.get("key")) is None:
            return None
        if expected_key is not None and data.get("key") != expected_key:
            return None
        expiry = data.get("expiry")
        if expiry is not None and cache_timestamp_or_none(expiry) is None:
            return None
        return data

    def _unlink(self, path: str) -> bool:
        try:
            os.remove(path)
            return True
        except OSError:
            return False

    # -- tier interface ----------------------------------------------------
    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        key = cache_key_or_raise(key)
        ttl = _checked_ttl(ttl if ttl is not None else self.default_ttl)
        now = time.time()
        entry = {
            "key": key,
            "value": value,
            "created_at": now,
            "expiry": (now + ttl) if ttl is not None else None,
            "ttl": ttl,
        }
        try:
            blob = json.dumps(entry, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "value is not JSON-serialisable, so the disk tier "
                "cannot store it"
            ) from exc
        if len(blob.encode("utf-8")) > MAX_CACHE_BLOB_BYTES:
            raise ValueError("value too large for the disk tier")
        path = self._path(key)
        with self._lock:
            # Unpredictable O_EXCL temp: a planted symlink at a
            # predictable tmp path must not redirect the write.
            fd, tmp = tempfile.mkstemp(
                dir=self.directory, prefix=".jarvis-cache-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(blob)
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp, path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise

    def get(self, key: str) -> Optional[Any]:
        if cache_key_or_none(key) is None:
            return None
        path = self._path(key)
        with self._lock:
            self.stats.total_requests += 1
            data = self._read(path, key)
            if data is None:
                self.stats.cache_misses += 1
                return None
            expiry = data.get("expiry")
            if epoch_expired(expiry):
                self._unlink(path)
                self.stats.expired_count += 1
                self.stats.cache_misses += 1
                return None
            self.stats.cache_hits += 1
            return data.get("value")

    def ttl(self, key: str) -> Optional[int]:
        """Remaining seconds for ``key``; ``None`` means "no expiry"."""
        if cache_key_or_none(key) is None:
            return None
        path = self._path(key)
        data = self._read(path, key)
        if not data:
            # Present-but-malformed row reads expired (0), never
            # "no expiry"; only an absent key reads None.
            try:
                return 0 if os.path.lexists(path) else None
            except OSError:
                return 0
        expiry = data.get("expiry")
        if expiry is None:
            return None
        parsed = finite_epoch(expiry)
        if parsed is None:
            return 0  # 畸形过期按已过期，不报永不过期
        return max(0, int(parsed - time.time()))

    def delete(self, key: str) -> bool:
        if cache_key_or_none(key) is None:
            return False
        with self._lock:
            return self._unlink(self._path(key))

    def contains(self, key: str) -> bool:
        if cache_key_or_none(key) is None:
            return False
        path = self._path(key)
        with self._lock:
            data = self._read(path, key)
            if data is None:
                return False
            expiry = data.get("expiry")
            if epoch_expired(expiry):
                self._unlink(path)
                return False
            return True

    def cleanup(self) -> int:
        with self._lock:
            removed = 0
            try:
                names = os.listdir(self.directory)
            except OSError:
                return 0
            for name in names[:100000]:
                if not name.endswith(".json"):
                    continue
                path = os.path.join(self.directory, name)
                data = self._read(path)
                if data is None:
                    if self._unlink(path):
                        removed += 1
                    continue
                expiry = data.get("expiry")
                if epoch_expired(expiry):
                    if self._unlink(path):
                        self.stats.expired_count += 1
                        removed += 1
            return removed

    def clear(self) -> None:
        with self._lock:
            try:
                names = os.listdir(self.directory)
            except OSError:
                return
            for name in names[:100000]:
                if name.endswith(".json"):
                    self._unlink(os.path.join(self.directory, name))

    def stats_snapshot(self) -> CacheStats:
        try:
            names = os.listdir(self.directory)
        except OSError:
            names = []
        self.stats.current_size = sum(
            1 for n in names if n.endswith(".json")
        )
        return dataclasses.replace(self.stats)

    def close(self) -> None:
        """No open handles are held between calls; present for symmetry."""


class RedisCacheTier:
    """A genuine Redis-backed cache tier.

    Uses ``SETEX``/``SET``/``GET``/``DEL``/``EXISTS``.  The client can be
    injected (``client=``) so the real command path is testable without a
    live server; otherwise ``redis-py`` is imported lazily and the connection
    is verified with ``PING`` at construction.  Failure to reach Redis raises
    :class:`CacheTierUnavailableError` -- never a silent downgrade.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        client: Any = None,
        prefix: str = "jarvis:cache:",
        connect_timeout: float = 1.0,
    ):
        self.prefix = cache_prefix_or_raise(prefix)
        if url is not None and redis_url_or_none(url) is None:
            raise ValueError("redis url must be a redis url")
        # redis-check-b: giant int crashed float() before the
        # range check; judged_ttl judges range first (ttl sole
        # authority), exact numeric type keeps "1" refused.
        judged_timeout = judged_ttl(connect_timeout, high=60.0) \
            if type(connect_timeout) in (int, float) else None
        if not judged_timeout:
            raise ValueError("connect_timeout must be finite seconds")
        connect_timeout = judged_timeout
        self.stats = CacheStats()
        self._url = url
        self._connect_timeout = connect_timeout
        self._injected_client = client is not None
        self._client = client
        if client is None:
            self._client = self._build_client()

    def _build_client(self):
        try:
            import redis  # type: ignore  # noqa: F401
        except ImportError as exc:
            raise CacheTierUnavailableError(
                "redis tier requires the 'redis' package (pip install redis)"
            ) from exc
        if not self._url:
            raise CacheTierUnavailableError(
                "redis tier requires a url when no client is injected"
            )
        try:
            client = redis.Redis.from_url(
                self._url,
                socket_connect_timeout=self._connect_timeout,
                socket_timeout=self._connect_timeout,
            )
            if not redis_ping_ok(client.ping()):
                try:
                    client.close()
                except Exception:  # noqa: BLE001
                    pass
                raise CacheTierUnavailableError(
                    "redis ping failed at "
                    f"{_redact_url(self._url)}")
            return client
        except Exception as exc:  # noqa: BLE001 - any driver error means "unavailable"
            raise CacheTierUnavailableError(
                f"redis unreachable at {_redact_url(self._url)}: {type(exc).__name__}"
            ) from exc

    def _require_client(self):
        # close 后重开：url 自有 client 懒重建，绝不在已关 client 上
        # 发命令；注入 client 归调用方，close 后诚实报不可用。
        if self._client is None:
            if self._injected_client or not self._url:
                raise CacheTierUnavailableError(
                    "redis tier is closed; construct a new RedisCacheTier"
                )
            self._client = self._build_client()
        return self._client

    def _k(self, key: str) -> str:
        return self.prefix + key

    @staticmethod
    def _decode(raw: Any) -> Any:
        if type(raw) is bytes:
            return raw.decode("utf-8")
        return raw

    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        key = cache_key_or_raise(key)
        ttl = _checked_ttl(ttl)
        # redis-check: exact plain JSON only -- evil containers'
        # hooks never run and deep shapes refuse instead of
        # RecursionError (atomic_value sole authority).
        blob = json_payload_text_or_none(value, indent=None)
        if blob is None:
            raise ValueError(
                "value is not JSON-serialisable, so the redis tier "
                "cannot store it"
            )
        if len(blob.encode("utf-8")) > MAX_CACHE_BLOB_BYTES:
            raise ValueError("value too large for the redis tier")
        if ttl is None:
            self._require_client().set(self._k(key), blob)
        elif ttl == 0:
            # Immediate expiry: never store as permanent.
            self._require_client().delete(self._k(key))
        else:
            import math

            self._require_client().setex(
                self._k(key), max(1, math.ceil(ttl)), blob)

    def get(self, key: str) -> Optional[Any]:
        if cache_key_or_none(key) is None:
            return None
        self.stats.total_requests += 1
        raw = self._require_client().get(self._k(key))
        if raw is None:
            self.stats.cache_misses += 1
            return None
        if type(raw) is bytes and len(raw) > MAX_CACHE_BLOB_BYTES:
            self.stats.cache_misses += 1
            return None
        if type(raw) is str and len(raw) > MAX_CACHE_BLOB_BYTES:
            self.stats.cache_misses += 1
            return None
        try:
            ok, value = strict_json_loads(self._decode(raw))
        except (ValueError, TypeError, UnicodeDecodeError):
            ok, value = False, None
        if not ok:
            # Corrupt/duplicate-key/NaN payload is a miss.
            self.stats.cache_misses += 1
            return None
        self.stats.cache_hits += 1
        return value

    def ttl(self, key: str) -> Optional[int]:
        """Remaining seconds; ``None`` when the key has no expiry."""
        if cache_key_or_none(key) is None:
            return None
        try:
            remaining = self._require_client().ttl(self._k(key))
        except Exception:  # noqa: BLE001 - TTL is advisory
            return None
        if type(remaining) is int and 0 <= remaining <= 4102444800:
            return remaining
        return None

    def delete(self, key: str) -> bool:
        if cache_key_or_none(key) is None:
            return False
        return redis_flag(self._require_client().delete(self._k(key)))

    def contains(self, key: str) -> bool:
        if cache_key_or_none(key) is None:
            return False
        return redis_flag(self._require_client().exists(self._k(key)))

    def cleanup(self) -> int:
        """Redis expires keys itself; nothing to sweep here."""
        return 0

    def clear(self) -> None:
        keys = [k for k in redis_keys_or_empty(
            self._require_client().keys(
                redis_glob_literal(self.prefix) + "*"))
                if (type(k) is str and k.startswith(self.prefix))
                or (type(k) is bytes
                and k.startswith(self.prefix.encode("utf-8")))]
        if keys:
            self._require_client().delete(*keys)

    def stats_snapshot(self) -> CacheStats:
        try:
            # Literal prefix only: glob widening counted other
            # tenants' keys as this tier's size.
            self.stats.current_size = sum(
                1 for k in redis_keys_or_empty(
                    self._require_client().keys(
                        redis_glob_literal(self.prefix) + "*"))
                if (type(k) is str and k.startswith(self.prefix))
                or (type(k) is bytes
                    and k.startswith(self.prefix.encode("utf-8"))))
        except Exception:  # noqa: BLE001
            self.stats.current_size = 0
        return dataclasses.replace(self.stats)

    def close(self) -> None:
        # 先丢引用再关：后续使用走 _require_client 重建/诚实报错，
        # 绝不命中已关 client。注入 client 归调用方，不替它关。
        client, self._client = self._client, None
        if client is not None and not self._injected_client:
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass


class MultiTierCache:
    """Multi-tier cache with a **real** ``memory -> redis -> disk`` cascade.

    Tiers are opt-in: memory is always on, redis turns on when ``redis_url``
    or ``redis_client`` is supplied, disk turns on when ``disk_dir`` is
    supplied.  Writing to a tier that is not enabled raises
    :class:`CacheTierUnavailableError` instead of silently doing nothing.

    ``get`` walks the cascade and **promotes** a lower-tier hit into memory
    (preserving the remaining TTL).  ``put`` writes only the requested tier,
    which keeps the historical signature and semantics intact.
    """

    def __init__(
        self,
        memory_max_size: int = 1000,
        disk_dir: Optional[str] = None,
        redis_url: Optional[str] = None,
        redis_client: Any = None,
        redis_prefix: str = "jarvis:cache:",
    ):
        self.memory_cache = LRUCache(max_size=memory_max_size)
        self.redis_cache: Optional[RedisCacheTier] = None
        self.disk_cache: Optional[DiskCache] = None
        if redis_url is not None or redis_client is not None:
            self.redis_cache = RedisCacheTier(
                url=redis_url, client=redis_client, prefix=redis_prefix
            )
        if disk_dir is not None:
            self.disk_cache = DiskCache(cache_dir_or_raise(disk_dir))
        # Construction now really performs setup, so this is honest.
        self.initialized = True

    # -- introspection -----------------------------------------------------
    def available_tiers(self) -> List[str]:
        tiers = [CacheTier.MEMORY]
        if self.redis_cache is not None:
            tiers.append(CacheTier.REDIS)
        if self.disk_cache is not None:
            tiers.append(CacheTier.DISK)
        return tiers

    def _promote(self, tier_obj: Any, key: str, value: Any) -> None:
        ttl = None
        # Any tier exposing ttl() is judged the same way; a
        # garbage remaining TTL must not promote as permanent
        # just because the tier is not a known class.
        ttl_fn = getattr(tier_obj, "ttl", None)
        if callable(ttl_fn):
            try:
                ttl = ttl_fn(key)
            except Exception:  # noqa: BLE001 - promotion is best-effort
                return
            if ttl is not None:
                ttl = judged_ttl(ttl)
                if ttl is None:
                    return  # garbage remaining TTL: do not promote
        self.memory_cache.put(key, value, ttl)

    # -- cascade -----------------------------------------------------------
    def get(self, key: str) -> Optional[Any]:
        value = self.memory_cache.get(key)
        if value is not None:
            return value
        if self.redis_cache is not None:
            value = self.redis_cache.get(key)
            if value is not None:
                self._promote(self.redis_cache, key, value)
                return value
        if self.disk_cache is not None:
            value = self.disk_cache.get(key)
            if value is not None:
                self._promote(self.disk_cache, key, value)
                return value
        return None

    def put(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tier: str = CacheTier.MEMORY,
    ) -> None:
        tier = cache_tier_or_none(tier)
        if tier == CacheTier.MEMORY:
            self.memory_cache.put(key, value, ttl)
            return
        if tier == CacheTier.REDIS:
            if self.redis_cache is None:
                raise CacheTierUnavailableError(
                    "redis tier is not enabled on this cache; construct "
                    "MultiTierCache(redis_url=...) or pass redis_client=..."
                )
            self.redis_cache.put(key, value, ttl)
            return
        if tier == CacheTier.DISK:
            if self.disk_cache is None:
                raise CacheTierUnavailableError(
                    "disk tier is not enabled on this cache; construct "
                    "MultiTierCache(disk_dir=...)"
                )
            self.disk_cache.put(key, value, ttl)
            return
        raise ValueError("unknown cache tier")

    def delete(self, key: str) -> bool:
        deleted = self.memory_cache.delete(key)
        if self.redis_cache is not None:
            deleted = self.redis_cache.delete(key) or deleted
        if self.disk_cache is not None:
            deleted = self.disk_cache.delete(key) or deleted
        return deleted

    def contains(self, key: str) -> bool:
        if self.memory_cache.contains(key):
            return True
        if self.redis_cache is not None and self.redis_cache.contains(key):
            return True
        if self.disk_cache is not None and self.disk_cache.contains(key):
            return True
        return False

    def clear(self) -> None:
        # Delete in place rather than rebuilding the LRUCache: rebuilding would
        # silently reset the hit/miss counters that stats() reports.
        for key in list(self.memory_cache.cache.keys()):
            self.memory_cache.delete(key)
        if self.redis_cache is not None:
            self.redis_cache.clear()
        if self.disk_cache is not None:
            self.disk_cache.clear()

    def cleanup(self) -> int:
        removed = self.memory_cache.cleanup()
        if self.redis_cache is not None:
            removed += self.redis_cache.cleanup()
        if self.disk_cache is not None:
            removed += self.disk_cache.cleanup()
        return removed

    def stats(self) -> Dict[str, CacheStats]:
        """Per-tier statistics -- each tier reports its own hits/misses."""
        out: Dict[str, CacheStats] = {"memory": self.memory_cache.get_stats()}
        if self.redis_cache is not None:
            out[CacheTier.REDIS] = self.redis_cache.stats_snapshot()
        if self.disk_cache is not None:
            out[CacheTier.DISK] = self.disk_cache.stats_snapshot()
        return out

    def close(self) -> None:
        if self.redis_cache is not None:
            self.redis_cache.close()
        if self.disk_cache is not None:
            self.disk_cache.close()


def cache_tiers_available(
    redis_url: Optional[str] = None, disk_dir: Optional[str] = None
) -> Dict[str, Dict[str, Any]]:
    """Honest capability probe: which cache tiers can actually be used here.

    Returns ``{tier: {"available": bool, "reason": Optional[str]}}``.  Never
    raises -- an unreachable Redis is reported, not thrown.
    """
    out: Dict[str, Dict[str, Any]] = {
        CacheTier.MEMORY: {"available": True, "reason": None}
    }

    if disk_dir is not None:
        try:
            judged_dir = cache_dir_or_raise(disk_dir)
            if os.path.islink(judged_dir):
                raise ValueError("symlink")
            os.makedirs(judged_dir, exist_ok=True)
            fd, probe = tempfile.mkstemp(dir=judged_dir,
                                         prefix=".jarvis_probe-")
            try:
                os.write(fd, b"ok")
            finally:
                os.close(fd)
                os.remove(probe)
            out[CacheTier.DISK] = {"available": True, "reason": None}
        except (OSError, ValueError) as exc:
            out[CacheTier.DISK] = {
                "available": False,
                "reason": type(exc).__name__,
            }
    else:
        out[CacheTier.DISK] = {"available": False, "reason": "no disk_dir configured"}

    try:
        import redis  # type: ignore  # noqa: F401
    except ImportError:
        out[CacheTier.REDIS] = {
            "available": False,
            "reason": "redis-py is not installed",
        }
        return out
    if redis_url_or_none(redis_url) is None:
        out[CacheTier.REDIS] = {
            "available": False,
            "reason": "redis-py installed but no url configured",
        }
        return out
    try:
        client = redis.Redis.from_url(
            redis_url, socket_connect_timeout=1.0, socket_timeout=1.0
        )
        try:
            pong = client.ping()
        finally:
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass
        if not redis_ping_ok(pong):
            raise ConnectionError("redis ping failed")
        out[CacheTier.REDIS] = {"available": True, "reason": None}
    except Exception as exc:  # noqa: BLE001
        out[CacheTier.REDIS] = {
            "available": False,
            "reason": f"unreachable at {_redact_url(redis_url)}: {type(exc).__name__}",
        }
    return out


class BatchCache:
    """Batch cache operations for improved performance."""

    def __init__(self, cache: LRUCache):
        self.cache = cache

    def get_batch(self, keys: List[str]) -> Dict[str, Optional[Any]]:
        """Get multiple values at once."""
        keys = batch_keys_or_raise(keys)
        results: Dict[str, Optional[Any]] = {}
        with self.cache._lock:
            # First pass: check which keys exist and are not expired.
            # _peek, not get: a batch read must not reorder LRU recency.
            for key in keys:
                if key in self.cache._store:
                    entry = self.cache._peek(key)
                    results[key] = (
                        None if type(entry) is not CacheEntry
                        or entry.is_expired() else entry.value)
                else:
                    results[key] = None

            # Update stats
            total = len(keys)
            hits = sum(1 for v in results.values() if v is not None)
            misses = total - hits
            self.cache.stats.total_requests += total
            self.cache.stats.cache_hits += hits
            self.cache.stats.cache_misses += misses

        return results

    def put_batch(self, items: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """Put multiple values at once."""
        if type(items) is not dict or len(items) > 100000:
            raise ValueError("items must be a mapping of cache keys")
        _checked_ttl(ttl)
        pairs = list(dict.items(items))
        for item_key, _ in pairs:
            cache_key_or_raise(item_key)
        with self.cache._lock:
            for key, value in pairs:
                self.cache.put(key, value, ttl)


# Convenience function
def create_lru_cache(max_size: int = 128) -> LRUCache:
    """Create an LRU cache instance."""
    return LRUCache(max_size=max_size)
