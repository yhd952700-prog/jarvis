"""recall-check 20261228 guards: shadow recall, tampered rows,
garbage limit/query/owner, tier/owner bypass, graph verdicts."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest


@pytest.fixture()
def acct_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB",
                       str(tmp_path / "acct.db"))
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path / "mem"))
    return tmp_path


def _kernel():
    from src.kernels.memory import (
        MemoryEntry, MemoryKernel, MemoryScope, MemoryTier)
    kernel = MemoryKernel(db_path=":memory:")
    now = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)
    entry = MemoryEntry(
        id="e1", key="alice-key", value="v1",
        tier=MemoryTier.LONG_TERM, scope=MemoryScope.L1,
        created_at=now, expires_at=None, tags={"GPU", "café"},
        space_id="alice")
    kernel._entries["long_term:alice-key"] = entry
    return kernel, entry, now


def test_kernel_recall_shadow_tags_key_and_tampered_rows():
    from src.kernels.memory import MemoryEntry, MemoryScope, MemoryTier
    kernel, entry, now = _kernel()
    assert kernel.recall("alice-key", tags={"gpu"},
                         space_id="alice").value == "v1"
    assert kernel.recall("alice-key", tags={"ＧＰＵ"},
                         space_id="alice").value == "v1"
    assert kernel.recall("alice-key", tags={"café"},
                         space_id="alice").value == "v1"
    assert kernel.recall("ａlice-key", space_id="alice").value == "v1"

    class Evil(list):
        def __iter__(self):
            raise RuntimeError("hook")
    assert kernel.recall("alice-key", tier_filter=Evil(),
                         space_id="alice") is None
    assert kernel.recall("alice-key", tier_filter=["banana"],
                         space_id="alice") is None
    newer = MemoryEntry(
        id="e2", key="alice-key", value="v2",
        tier=MemoryTier.MID_TERM, scope=MemoryScope.L1,
        created_at=now + timedelta(minutes=1), expires_at=None,
        tags={"GPU"}, space_id="alice")
    kernel._entries["mid_term:alice-key"] = newer
    entry.created_at = "garbage"
    assert kernel.recall("alice-key", space_id="alice").value == "v2"
    entry.created_at = now + timedelta(days=3650)
    assert kernel.recall("alice-key", space_id="alice").value == "v2"
    entry.created_at = now
    newer.expires_at = "garbage"
    assert kernel.recall("alice-key", space_id="alice").value == "v1"
    kernel._entries["junk"] = {"key": "alice-key"}
    assert kernel.recall("alice-key", space_id="alice").value == "v1"


def test_knowledge_recall_shadow_filters_and_limit(acct_env):
    from src.knowledge.memory import MemoryManager
    mm = MemoryManager(user_id="alice", space_id="alice")
    mm.remember("GPU cluster notes café", tags=["gpu"])
    assert [i.content for i in mm.recall("ＧＰＵ")]
    assert [i.content for i in mm.recall("café")]
    assert mm.recall("GPU", filters={"tags": ["nonexistent"]}) == []
    assert [i.content for i in mm.recall(
        "GPU", filters={"tags": ["ＧＰＵ"]})]
    assert mm.recall("GPU", filters={"space_id": "bob"}) == []
    # Judged user scope overrides a caller user_id filter.
    assert [i.content for i in mm.recall(
        "GPU", filters={"user_id": "bob"})]
    assert mm.recall("GPU", filters="gpu") == []
    assert mm.recall("GPU", limit=0) == []
    assert mm.recall("GPU", limit=-5) == []
    assert len(mm.recall("GPU", limit="x")) == 1
    assert len(mm.recall("GPU", tier="semantic")) == 1
    assert mm.recall("GPU", tier="banana") == []


def test_mem0_recall_tier_dedupe_owner_and_filters():
    from src.knowledge.memory import (
        KnowledgeMemoryTier, Mem0Backend)
    seen = {}

    class Fake:
        def search(self, query, top_k, filters):
            seen.update(filters)
            return {"results": [
                {"id": "m1", "memory": "wrong tier",
                 "metadata": {"tier": "working", "user_id": "alice",
                              "space_id": "alice"}},
                {"id": "m2", "memory": "right",
                 "metadata": {"tier": "semantic", "user_id": "alice",
                              "space_id": "alice"}},
                {"id": "m2", "memory": "dup",
                 "metadata": {"tier": "semantic", "user_id": "alice",
                              "space_id": "alice"}},
                {"id": "m3", "memory": "ownerless",
                 "metadata": {"tier": "semantic",
                              "space_id": "alice"}},
            ]}

        def get(self, memory_id):
            return {"id": memory_id, "memory": "ownerless",
                    "metadata": {"tier": "semantic",
                                 "space_id": "alice"}}

    backend = object.__new__(Mem0Backend)
    backend.user_id = "alice"
    backend.config = {}
    backend._memory = Fake()
    # Caller scope keys disagreeing with the judged scope fail
    # closed empty; they never ride into the upstream filters.
    assert backend.search(
        "x", user_id="alice", tier=KnowledgeMemoryTier.SEMANTIC,
        space_id="alice",
        filters={"space_id": "bob", "user_id": "bob"}) == []
    items = backend.search(
        "x", user_id="alice", tier=KnowledgeMemoryTier.SEMANTIC,
        space_id="alice",
        filters={"space_id": "alice", "tier": "semantic",
                 "user_id": "alice"})
    assert [(i.id, i.content) for i in items] == [("m2", "right")]
    assert seen["user_id"] == "alice"
    assert seen["space_id"] == "alice"
    assert seen["tier"] == "semantic"
    assert backend.get("m9", user_id="alice", space_id="alice") is None


def _seed_account(owner="alice"):
    from src.gateway.account_memory import _raw_connect
    with _raw_connect() as conn:
        conn.execute(
            "INSERT INTO account_memory_entries"
            " (id, owner, text, source, tags, created_at, space_id,"
            "  legacy_registered_at) VALUES (?,?,?,?,?,?,?,?)",
            ("r1", owner, "GPU cluster annual meeting notes",
             "manual", '["gpu"]', "2026-12-28T00:00:00+00:00",
             "alice", None))
        conn.commit()


def test_account_recall_garbage_and_shadow(acct_env):
    from src.gateway.account_memory import recall_entries_for_owners
    _seed_account()
    assert recall_entries_for_owners(
        "alice", "ＧＰＵ cluster", space_id="alice")
    assert recall_entries_for_owners([{"x": 1}], "GPU cluster") == []
    assert recall_entries_for_owners(["alice"], {"q": 1}) == []
    assert len(recall_entries_for_owners(
        ["alice"], "GPU cluster", limit="x", space_id="alice")) == 1
    assert recall_entries_for_owners(
        ["alice"], "GPU cluster", limit=0, space_id="alice") == []
    assert recall_entries_for_owners(
        ["alice"], "GPU cluster", space_id={"x": 1}) == []
    assert len(recall_entries_for_owners(
        ["alice", "ＡＬＩＣＥ"], "GPU cluster",
        min_score="x", space_id="alice")) == 1


def test_a2a_a3s_recall_garbage_and_shadow(acct_env):
    from src.gateway.a2a import recall_memories
    from src.gateway.a3s import recall_with_corrections
    _seed_account()
    assert recall_memories("alice", "ＧＰＵ cluster")
    assert recall_memories("alice", 123) == []
    assert recall_memories({"x": 1}, "GPU cluster") == []
    assert len(recall_memories("alice", "GPU cluster", limit="x")) == 1
    assert recall_memories("alice", "GPU cluster", limit=0) == []
    assert recall_with_corrections("alice", {"q": 1}) == []
    assert len(recall_with_corrections(
        "alice", "GPU cluster", limit="x")) == 1
    assert recall_with_corrections("alice", "GPU cluster", limit=0) == []


def test_graph_recall_facts_judged():
    from src.kernels.memory.graph import TemporalFactGraph
    graph = TemporalFactGraph(":memory:")
    now = datetime.now(timezone.utc)

    def edge(i, **kw):
        row = dict(
            uuid=f"e{i}", group_id="space:alice",
            source_node_uuid="n1", target_node_uuid="n2",
            name="likes", fact="alice likes tea",
            valid_at=now - timedelta(days=1), invalid_at=None,
            created_at=now)
        row.update(kw)
        return SimpleNamespace(**row)

    class Ops:
        def __init__(self, rows):
            self.rows = rows

        async def get_by_group_ids(self, driver, ids):
            return self.rows

    fake = SimpleNamespace(
        entity_edge_ops=Ops([
            edge(1), edge(1),
            edge(2, invalid_at=now - timedelta(hours=1)),
            edge(3, created_at="garbage"),
            edge(4, fact="sk-" + "a" * 40),
            edge(5, valid_at="garbage"),
        ]),
        entity_node_ops=Ops([
            SimpleNamespace(uuid="n1", name="alice",
                            group_id="space:alice"),
            SimpleNamespace(uuid="n2", name="tea",
                            group_id="space:alice"),
            SimpleNamespace(uuid="n1", name="mallory",
                            group_id="space:alice"),
        ]))

    async def fake_open():
        return fake

    graph._open_driver = fake_open
    facts = graph.recall_facts(resolved_space="alice")
    assert [f.id for f in facts] == ["e1", "e3"]
    assert all(f.subject == "alice" for f in facts)
    assert graph.recall_facts(
        resolved_space="alice", include_invalidated="false") == facts
    assert [f.id for f in graph.recall_facts(
        resolved_space="alice", include_invalidated=True)] == [
            "e1", "e2", "e3"]
    assert graph.recall_facts(resolved_space="alice", limit=0) == []
    assert len(graph.recall_facts(
        resolved_space="alice", limit="x")) == 2
    assert graph.recall_facts(
        resolved_space="alice", subject="ａlice")
    assert graph.recall_facts(resolved_space="alice", as_of="x") == []
