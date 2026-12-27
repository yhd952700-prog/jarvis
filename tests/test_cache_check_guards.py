"""cache-check guards (2026-12-27): residual cache shapes fail closed.

Probes before fix: LRU max_size bool/float/huge accepted, string
crashed; unhashable/container keys crashed get/put; stats object
returned live (caller poisoned counters); BatchCache bare-string
keys iterated characters, list items crashed; CacheEntry.from_dict
garbage rode through and touch crashed, CacheStats garbage rates
crashed/went negative; DiskCache container key/dir crashed, bad
UTF-8 / directory-as-file crashed get/cleanup, value errors echoed
the key; Redis corrupt payload crashed get, "false" exists/delete
read True, clear() deleted per character of a string key list,
container prefix crashed; MultiTier unknown tier echoed the value;
BoundedTtlDict unhashable keys crashed reads, pop accepted extra
defaults.
"""
import os

import pytest

from src.common.ttl_cache import BoundedTtlDict
from src.performance.cache import (
    BatchCache,
    DiskCache,
    LRUCache,
    MultiTierCache,
    RedisCacheTier,
)
from src.performance.cache_models import CacheEntry, CacheStats


def test_lru_size_key_and_stats_shapes():
    for bad in (True, 2.5, "10", 10 ** 18, -1, None, {"x": 1}):
        with pytest.raises(ValueError):
            LRUCache(max_size=bad)
    cache = LRUCache(max_size=4)
    cache.put("a", 1)
    assert cache.get(["a"]) is None
    assert cache.contains({"a": 1}) is False
    assert cache.delete(None) is False
    with pytest.raises(ValueError) as exc:
        cache.put({"secret": "x"}, 2)
    assert "secret" not in str(exc.value)
    stats = cache.get_stats()
    stats.cache_hits = 999
    assert cache.get_stats().cache_hits != 999


def test_batch_shapes():
    cache = LRUCache(max_size=4)
    batch = BatchCache(cache)
    batch.put_batch({"a": 1, "b": 2})
    with pytest.raises(ValueError):
        batch.get_batch("ab")
    with pytest.raises(ValueError):
        batch.get_batch(["a", {"x": 1}])
    with pytest.raises(ValueError):
        batch.put_batch([("x", 1)])
    assert batch.get_batch(["a", "zz"]) == {"a": 1, "zz": None}


def test_entry_and_stats_model_shapes():
    with pytest.raises(ValueError):
        CacheEntry.from_dict("x")
    with pytest.raises(ValueError):
        CacheEntry.from_dict({"key": {"s": 1}, "hit_count": "x",
                              "tags": "abc", "created_at": "y"})
    entry = CacheEntry.from_dict({"key": "k", "value": 1, "tags": ["t"]})
    entry.touch()
    assert entry.hit_count == 1
    assert entry.to_dict()["tags"] == ["t"]
    with pytest.raises(ValueError):
        CacheStats(total_requests="x", cache_hits=5)
    with pytest.raises(ValueError):
        CacheStats(total_requests=10, cache_hits=-5)
    stats = CacheStats(total_requests=10, cache_hits=5, cache_misses=5)
    assert stats.hit_rate == 0.5
    stats.cache_hits = "garbage"  # mutated after construction
    assert 0.0 <= stats.hit_rate <= 1.0
    assert stats.to_dict()["cache_hits"] == 0


def test_disk_cache_shapes(tmp_path):
    with pytest.raises(ValueError):
        DiskCache({"s": 1})
    disk = DiskCache(str(tmp_path))
    with pytest.raises(ValueError) as exc:
        disk.put({"secret": "x"}, 1)
    assert "secret" not in str(exc.value)
    assert disk.get(["k"]) is None
    assert disk.contains(None) is False
    assert disk.delete({"k": 1}) is False
    disk.put("k", 1)
    path = disk._path("k")
    with open(path, "wb") as fh:
        fh.write(b"\xff\xfe{")
    assert disk.get("k") is None  # bad UTF-8 is a miss, not a crash
    os.remove(path)
    os.mkdir(path)
    assert disk.get("k") is None  # directory-as-file is a miss
    assert disk.cleanup() == 0  # and cleanup does not crash on it
    with pytest.raises(ValueError) as exc:
        disk.put("k2", object())
    assert "k2" not in str(exc.value)


class _FakeRedis:
    def __init__(self):
        self.deleted = []

    def get(self, key):
        return b"not-json{"

    def exists(self, key):
        return "false"

    def delete(self, *keys):
        self.deleted.extend(keys)
        return "false"

    def keys(self, pattern):
        return "notalist"


def test_redis_tier_shapes():
    fake = _FakeRedis()
    tier = RedisCacheTier(client=fake)
    assert tier.get("k") is None  # corrupt payload is a miss
    assert tier.contains("k") is False  # "false" is not True
    assert tier.delete("k") is False
    tier.clear()  # string key list must not delete per character
    assert fake.deleted == ["jarvis:cache:k"] or fake.deleted == []
    with pytest.raises(ValueError):
        RedisCacheTier(client=fake, prefix={"s": 1})
    with pytest.raises(ValueError) as exc:
        tier.put({"secret": "x"}, 1)
    assert "secret" not in str(exc.value)
    assert tier.get(["k"]) is None
    assert tier.contains(None) is False


def test_multitier_and_bounded_dict_shapes():
    multi = MultiTierCache(memory_max_size=4)
    with pytest.raises(ValueError) as exc:
        multi.put("k", 1, tier={"secret": "x"})
    assert "secret" not in str(exc.value)
    bounded = BoundedTtlDict()
    bounded["a"] = 1
    assert bounded.get(["a"]) is None
    assert (["a"] in bounded) is False
    assert bounded.pop(["a"], "dflt") == "dflt"
    with pytest.raises(TypeError):
        bounded.pop("zz", 1, 2)
    with pytest.raises((TypeError, ValueError)):
        bounded.update(123)
    assert bounded["a"] == 1
