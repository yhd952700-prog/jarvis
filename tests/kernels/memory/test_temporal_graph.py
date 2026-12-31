"""时序知识图谱后端测试（Graphiti[relate] 嵌入，kernels/memory 唯一权威下）。

覆盖：事实写入/召回、valid_from/valid_to 生效区间、失效收口、
Space 隔离负测（跨 Space 读不到/失效不了/计数不泄露）、
global_legacy 桶隔离、落盘重开持久化、懒打开（stats 不触发导入）、
scoped clear 只清本 Space。图谱包未装时整组 skip（如实，不假装通过）。
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from src._time import utc_now
from src.kernels.memory import MemoryKernel
from src.kernels.memory.graph import (
    TemporalFact,
    graph_package_available,
    group_id_for_space,
)

ROOT = Path(__file__).resolve().parents[3]

requires_graph = pytest.mark.skipif(
    not graph_package_available(),
    reason="graphiti-core[relate] 未安装（图谱后端不可用）",
)


def test_group_id_mapping_no_collision():
    assert group_id_for_space("space-a") == "space:space-a"
    assert group_id_for_space("") == "legacy:global"
    # 真实 Space 名无法冒充 legacy 桶
    assert group_id_for_space("legacy:global") != group_id_for_space("")


def test_temporal_fact_active_window():
    now = utc_now()
    fact = TemporalFact(
        id="f1", subject="A", relation="R", object="B", fact="A R B",
        valid_from=now - timedelta(days=1),
        valid_to=now + timedelta(days=1),
        created_at=now,
    )
    assert fact.is_active_at(now)
    assert not fact.is_active_at(now - timedelta(days=2))
    assert not fact.is_active_at(now + timedelta(days=2))


@requires_graph
class TestTemporalGraph:
    @pytest.fixture
    def mk(self):
        kernel = MemoryKernel(db_path=":memory:")
        yield kernel
        if kernel._graph is not None:
            kernel._graph.close()

    def test_lazy_open_stats_does_not_open_graph(self, mk):
        status = mk.graph_status()
        assert status["available"] is True
        assert status["opened"] is False
        stats = mk.stats(space_id="space-a")
        assert stats["graph"]["opened"] is False

    def test_store_and_recall_fact(self, mk):
        fact = mk.store_fact(
            "Alice", "WORKS_AT", "Acme", space_id="space-a"
        )
        assert fact.subject == "Alice"
        assert fact.object == "Acme"
        assert fact.valid_from is not None
        assert fact.valid_to is None
        recalled = mk.recall_facts(space_id="space-a")
        assert [f.id for f in recalled] == [fact.id]
        assert recalled[0].relation == "WORKS_AT"
        by_subject = mk.recall_facts(subject="Alice", space_id="space-a")
        assert len(by_subject) == 1
        assert mk.recall_facts(subject="Bob", space_id="space-a") == []

    def test_cross_space_negative(self, mk):
        fact = mk.store_fact(
            "Alice", "WORKS_AT", "Acme", space_id="space-a"
        )
        # 跨 Space 读不到、计数为零、失效返回 None（不泄露存在性）
        assert mk.recall_facts(space_id="space-b") == []
        counts_b = mk.graph_counts(space_id="space-b")
        assert counts_b["facts"] == 0
        assert counts_b["entities"] == 0
        assert mk.invalidate_fact(fact.id, space_id="space-b") is None
        # 本 Space 仍生效
        assert len(mk.recall_facts(space_id="space-a")) == 1
        counts_a = mk.graph_counts(space_id="space-a")
        assert counts_a["facts"] == 1
        assert counts_a["active_facts"] == 1
        assert counts_a["entities"] == 2

    def test_legacy_bucket_isolated_from_space(self, mk):
        mk.store_fact("Old", "RELATED_TO", "Thing")  # 无 Space -> legacy 桶
        assert len(mk.recall_facts()) == 1
        assert mk.recall_facts(space_id="space-a") == []
        mk.store_fact("New", "RELATED_TO", "Thing", space_id="space-a")
        assert len(mk.recall_facts()) == 1
        assert len(mk.recall_facts(space_id="space-a")) == 1

    def test_validity_window_and_invalidate(self, mk):
        now = utc_now()
        past = mk.store_fact(
            "Alice", "LIVES_IN", "Paris", space_id="space-a",
            valid_from=now - timedelta(days=365),
            valid_to=now - timedelta(days=1),
        )
        current = mk.store_fact(
            "Alice", "LIVES_IN", "Berlin", space_id="space-a",
            valid_from=now - timedelta(days=1),
        )
        active = mk.recall_facts(space_id="space-a")
        assert [f.id for f in active] == [current.id]
        everything = mk.recall_facts(
            space_id="space-a", include_invalidated=True
        )
        assert {f.id for f in everything} == {past.id, current.id}
        as_of_past = mk.recall_facts(
            space_id="space-a", as_of=now - timedelta(days=30)
        )
        assert [f.id for f in as_of_past] == [past.id]
        # 失效收口后默认召回不再出现，历史仍可查
        closed = mk.invalidate_fact(current.id, space_id="space-a")
        assert closed is not None
        assert closed.valid_to is not None
        assert mk.recall_facts(space_id="space-a") == []
        assert len(mk.recall_facts(
            space_id="space-a", include_invalidated=True)) == 2

    def test_invalid_fact_rejected(self, mk):
        with pytest.raises(ValueError):
            mk.store_fact("", "R", "B", space_id="space-a")
        now = utc_now()
        with pytest.raises(ValueError):
            mk.store_fact(
                "A", "R", "B", space_id="space-a",
                valid_from=now, valid_to=now - timedelta(days=1),
            )

    def test_scoped_clear_only_own_space(self, mk):
        mk.store_fact("Alice", "WORKS_AT", "Acme", space_id="space-a")
        mk.store_fact("Bob", "WORKS_AT", "Globex", space_id="space-b")
        mk.clear(space_id="space-a")
        assert mk.recall_facts(space_id="space-a") == []
        assert len(mk.recall_facts(space_id="space-b")) == 1

    def test_persistence_reopen(self, tmp_path):
        graph_path = str(tmp_path / "memory_graph.relate")
        first = MemoryKernel(
            db_path=str(tmp_path / "memory_store.db"),
            graph_db_path=graph_path,
        )
        fact = first.store_fact(
            "Alice", "WORKS_AT", "Acme", space_id="space-a"
        )
        first._graph.close()
        second = MemoryKernel(
            db_path=str(tmp_path / "memory_store.db"),
            graph_db_path=graph_path,
        )
        try:
            recalled = second.recall_facts(space_id="space-a")
            assert [f.id for f in recalled] == [fact.id]
            assert second.recall_facts(space_id="space-b") == []
        finally:
            if second._graph is not None:
                second._graph.close()


def test_frontend_memory_graph_line_contract():
    """前端记忆面状态/计数行契约：island 行 + layers 单通道 graph 层。"""
    island_path = ROOT / "frontend/src/workbench/settings-island.tsx"
    gateway_path = ROOT / "src/gateway/account_memory.py"
    if not island_path.exists() or not gateway_path.exists():
        pytest.skip("frontend/gateway not in sparse checkout")
    island = island_path.read_text(encoding="utf-8")
    assert 't="记忆图谱"' in island
    assert "memoryGraph" in island
    gateway = gateway_path.read_text(encoding="utf-8")
    assert '"graph": _memory_graph_layer(space_id)' in gateway
    assert "graph_counts" in gateway
    # 单通道：图谱计数只经既有 /layers，不新增一级入口/端点
    assert gateway.count('@router.get("/layers")') == 1
