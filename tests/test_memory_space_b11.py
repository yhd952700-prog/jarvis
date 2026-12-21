"""B-11：memory kernel Space 隔离防串读 + global_legacy 认领落代码。

负测试口径：跨 Space 读不到、global_legacy 不进 Space、Space 条目
不进无上下文旧口径；登记满 30 天未认领默认不可见（旧口径同），
数据保留、认领清单可查、认领后只在目标 Space 恢复可见。
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from src.kernels.memory import (
    MemoryKernel,
    MemoryScope,
    MemoryTier,
    memory_space_context,
)

OLD = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()


def _age_kernel_legacy(kernel: MemoryKernel, entry_id: str) -> None:
    """把一条 legacy 条目的登记时刻改到 31 天前（模拟逾期）。"""
    for entry in kernel._entries.values():
        if entry.id == entry_id:
            entry.legacy_registered_at = datetime.fromisoformat(OLD)
            from src.kernels.memory import _entry_to_row, _key_hash

            kernel._store.persist(
                _entry_to_row(
                    entry, _key_hash(entry.tier, entry.key, entry.space_id)
                )
            )


# ---------------------------------------------------------------- kernel


def test_kernel_cross_space_negative():
    kernel = MemoryKernel(db_path=":memory:")
    kernel.store("quote", "甲底线", tier=MemoryTier.PERSISTENT, space_id="sp-a")
    kernel.store("quote", "乙底线", tier=MemoryTier.PERSISTENT, space_id="sp-b")
    kernel.store("quote", "旧全局", tier=MemoryTier.PERSISTENT)

    assert kernel.recall("quote", space_id="sp-a").value == "甲底线"
    assert kernel.recall("quote", space_id="sp-b").value == "乙底线"
    # 无 Space 上下文只看 global_legacy 桶，看不到任何 Space 条目。
    assert kernel.recall("quote").value == "旧全局"
    # global_legacy 不进 Space；不存在的 Space 什么都读不到。
    assert kernel.recall("quote", space_id="sp-c") is None
    assert [e.value for e in kernel.scope_filter(
        MemoryScope.L0, space_id="sp-a")] == ["甲底线"]
    assert kernel.stats(space_id="sp-a")["total_entries"] == 1
    assert kernel.stats()["total_entries"] == 1
    assert kernel.stats(space_id="sp-c")["total_entries"] == 0

    # 上下文绑定与显式参数等效；上下文外恢复 legacy 桶。
    with memory_space_context("sp-b"):
        assert kernel.recall("quote").value == "乙底线"
        kernel.store("ctx-key", "乙上下文", tier=MemoryTier.PERSISTENT)
    assert kernel.recall("ctx-key") is None
    assert kernel.recall("ctx-key", space_id="sp-b").value == "乙上下文"


def test_kernel_delete_and_compress_scoped():
    kernel = MemoryKernel(db_path=":memory:")
    kernel.store("k", "A", tier=MemoryTier.SHORT_TERM, space_id="sp-a")
    kernel.store("k", "B", tier=MemoryTier.SHORT_TERM, space_id="sp-b")
    # 跨 Space 删除删不到对方条目。
    assert kernel.delete_by_key("k", space_id="sp-c") == 0
    assert kernel.delete_by_key("k", space_id="sp-a") == 1
    assert kernel.recall("k", space_id="sp-b").value == "B"

    kernel.store("s1", "甲1", tier=MemoryTier.SHORT_TERM, space_id="sp-a")
    kernel.store("s2", "乙1", tier=MemoryTier.SHORT_TERM, space_id="sp-b")
    result = kernel.compress(
        source_tier=MemoryTier.SHORT_TERM, space_id="sp-a"
    )
    assert result is not None and result.source_count == 1
    # 乙的源条目未被甲的压缩连带删除/合并。
    assert kernel.recall("s2", space_id="sp-b").value == "乙1"
    assert kernel.recall(result.target_key, space_id="sp-b") is None


def test_kernel_legacy_overdue_invisible_claim_restores():
    kernel = MemoryKernel(db_path=":memory:")
    entry = kernel.store("old", "旧记忆", tier=MemoryTier.PERSISTENT)
    assert kernel.recall("old").value == "旧记忆"
    _age_kernel_legacy(kernel, entry.id)

    # 逾期默认不可见（旧口径同），但数据保留、清单可查。
    assert kernel.recall("old") is None
    assert kernel.scope_filter(MemoryScope.L0) == []
    listing = kernel.list_global_legacy()
    assert [item["id"] for item in listing] == [entry.id]
    assert listing[0]["overdue"] is True

    # 认领后只在目标 Space 恢复可见。
    claimed = kernel.claim_global_legacy(entry.id, "sp-a")
    assert claimed.space_id == "sp-a"
    assert kernel.recall("old", space_id="sp-a").value == "旧记忆"
    assert kernel.recall("old", space_id="sp-b") is None
    assert kernel.recall("old") is None
    assert kernel.list_global_legacy() == []


def test_kernel_claim_refuses_overwrite():
    kernel = MemoryKernel(db_path=":memory:")
    kernel.store("k", "甲已有", tier=MemoryTier.PERSISTENT, space_id="sp-a")
    legacy = kernel.store("k", "旧的", tier=MemoryTier.PERSISTENT)
    with pytest.raises(ValueError):
        kernel.claim_global_legacy(legacy.id, "sp-a")
    assert kernel.recall("k", space_id="sp-a").value == "甲已有"
    assert kernel.recall("k").value == "旧的"


def test_kernel_space_restart_and_legacy_migration(tmp_path):
    # 存量旧库（无 space 列）打开自动迁移登记，旧行不逾期、不丢。
    path = tmp_path / "memory_store.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE memory_entries ("
        " key_hash TEXT PRIMARY KEY, entry_id TEXT NOT NULL,"
        " key TEXT NOT NULL, value TEXT NOT NULL, tier TEXT NOT NULL,"
        " scope TEXT NOT NULL, created_at TEXT NOT NULL,"
        " expires_at TEXT, tags TEXT, correlation_id TEXT NOT NULL,"
        " access_count INTEGER NOT NULL DEFAULT 0, last_accessed TEXT,"
        " provenance TEXT)"
    )
    conn.execute(
        "INSERT INTO memory_entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("persistent:old", "old1", "old", '"旧值"', "persistent", "L1",
         "2025-01-01T00:00:00", None, "[]", "corr1", 0, None, None),
    )
    conn.commit()
    conn.close()

    kernel = MemoryKernel(db_path=str(path))
    assert kernel.recall("old").value == "旧值"
    assert kernel.recall("old", space_id="sp-a") is None
    listing = kernel.list_global_legacy()
    assert listing[0]["legacy_registered_at"]  # 迁移时刻登记
    assert listing[0]["overdue"] is False

    kernel.store("new", "甲新", tier=MemoryTier.PERSISTENT, space_id="sp-a")
    reopened = MemoryKernel(db_path=str(path))
    assert reopened.recall("new", space_id="sp-a").value == "甲新"
    assert reopened.recall("new") is None
    assert reopened.recall("old").value == "旧值"


# ---------------------------------------------------------- account_memory


@pytest.fixture()
def mem_db(monkeypatch, tmp_path):
    from src.gateway import account_memory as am

    path = tmp_path / "memory.sqlite3"
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "no-company.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "no-workbench.db"))
    am._space_backfill_done_paths.discard(str(path.resolve()))
    return path


def _age_account_legacy(path, table, row_id):
    conn = sqlite3.connect(path)
    conn.execute(
        f"UPDATE {table} SET legacy_registered_at = ? WHERE id = ?",
        (OLD, row_id),
    )
    conn.commit()
    conn.close()


def test_account_legacy_overdue_and_claim(mem_db):
    from src.gateway import account_memory as am

    legacy = am.record_entry_for_owner("boss", "旧报价记忆", source="user")
    assert legacy["space_scope"] == "global_legacy"
    assert legacy["legacy_registered_at"]
    decision = am.record_decision("boss", "周报", "旧全局周报")
    _age_account_legacy(mem_db, "account_memory_entries", legacy["id"])
    _age_account_legacy(mem_db, "account_memory_decisions", decision["id"])

    # 逾期：旧口径列表/检索/决定匹配默认不可见。
    assert am._query_entries(("boss",), "") == []
    assert am.search_memories_cross_bot("boss", "报价记忆") == []
    assert am.list_decisions("boss") == []
    assert am.match_decisions("boss", "", "写周报") == []

    # 清单仍可查（含逾期标记），数据未删。
    entries = am.list_global_legacy_entries(("boss",))
    decisions = am.list_global_legacy_decisions(("boss",))
    assert [e["id"] for e in entries] == [legacy["id"]]
    assert entries[0]["overdue"] is True
    assert [d["id"] for d in decisions] == [decision["id"]]

    # 跨 owner 认领不到；本人认领后只在目标 Space 可见。
    assert am.claim_global_legacy_entry(("other",), legacy["id"], "sp-a") is None
    claimed = am.claim_global_legacy_entry(("boss",), legacy["id"], "sp-a")
    assert claimed["space_id"] == "sp-a"
    assert [e["text"] for e in am._query_entries(
        ("boss",), "", space_id="sp-a")] == ["旧报价记忆"]
    assert am._query_entries(("boss",), "", space_id="sp-b") == []
    # 无 Space 旧口径是 owner 全量视图（既有 P0 语义）：认领后恢复可见。
    assert [e["text"] for e in am._query_entries(("boss",), "")] == ["旧报价记忆"]

    claimed_d = am.claim_global_legacy_decision(
        ("boss",), decision["id"], "sp-a"
    )
    assert claimed_d["space_id"] == "sp-a"
    assert [d["action"] for d in am.match_decisions(
        "boss", "bot-a", "写周报", space_id="sp-a")] == ["旧全局周报"]
    assert am.match_decisions(
        "boss", "bot-b", "写周报", space_id="sp-b") == []


def test_account_claim_routes_registered():
    from src.gateway import account_memory as am

    paths = {route.path for route in am.router.routes}
    assert "/v1/memory/global-legacy" in paths
    assert "/v1/memory/global-legacy/claim" in paths


# --------------------------------------------------------------- lt_memory


def test_lt_memory_legacy_overdue_and_claim(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "lt.sqlite3")
    )
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.ai.knowledge import memory as lt
    from src.ai.knowledge.service import Viewer

    boss = Viewer(principal="boss", subtree=("boss",), is_root=True)
    created = lt.create_memory(boss, content="旧企业记忆", title="旧")
    assert created["space_scope"] == "global_legacy"

    conn = sqlite3.connect(tmp_path / "lt.sqlite3")
    conn.execute(
        "UPDATE lt_memories SET legacy_registered_at = ? WHERE id = ?",
        (OLD, created["id"]),
    )
    conn.commit()
    conn.close()

    # 逾期旧口径不可见；清单可查；认领后只在目标 Space 可见。
    assert lt.list_memories(boss)["total"] == 0
    with pytest.raises(Exception):
        lt.get_memory(boss, created["id"])
    listing = lt.list_global_legacy(boss)
    assert [item["id"] for item in listing] == [created["id"]]
    assert listing[0]["overdue"] is True

    other = Viewer(principal="other", subtree=("other",), is_root=False)
    assert lt.claim_global_legacy(other, created["id"], "sp-a") is None
    claimed = lt.claim_global_legacy(boss, created["id"], "sp-a")
    assert claimed["space_id"] == "sp-a"
    in_a = Viewer(
        principal="boss", subtree=("boss",), is_root=True, space_id="sp-a"
    )
    in_b = Viewer(
        principal="boss", subtree=("boss",), is_root=True, space_id="sp-b"
    )
    assert lt.list_memories(in_a)["total"] == 1
    assert lt.list_memories(in_b)["total"] == 0
