"""TTL residual guards (ttl-check 20261227).

Expiry/clock batches judged epoch/ISO and injected clocks; residual
TTL surfaces still turned garbage TTL into never-expire entries,
crashed on numeric strings/containers, returned expired values, or
let env TTL make one-time tokens effectively permanent.
"""
import math

import pytest

GARBAGE_TTLS = [math.nan, math.inf, -5, True, {"token": "secret"}, [60]]


def test_prompt_cache_garbage_ttl_never_permanent(tmp_path):
    from src.model_gateway.prompt_cache import MemoryCache, PromptDiskCache

    for ttl in GARBAGE_TTLS:
        cache = MemoryCache(default_ttl_seconds=3600)
        with pytest.raises(ValueError) as exc:
            cache.set("k", "v", ttl_seconds=ttl)
        assert "secret" not in str(exc.value)
        assert cache.get("k") is None
        disk = PromptDiskCache(cache_dir=str(tmp_path / "d"))
        with pytest.raises(ValueError):
            disk.set("k", "v", ttl_seconds=ttl)
        assert disk.get("k") is None
    # Numeric strings keep the duration setter contract, judged.
    cache = MemoryCache(default_ttl_seconds="3600")
    cache.set("k", "v", ttl_seconds="60")
    assert cache.get("k") == "v"
    with pytest.raises(ValueError):
        MemoryCache(default_ttl_seconds=math.nan)


def test_performance_cache_ttl_zero_and_garbage(tmp_path):
    from src.performance.cache import DiskCache, MultiTierCache, RedisCacheTier

    disk = DiskCache(str(tmp_path))
    disk.put("a", 1, ttl=0)
    assert disk.get("a") is None  # ttl=0 expires now, never permanent
    for ttl in (-5, 1e308, {"token": "secret"}):
        with pytest.raises(ValueError) as exc:
            disk.put("b", 2, ttl=ttl)
        assert "secret" not in str(exc.value)

    class FakeRedis:
        def __init__(self):
            self.store = {}

        def set(self, k, v):
            self.store[k] = v

        def setex(self, k, t, v):
            assert t > 0
            self.store[k] = v

        def get(self, k):
            return self.store.get(k)

        def ttl(self, k):
            return -1

        def exists(self, k):
            return k in self.store

        def delete(self, *ks):
            for k in ks:
                self.store.pop(k, None)
            return 1

        def keys(self, pattern):
            return list(self.store)

    fake = FakeRedis()
    redis_tier = RedisCacheTier(client=fake)
    redis_tier.put("a", 1, ttl=0)
    assert redis_tier.get("a") is None
    with pytest.raises(ValueError):
        redis_tier.put("b", 2, ttl=-5)

    # Promotion with a garbage remaining-TTL must not crash get()
    # nor promote as never-expiring.
    multi = MultiTierCache()

    class BadTier:
        def ttl(self, key):
            return {"token": "secret"}

    multi._promote(BadTier(), "k", "v")
    assert multi.memory_cache.get("k") is None


def test_storage_ttl_expired_not_returned(tmp_path):
    from src.storage.backends import (
        JSONFileBackend,
        StorageEntry,
        StorageInMemoryBackend,
    )

    store = StorageInMemoryBackend()
    store.put("live", "v", ttl=3600)
    assert store.get("live") == "v"  # value, not the wrapper dict
    with pytest.raises(ValueError):
        store.put("dead", "v", ttl=-1)
    store.put("short", "v", ttl=0)
    assert store.get("short") is None
    assert store.contains("short") is False
    with pytest.raises(ValueError) as exc:
        store.put("x", "v", ttl={"token": "secret"})
    assert "secret" not in str(exc.value)

    backend = JSONFileBackend(str(tmp_path / "entries.json"))
    entry = StorageEntry(key="k", value="v", created_at=0, updated_at=0)
    with pytest.raises(ValueError) as exc:
        backend.put("k", entry, ttl={"token": "secret"})
    assert "secret" not in str(exc.value)
    assert backend.get("k") is None


def test_env_ttl_cannot_make_tokens_permanent(monkeypatch):
    from src.gateway import local_proof, recovery_handoff

    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "1" + "0" * 100)
    assert 0 < local_proof.ttl_seconds() <= 3600
    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "nan")
    assert local_proof.ttl_seconds() == local_proof.DEFAULT_PROOF_TTL_SECONDS
    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "0")
    assert local_proof.ttl_seconds() == 0  # documented test contract

    monkeypatch.setenv(
        recovery_handoff.FALLBACK_TTL_ENV, "1" + "0" * 100)
    assert 0 < recovery_handoff._fallback_ttl_seconds() <= 3600
    monkeypatch.setenv(recovery_handoff.FALLBACK_TTL_ENV, "-999999")
    assert recovery_handoff._fallback_ttl_seconds() >= 0
    monkeypatch.setenv(recovery_handoff.FALLBACK_TTL_ENV, "nan")
    assert recovery_handoff._fallback_ttl_seconds() == \
        recovery_handoff.DEFAULT_FALLBACK_TTL_SECONDS


def test_activation_code_ttl_env_and_seconds(monkeypatch):
    from src.kernels.identity import _accounts

    monkeypatch.setenv(_accounts.ACTIVATION_TTL_ENV, "inf")
    assert _accounts.activation_ttl_seconds() == \
        _accounts.DEFAULT_ACTIVATION_TTL_SECONDS
    monkeypatch.setenv(_accounts.ACTIVATION_TTL_ENV, "1e308")
    assert _accounts.activation_ttl_seconds() <= 30 * 24 * 3600
    # Direct seconds: garbage/huge must not crash or mint permanent
    # codes; judged into the same bounded window.
    for seconds in (math.nan, math.inf, {"token": "secret"}, 10 ** 30):
        stamp = _accounts.expires_at(seconds)
        assert isinstance(stamp, str) and stamp


def test_avatar_event_ttl_and_clock_judged():
    from src.avatar_state.engine import AvatarEvent, AvatarStateEngine

    # Numeric-string TTL judged at construct, stored as a number:
    # an old event is expired, not a TypeError.
    engine = AvatarStateEngine(clock=lambda: 1000.0, event_ttl_seconds="5")
    result = engine.apply(
        AvatarEvent(agent_id="a", type="task.started", timestamp=900.0))
    assert result.applied is False
    assert result.reason.value == "expired"
    # Garbage clock cannot bypass event TTL (falls back to real
    # wall clock, so the ancient event is expired) nor crash.
    for clock in (lambda: math.nan, lambda: True, lambda: "x"):
        engine = AvatarStateEngine(clock=clock, event_ttl_seconds=5)
        result = engine.apply(
            AvatarEvent(agent_id="a", type="task.started", timestamp=900.0))
        assert result.applied is False
        assert result.reason.value == "expired"
        engine.snapshot_all()  # no crash on garbage clock
