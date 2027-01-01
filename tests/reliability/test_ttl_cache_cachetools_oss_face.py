"""OSS face swap 2026-12-31: TTL cache storage is cachetools.

Hughes order: replace self-built faces with mature OSS, delete the
old face, report per face. BoundedTtlDict hand-written stamps /
prune / FIFO eviction deleted; cachetools.TTLCache (MIT, locked
8.0.5) is the sole storage/expiry/eviction authority. Product
contract shell (key/config/clock judgement, dict shape) retained.
"""
import pathlib


def test_storage_is_cachetools_ttlcache():
    import cachetools

    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: now[0])
    assert isinstance(cache._cache, cachetools.TTLCache)
    cache["a"] = 1
    cache["b"] = 2
    cache["c"] = 3  # upstream eviction caps at max_entries
    assert len(cache) == 2
    assert "a" not in cache
    now[0] += 11  # upstream expiry
    assert len(cache) == 0
    assert cache.get("c") is None


def test_no_handwritten_expiry_core_remains():
    text = pathlib.Path("src/common/ttl_cache.py").read_text(
        encoding="utf-8")
    assert "cachetools.TTLCache" in text
    for gone in ("self._stamps", "def _prune_expired", "def _is_live"):
        assert gone not in text, gone


def test_contract_shell_retained():
    import pytest

    from src.common.ttl_cache import BoundedTtlDict

    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: 1000.0)
    with pytest.raises(TypeError):
        cache[object()] = 1
    with pytest.raises(ValueError, match="ttl_seconds"):
        BoundedTtlDict(ttl_seconds=float("inf"))
    cache["x"] = 1
    assert dict(cache) == {"x": 1}
    assert isinstance(cache, dict)


def test_copy_and_repr_show_live_entries():
    from src.common.ttl_cache import BoundedTtlDict

    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: 1000.0)
    cache["x"] = 1
    assert cache.copy() == {"x": 1}
    assert repr(cache) == "{'x': 1}"


def test_tampered_config_cannot_renew_entries():
    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: now[0])
    cache["x"] = 1
    now[0] += 9
    cache._ttl = "junk"  # tamper clears, never resets TTL
    assert "x" not in cache
    cache["y"] = 2  # new entries live under judged default config
    now[0] += 301
    assert "y" not in cache


def test_backward_clock_expires_entries():
    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: now[0])
    cache["x"] = 1
    now[0] = 500.0  # injected clock jumps backward
    assert "x" not in cache
