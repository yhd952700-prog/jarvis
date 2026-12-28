"""redis-check-b guards: namespace/URL/key residual shapes."""
import pytest

from src.common.cache_value import (
    cache_key_or_none, cache_prefix_or_raise, cache_timestamp_or_none,
    redis_keys_or_empty, redis_url_or_none)
from src.performance.cache import RedisCacheTier

SECRET = "sk-" + "A" * 32
SPLIT = "s.k-" + "A" * 32


class Fake:
    def __init__(self, keys=()):
        self._keys = list(keys)
        self.deleted = None

    def ping(self):
        return True

    def keys(self, pattern):
        return list(self._keys)

    def delete(self, *keys):
        self.deleted = keys
        return len(keys)


def test_empty_or_boundaryless_prefix_never_clears_everything():
    # Empty prefix made clear() delete every tenant's keys.
    for bad in ("", " ", "  jarvis:cache:", "jarvis:cache: ",
                "app", "jarvis", "\t"):
        with pytest.raises(ValueError):
            cache_prefix_or_raise(bad)
        with pytest.raises(ValueError):
            RedisCacheTier(client=Fake(), prefix=bad)
    for good in ("jarvis:cache:", "p:", "test:", "jarvis:*",
                 "cache-", "cache/"):
        assert cache_prefix_or_raise(good) == good
    fake = Fake(keys=[b"app:1", b"apple:1", b"app2:1", "app:1"])
    tier = RedisCacheTier(client=fake, prefix="app:")
    assert tier.stats_snapshot().current_size == 1
    tier.clear()
    assert fake.deleted == (b"app:1",)


def test_shadow_split_encoded_key_and_prefix_refused():
    for bad in ("", " key", "key ", "\ue000key", "\u0301key",
                SPLIT, SECRET, "%6bey", "ｋｅｙ", "key\u200d"):
        assert cache_key_or_none(bad) is None, repr(bad)
    for bad in ("\ue000x:", SPLIT + ":", "%6aarvis:", "ｊａｒｖｉｓ:"):
        with pytest.raises(ValueError):
            cache_prefix_or_raise(bad)
    for good in ("a:b", "café", "中文", "100% sure", "llama3:8b"):
        assert cache_key_or_none(good) == good


def test_redis_url_db_query_fragment_host_shapes():
    for bad in (
            "redis://local_host:6379/0", "redis://localhost.:6379/0",
            "redis://0x7f000001:6379/0", "redis://127.1:6379/0",
            "redis://LOCALHOST:6379/0", "redis://%6cocalhost:6379/0",
            "redis://" + "a" * 64 + ".com:6379/0",
            "redis://-bad.com:6379/0", "redis://bad-.com:6379/0",
            "redis://localhost:6379/abc", "redis://localhost:6379/-1",
            "redis://localhost:6379/01", "redis://localhost:6379/0/extra",
            "redis://localhost:6379/999999",
            "redis://localhost:6379/0?password=x&socket_timeout=999",
            "redis://localhost:6379/0#frag", "REDIS://localhost:6379/0",
            "unix:///tmp/%2e%2e/etc/passwd", "unix:///tmp/../etc/passwd",
            "unix:///tmp/redis.sock?password=x", "unix://relative.sock"):
        assert redis_url_or_none(bad) is None, bad
    for good in ("redis://localhost:6379/0", "redis://127.0.0.1:6379/0",
                 "redis://[::1]:6379/0", "rediss://cache.example.com:6380/2",
                 "redis://user:pass@localhost:6379/0",
                 "redis://localhost:6379", "unix:///tmp/redis.sock"):
        assert redis_url_or_none(good) == good, good


def test_giant_timeout_and_timestamp_never_crash():
    with pytest.raises(ValueError):
        RedisCacheTier(client=Fake(), connect_timeout=10 ** 400)
    assert cache_timestamp_or_none(10 ** 400) is None
    assert cache_timestamp_or_none(-0.0) == 0.0
    assert str(cache_timestamp_or_none(-0.0)) == "0.0"


def test_redis_keys_bytes_judged_and_deduped():
    out = redis_keys_or_empty(
        [b"a\x00b", SECRET.encode(), b"app:1", "app:1", b"app:1",
         "café", 123, b"\xff\xfe"])
    assert out == [b"app:1", "café"]


def test_clear_stats_duplicate_spellings_count_once():
    fake = Fake(keys=[b"app:1", "app:1", b"app:2", b"other:1"])
    tier = RedisCacheTier(client=fake, prefix="app:")
    assert tier.stats_snapshot().current_size == 2
    tier.clear()
    assert sorted(fake.deleted) == [b"app:1", b"app:2"]
