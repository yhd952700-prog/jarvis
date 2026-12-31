"""Dual-engine 300th batch A: memory CLI
judgement sole authority is the TS core
(memory.cli)."""
import pytest

from src.cli.memory_commands import MemoryCommandManager


def test_contract_registered():
    from src.dual_engine import memory_cli_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "memory.cli" in METHOD_SCHEMAS
    assert frozenset({"memory_cli"}) == contract.METHODS


def _seeded():
    manager = MemoryCommandManager()
    a = manager.add_memory(
        "Alpha note", memory_type="semantic", category="work",
        tags=["red"], importance=0.9)
    b = manager.add_memory(
        "beta ALPHA", memory_type="episodic", category="home",
        tags=["blue"], importance=0.9)
    c = manager.add_memory(
        "gamma", memory_type="semantic", category="work",
        tags=["alpha-tag"], importance=0.1)
    return manager, a, b, c


def test_add_and_get_rules():
    manager, a, _b, _c = _seeded()
    assert a["type"] == "semantic"
    got = manager.get_memory(a["id"])
    assert got["access_count"] == 1
    assert got["content"] == "Alpha note"
    with pytest.raises(ValueError, match="not a valid CliMemoryType"):
        manager.add_memory("x", memory_type="bogus")
    with pytest.raises(ValueError, match="Memory not found"):
        manager.get_memory("missing")


def test_search_rules():
    manager, a, b, c = _seeded()
    out = manager.search_memory("alpha")
    # importance desc, stable on ties; tag match counts.
    assert [item["id"] for item in out["items"]] == [
        a["id"], b["id"], c["id"]]
    assert out["total"] == 3
    limited = manager.search_memory("alpha", limit=2)
    assert limited["total"] == 2  # quirk: total after slicing
    filtered = manager.search_memory(
        "alpha", memory_type="semantic", category="work")
    assert [item["id"] for item in filtered["items"]] == [
        a["id"], c["id"]]


def test_list_stats_clear_export_rules():
    manager, a, b, c = _seeded()
    manager.get_memory(a["id"])
    listed = manager.list_memories(limit=2, offset=1)
    assert listed["total"] == 3
    assert len(listed["items"]) == 2
    stats = manager.memory_stats()
    assert stats["total_memories"] == 3
    assert stats["by_type"] == {"semantic": 2, "episodic": 1}
    assert stats["by_category"] == {"work": 2, "home": 1}
    assert stats["total_accesses"] == 1
    assert stats["avg_importance"] == pytest.approx(
        (0.9 + 0.9 + 0.1) / 3)
    exported = manager.export_memory(category="work")
    assert exported["count"] == 2
    cleared = manager.clear_memory(memory_type="semantic")
    assert cleared == {"cleared": 2, "remaining": 1}
    assert manager.list_memories()["items"][0]["id"] == b["id"]


def test_import_rules():
    manager, a, _b, _c = _seeded()
    out = manager.import_memory({"memories": [
        {"id": a["id"], "content": "dup"},
        {"id": "new-1", "content": "fresh", "type": "meta"},
        {"id": "new-1", "content": "dup in batch"},
        {"content": "no id", "importance": "0.25"},
    ]})
    assert out == {"imported": 2, "skipped": 2, "total": 5}
    assert manager.get_memory("new-1")["content"] == "fresh"
    with pytest.raises(ValueError, match="not a valid CliMemoryType"):
        manager.import_memory({"memories": [
            {"id": "ok-1", "content": "kept"},
            {"id": "bad-1", "content": "x", "type": "bogus"},
        ]})
    # Partial import before the bad row stays (old order).
    assert manager.get_memory("ok-1")["content"] == "kept"
