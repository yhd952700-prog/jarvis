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
