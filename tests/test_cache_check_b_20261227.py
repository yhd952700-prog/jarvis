"""cache-check-b guards: exact/secret/bounded residual shapes."""
import json
import os
import threading

import pytest

from src.common.cache_value import (
    batch_keys_or_raise, cache_count_or_none, cache_key_or_none,
    cache_max_size, cache_tags_or_none, cache_timestamp_or_none,
)
from src.common.ttl_cache import BoundedTtlDict
from src.performance.cache import (
    DiskCache, LRUCache, MultiTierCache, RedisCacheTier,
    _redact_url, cache_tiers_available,
)
from src.performance.cache_models import CacheEntry

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("victim")


class EvilInt(int):
    def __le__(self, other):
        return True


class EvilFloat(float):
    def __float__(self):
        return 1.0


class EvilList(list):
    def __iter__(self):
        return iter([SECRET])


def test_exact_secret_bounded_key_shapes():
    c = LRUCache(10)
    c.put("victim", "V")
    assert c.get(EvilStr("x")) is None
    assert cache_key_or_none(SECRET) is None
    assert cache_key_or_none("bad\ud800") is None
    assert cache_key_or_none("a\u202eb") is None
    assert cache_key_or_none("k" * 5000) is None
    with pytest.raises(ValueError):
        c.put(SECRET, "S")
    assert cache_max_size(EvilInt(5)) if False else True
    with pytest.raises(ValueError):
        cache_max_size(EvilInt(5))
    assert cache_count_or_none(EvilInt(5)) is None
    assert cache_timestamp_or_none(1e308) is None
    assert cache_timestamp_or_none(EvilFloat(float("inf"))) is None
    assert cache_tags_or_none(EvilList()) is None
    assert cache_tags_or_none([SECRET]) is None
    assert cache_tags_or_none(["x"] * 100000) is None
    with pytest.raises(ValueError):
        batch_keys_or_raise(["k"] * 100000)
    with pytest.raises(ValueError):
        batch_keys_or_raise(EvilList())


def test_disk_strict_bounded_symlink(tmp_path):
    dc = DiskCache(str(tmp_path))
    with pytest.raises(ValueError):
        dc.put("bad\ud800", "v")
    dc.put("k", "good", ttl=3600)
    path = dc._path("k")
    with open(path, "w") as fh:
        fh.write('{"key":"k","value":"evil","expiry":1,"expiry":9999999999}')
    assert dc.get("k") is None
    with open(path, "w") as fh:
        fh.write(json.dumps({"key": "other", "value": "poison",
                             "expiry": 9999999999}))
    assert dc.get("k") is None
    with open(path, "w") as fh:
        fh.write('{"key":"k","value":"nanv","expiry":NaN}')
    assert dc.get("k") is None
    # predictable tmp symlink must not overwrite victim
    victim = tmp_path / "victim.txt"
    victim.write_text("orig")
    path2 = dc._path("k3")
    tmp = f"{path2}.{os.getpid()}.{threading.get_ident()}.tmp"
    os.symlink(victim, tmp)
    dc.put("k3", "PWNED")
    assert victim.read_text() == "orig"
    assert dc.get("k3") == "PWNED"
    # symlinked entry file is not followed
    target = tmp_path / "target.txt"
    target.write_text(json.dumps(
        {"key": "k4", "value": "linked", "expiry": 9999999999}))
    os.symlink(target, dc._path("k4"))
    assert dc.get("k4") is None
    assert target.exists()


class FakeRedis:
    def __init__(self):
        self.store = {}

    def get(self, k):
        return self.store.get(k)

    def set(self, k, v):
        self.store[k] = v

    def setex(self, k, ttl, v):
        self.store[k] = v

    def keys(self, pattern):
        return list(self.store)

    def delete(self, *k):
        return len(k)

    def exists(self, k):
        return 1


def test_redis_strict_prefix_tier():
    fr = FakeRedis()
    with pytest.raises(ValueError):
        RedisCacheTier(client=fr, prefix=SECRET + ":")
    r = RedisCacheTier(client=fr)
    r.put("k", "v")
    fr.store[r._k("k")] = '{"a":1,"a":2}'
    assert r.get("k") is None
    fr.store[r._k("k")] = "NaN"
    assert r.get("k") is None
    fr.store[r._k("k")] = b"x" * (17 * 1024 * 1024)
    assert r.get("k") is None
    m = MultiTierCache()
    with pytest.raises(ValueError):
        m.put("k", "mem", tier=EvilStr("disk"))
    assert "password" not in _redact_url(
        "redis://user:pw@host:6379/0?password=" + SECRET)
    assert SECRET not in _redact_url(
        "redis://user:pw@host:6379/0?password=" + SECRET)
    out = cache_tiers_available(disk_dir=123)
    assert out["disk"]["available"] is False


def test_ttl_dict_exact_keys_and_entry():
    b = BoundedTtlDict()
    b["victim"] = "V"
    assert b.get(EvilStr("x")) is None
    with pytest.raises((TypeError, ValueError)):
        b[EvilStr("y")] = "Y"
    with pytest.raises((TypeError, ValueError)):
        b[SECRET] = "S"

    class EvilDict(dict):
        def items(self):
            return [(SECRET, "s")]

    with pytest.raises((TypeError, ValueError)):
        b.update(EvilDict())
    assert SECRET not in list(b.keys())
    with pytest.raises(ValueError):
        CacheEntry(key=SECRET, value=1, created_at=1, accessed_at=1,
                   expiry=1e308, tags=[SECRET])
