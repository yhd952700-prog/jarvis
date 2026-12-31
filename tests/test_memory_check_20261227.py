"""memory-check 2026-12-27 guards: knowledge/memory residual shapes.

Episodic/meta (20261226 b) and curated/sleep/watchdog (c) already
judged. Residual: MemoryItem/InMemoryBackend/MemoryManager write
faces stored container content/metadata (secret included), bare-string
tags, NaN importance; container ids crashed; cross-user update
hijacked another user's item; use_mem0="false" enabled mem0; one bad
persisted row killed the whole load.
"""
from __future__ import annotations

import hashlib
import json
import math

import pytest

from src.knowledge.memory import (
    InMemoryBackend,
    KnowledgeMemoryTier,
    MemoryItem,
    MemoryManager,
)


@pytest.fixture()
def backend(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))
    return InMemoryBackend(user_id="u1")


def test_container_content_and_secret_metadata_never_stored(backend):
    with pytest.raises(ValueError):
        MemoryItem(id="a", content={"api_key": "SECRET"}, user_id="u1")
    item = MemoryItem(
        id="a", content="likes tea", user_id="u1",
        metadata={"api_key": "SECRET", "note": "ok"},
        tags="abc", importance=float("nan"))
    assert backend.add(item) == "a"
    stored = backend._store["a"]
    assert stored.metadata == {"note": "ok"}
    assert stored.tags == ["abc"]
    assert stored.importance == 0.5
    # tampered after construction: re-judged on write, zero write
    tampered = MemoryItem(id="a", content="other", user_id="u1")
    tampered.content = {"api_key": "SECRET"}
    with pytest.raises(ValueError):
        backend.add(tampered)
    assert backend._store["a"].content == "likes tea"


def test_garbage_ids_and_non_items_do_not_crash(backend):
    with pytest.raises(ValueError):
        backend.add({"id": "z"})
    with pytest.raises(ValueError):
        MemoryItem(id={"x": 1}, content="hi", user_id="u1")
    assert backend.get({"x": 1}, "u1") is None
    assert backend.delete({"x": 1}, "u1") is False
    assert backend.update({"id": "z"}) is False


def test_cross_user_update_cannot_hijack(backend):
    backend.add(MemoryItem(id="a", content="mine", user_id="u1"))
    assert backend.update(
        MemoryItem(id="a", content="hijacked", user_id="u2")) is False
    assert backend._store["a"].content == "mine"
    assert backend._store["a"].user_id == "u1"
    # garbage access_count no longer crashes get
    backend._store["a"].access_count = "garbage"
    assert backend.get("a", "u1") is not None


def test_tier_and_dates_judged():
    item = MemoryItem(id="t", content="x", tier="semantic", user_id="u1")
    assert item.tier is KnowledgeMemoryTier.SEMANTIC
    assert item.to_mem0_format()["metadata"]["tier"] == "semantic"
    with pytest.raises(ValueError):
        MemoryItem(id="t", content="x", tier="banana", user_id="u1")
    with pytest.raises(ValueError):
        MemoryItem(id="t", content="x", created_at="garbage", user_id="u1")
    item.created_at = "garbage"
    with pytest.raises(ValueError):
        item.to_mem0_format()


def test_manager_write_face_and_use_mem0_flag(backend):
    manager = MemoryManager(backend=backend, user_id="u1")
    with pytest.raises(ValueError):
        manager.remember({"api_key": "SECRET"})
    with pytest.raises(ValueError):
        manager.remember("ok", space_id={"x": 1})
    mem_id = manager.remember(
        "likes tea", tags="drink", importance=float("inf"),
        metadata={"password": "SECRET", "note": "ok"})
    stored = backend._store[mem_id]
    assert stored.tags == ["drink"]
    assert stored.importance == 0.5
    assert stored.metadata == {"note": "ok"}
    assert not math.isinf(stored.importance)
    # "false" must never enable mem0
    manager2 = MemoryManager(user_id="u9", use_mem0="false")
    assert isinstance(manager2.backend, InMemoryBackend)
    with pytest.raises(ValueError):
        MemoryManager(backend={"add": 1}, user_id="u1")


def test_bad_persisted_row_does_not_kill_load(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))
    name = hashlib.sha256(b"u3").hexdigest() + "_memories.json"
    rows = [
        {"id": "bad", "content": "x", "tier": "banana", "user_id": "u3"},
        {"id": "good", "content": "ok", "tier": "semantic",
         "user_id": "u3", "metadata": {"api_key": "SECRET"}},
        "garbage-row",
        {"id": {"x": 1}, "content": "y", "tier": "semantic",
         "user_id": "u3"},
    ]
    (tmp_path / name).write_text(json.dumps(rows), encoding="utf-8")
    loaded = InMemoryBackend(user_id="u3")
    assert sorted(loaded._store) == ["good"]
    assert loaded._store["good"].metadata == {}
    (tmp_path / name).write_text(json.dumps({"not": "list"}),
                                 encoding="utf-8")
    assert InMemoryBackend(user_id="u3")._store == {}
