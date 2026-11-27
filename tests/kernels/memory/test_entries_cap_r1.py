"""R1 follow-up fix: memory entry cache cap / LRU + store refill (2026-11-27).

Covers: the in-memory cache stays bounded at ``_MAX_ENTRIES``; the
persisted rows are untouched by eviction; an evicted entry is still
recallable via the store refill; LRU evicts the least-recently-used
entry; expired entries are never returned (even via refill); the
single-entry ``MemoryStore.load`` roundtrips.
"""
from datetime import timedelta

import pytest

import src.kernels.memory as memory_module
from src.kernels.memory import (
    MemoryKernel,
    MemoryTier,
)


@pytest.fixture
def mk() -> MemoryKernel:
    return MemoryKernel(db_path=":memory:")


def _small_cap(monkeypatch, n: int) -> None:
    monkeypatch.setattr(memory_module, "_MAX_ENTRIES", n)


def _store_persistent(mk, key, value):
    return mk.store(key, value, tier=MemoryTier.PERSISTENT)


class TestEntriesCap:
    def test_cap_bounds_cache_but_not_store(self, mk, monkeypatch):
        _small_cap(monkeypatch, 5)
        for i in range(10):
            _store_persistent(mk, f"k{i}", f"v{i}")
        assert len(mk._entries) <= 5
        # Every row is still persisted.
        assert mk._store.count() == 10

    def test_evicted_entry_still_recallable(self, mk, monkeypatch):
        _small_cap(monkeypatch, 5)
        for i in range(10):
            _store_persistent(mk, f"k{i}", f"v{i}")
        assert len(mk._entries) <= 5
        # k0 was evicted (oldest) but must still recall via the store.
        entry = mk.recall("k0")
        assert entry is not None
        assert entry.value == "v0"
        # ... and the most recent entries are still there too.
        assert mk.recall("k9") is not None
        assert mk.recall("k9").value == "v9"

    def test_recall_returns_none_for_missing(self, mk, monkeypatch):
        _small_cap(monkeypatch, 5)
        assert mk.recall("never-stored") is None

    def test_lru_evicts_least_recently_used(self, mk, monkeypatch):
        _small_cap(monkeypatch, 5)
        for i in range(5):
            _store_persistent(mk, f"k{i}", f"v{i}")
        assert len(mk._entries) == 5
        # Touch k0 so k1 becomes least-recently-used.
        assert mk.recall("k0") is not None
        _store_persistent(mk, "k5", "v5")
        assert len(mk._entries) <= 5
        # k1 was evicted from the cache...
        assert "mid_term:k1" not in mk._entries
        assert "persistent:k1" not in mk._entries
        # ...but is still recallable via the store refill.
        assert mk.recall("k1") is not None
        assert mk.recall("k1").value == "v1"
        # k0 (touched) stayed cached.
        assert "persistent:k0" in mk._entries

    def test_expired_entry_not_recalled_after_refill(self, mk, monkeypatch):
        _small_cap(monkeypatch, 5)
        # An entry that is already expired at store time.
        mk.store("gone", "v", tier=MemoryTier.MID_TERM, ttl=timedelta(seconds=-1))
        for i in range(6):
            _store_persistent(mk, f"k{i}", f"v{i}")
        # "gone" is expired: recall must not return it, in-memory or refilled.
        assert mk.recall("gone") is None

    def test_recall_type_uses_refill(self, mk, monkeypatch):
        _small_cap(monkeypatch, 3)
        from src.kernels.memory import MemoryType

        mk.remember(MemoryType.SEMANTIC, "fact", "paris")
        for i in range(5):
            _store_persistent(mk, f"filler{i}", f"x{i}")
        assert mk.recall_type(MemoryType.SEMANTIC, "fact") is not None
        assert mk.recall_type(MemoryType.SEMANTIC, "fact").value == "paris"


class TestMemoryStoreLoad:
    def test_load_roundtrip_and_missing(self, mk):
        assert mk._store.load("mid_term:absent") is None
        # Build the row through the kernel so the field shape is real.
        _store_persistent(mk, "k1", "v1")
        row = mk._store.load("persistent:k1")
        assert row is not None
        assert row["key"] == "k1"
        assert row["value"] == '"v1"'
        # A different tier's key_hash for the same key does not match.
        assert mk._store.load("mid_term:k1") is None
