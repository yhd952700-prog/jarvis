"""memory-check-c: kernels/memory residual judgement guards."""
import pytest
from src.kernels.memory import MemoryKernel, MemoryScope, MemoryTier, memory_space_context

def mk(): return MemoryKernel(db_path=":memory:")

def test_container_space_never_repr_bucket():
    m = mk()
    with pytest.raises(ValueError):
        m.store("a", 1, space_id={"api_key": "SECRET"})
    with pytest.raises(ValueError):
        m.store("a", 1, space_id="x" * 100000)
    with memory_space_context({"api_key": "SECRET"}):
        e = m.store("b", 2)
    assert e.space_id == "" and "SECRET" not in str(m.stats())

def test_store_shapes_judged():
    m = mk()
    with pytest.raises(ValueError):
        m.store({"api_key": "SECRET"}, 1)
    e = m.store("a", 1, tags="abc", tier="mid_term", scope="L1")
    assert e.tags == {"abc"} and e.tier is MemoryTier.MID_TERM
    with pytest.raises(ValueError):
        m.store("b", 1, tier="bogus")
    with pytest.raises(ValueError):
        m.store("b", 1, scope={"api_key": "SECRET"})

def test_recall_garbage_fail_closed():
    m = mk(); m.store("a", 1, tags={"x"})
    assert m.recall("a", tags="x") is not None
    assert m.recall({"api_key": "SECRET"}) is None
    assert m.recall("a", scope="bogus") is None
    assert m.recall("a", tier_filter=["bogus", {"x": 1}]) is None
    assert m.scope_filter("bogus") == []
    assert m.scope_filter(MemoryScope.L1, max_access_count="x") == []

def test_tampered_entry_never_crashes_reads():
    m = mk(); m.store("a", 1, tags={"x"})
    e = list(m._entries.values())[0]
    e.access_count = {"api_key": "SECRET"}; e.tags = "abc"
    assert m.stats()["total_access_count"] == 0
    assert m.recall("a", tags={"abc"}) is not None

def test_compress_and_remember_garbage():
    m = mk(); m.store("a", 1, tier=MemoryTier.SHORT_TERM)
    with pytest.raises(ValueError):
        m.compress(source_tier="bogus")
    assert m.compress(max_entries=-1) is None
    with pytest.raises(ValueError):
        m.remember("bogus", "a", 1)

def test_legacy_list_and_claim_judged(monkeypatch, tmp_path):
    monkeypatch.setenv('AUDIT_DB_PATH', str(tmp_path / 'audit.db'))
    m = mk(); e = m.store("a", 1)
    assert m.list_global_legacy(limit="x")
    with pytest.raises(ValueError):
        m.claim_global_legacy(e.id, {"api_key": "SECRET"})
    claimed = m.claim_global_legacy(e.id, "sp-a")
    assert claimed is not None and claimed.space_id == "sp-a"
