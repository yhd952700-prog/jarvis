"""cachetools 真替换等价/负测（全球扩展第五批分片 B）。

内存层 LRU 排序/淘汰唯一权威 = cachetools.LRUCache；本文件钉住替换前
手写实现（dict + order list）的公共契约：get/put/delete/contains/
cleanup/get_stats、per-entry TTL、stats 计数、order/cache 观察面、
BatchCache 不重排、MultiTierCache.clear 保计数。负测：非法 max_size
fail-closed（旧实现 put 时 IndexError，现构造/put 时 ValueError）。
"""

import threading
import time

import pytest
from cachetools import LRUCache as CachetoolsLRUCache

from src.performance.cache import BatchCache, LRUCache, MultiTierCache


def test_store_authority_is_cachetools():
    cache = LRUCache(max_size=2)
    assert type(cache._store) is CachetoolsLRUCache
    assert cache._store.maxsize == 2


def test_eviction_after_get_marks_mru():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    assert cache.order == ["b", "a"]
    cache.put("c", 3)
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_eviction_after_update_marks_mru_and_no_duplicate():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 3)
    assert cache.order == ["b", "a"]
    cache.put("c", 4)
    assert cache.get("b") is None
    assert cache.get("a") == 3
    assert sorted(cache.order) == ["a", "c"]


def test_repeated_update_single_entry():
    cache = LRUCache(max_size=3)
    for i in range(10):
        cache.put("k", f"v{i}")
    assert cache.order == ["k"]
    assert len(cache.cache) == 1
    assert cache.get("k") == "v9"


def test_per_entry_ttl_only_expires_own_entry():
    cache = LRUCache(max_size=4)
    cache.put("short", 1, ttl=60)
    cache.put("forever", 2)
    cache.cache["short"].expiry = time.time() - 1
    before = cache.get_stats()
    total_before = before.total_requests
    misses_before = before.cache_misses
    expired_before = before.expired_count
    assert cache.get("short") is None
    stats = cache.get_stats()
    # 旧契约：过期 get 只记 miss+expired，不记 total_requests。
    assert stats.cache_misses == misses_before + 1
    assert stats.expired_count == expired_before + 1
    assert stats.total_requests == total_before
    assert cache.get("forever") == 2


def test_contains_does_not_reorder_or_count():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.contains("a") is True
    assert cache.contains("nope") is False
    assert cache.order == ["a", "b"]
    assert cache.get_stats().total_requests == 0
    cache.put("c", 3)  # a 仍是 LRU，contains 不得把它救活
    assert cache.get("a") is None


def test_contains_expired_false_without_removing():
    cache = LRUCache()
    cache.put("a", 1, ttl=60)
    cache.cache["a"].expiry = time.time() - 1
    assert cache.contains("a") is False
    assert "a" in cache.cache  # 旧契约：contains 不清理，cleanup 才清
    assert cache.cleanup() == 1
    assert "a" not in cache.cache
    assert cache.get_stats().expired_count == 1


def test_delete_and_cleanup_counts():
    cache = LRUCache(max_size=4)
    cache.put("a", 1)
    cache.put("b", 2, ttl=60)
    cache.cache["b"].expiry = time.time() - 1
    assert cache.delete("a") is True
    assert cache.delete("a") is False
    assert cache.cleanup() == 1
    assert cache.cleanup() == 0
    assert len(cache.cache) == 0
    assert cache.order == []


def test_stats_hit_miss_size():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    assert cache.get("a") == 1
    assert cache.get("missing") is None
    stats = cache.get_stats()
    assert stats.total_requests == 2
    assert stats.cache_hits == 1
    assert stats.cache_misses == 1
    assert stats.current_size == 1
    assert stats.max_size == 2


def test_cache_snapshot_mutation_does_not_corrupt_store():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    snapshot = cache.cache
    snapshot.clear()
    snapshot["evil"] = 99
    assert cache.get("a") == 1
    assert cache.contains("evil") is False


def test_batch_get_does_not_reorder():
    cache = LRUCache(max_size=2)
    batch = BatchCache(cache)
    batch.put_batch({"a": 1, "b": 2})
    assert batch.get_batch(["a", "b", "c"]) == {"a": 1, "b": 2, "c": None}
    assert cache.order == ["a", "b"]
    cache.put("c", 3)
    assert cache.get("a") is None
    stats = cache.get_stats()
    assert stats.total_requests == 4  # batch 3 + 上面 get a 1
    assert stats.cache_hits == 2
    assert stats.cache_misses == 2


def test_multitier_clear_preserves_counters():
    cache = MultiTierCache(memory_max_size=4)
    cache.put("k", "v")
    assert cache.get("k") == "v"
    cache.clear()
    assert cache.memory_cache.cache == {}
    assert cache.memory_cache.order == []
    stats = cache.stats()["memory"]
    assert stats.cache_hits == 1
    assert stats.current_size == 0


def test_negative_max_size_rejected():
    with pytest.raises(ValueError):
        LRUCache(max_size=-1)


def test_zero_max_size_put_rejected_not_silent():
    cache = LRUCache(max_size=0)
    with pytest.raises(ValueError):
        cache.put("a", 1)
    assert len(cache.cache) == 0


def test_concurrent_put_get_size_bounded():
    cache = LRUCache(max_size=16)
    errors = []

    def worker(n):
        try:
            for i in range(200):
                cache.put(f"k{(n + i) % 32}", i)
                cache.get(f"k{(n + i) % 32}")
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert errors == []
    assert len(cache.cache) <= 16
    assert len(cache.order) == len(cache.cache)
    assert len(set(cache.order)) == len(cache.order)
