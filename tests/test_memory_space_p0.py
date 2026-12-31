"""P0 Memory space_id 列：两 Space 互不可见 / 私有不自动共享 /
旧数据回填可读 / 重启保留 / global 只代表当前 Space。"""
from __future__ import annotations

import json
import sqlite3

import pytest

from src.gateway import account_memory as am


@pytest.fixture()
def mem_db(monkeypatch, tmp_path):
    path = tmp_path / "memory.sqlite3"
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "no-company.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "no-workbench.db"))
    am._space_backfill_done_paths.discard(str(path.resolve()))
    return path


def _texts(entries):
    return sorted(e["text"] for e in entries)


def test_two_spaces_entries_mutually_invisible(mem_db):
    a = am.record_entry_for_owner("boss", "甲公司报价底线", source="bot",
                                  tags=["bot:bot-a"], space_id="sp-a")
    am.record_entry_for_owner("boss", "乙公司报价底线", source="bot",
                              tags=["bot:bot-b"], space_id="sp-b")
    am.record_entry_for_owner("boss", "账号级旧记忆", source="user", tags=[])
    assert a["space_id"] == "sp-a" and a["space_scope"] == "space"

    assert _texts(am._query_entries(("boss",), "", space_id="sp-a")) == ["甲公司报价底线"]
    assert _texts(am._query_entries(("boss",), "", space_id="sp-b")) == ["乙公司报价底线"]
    # 账号级（无 Space 上下文）仍全可见，API 兼容；global_legacy 不进 Space。
    assert len(am._query_entries(("boss",), "")) == 3
    legacy = [e for e in am._query_entries(("boss",), "")
              if e["text"] == "账号级旧记忆"][0]
    assert legacy["space_id"] == "" and legacy["space_scope"] == "global_legacy"
    # 跨 Bot 检索带 space_id 只回该 Space。
    hits = am.search_memories_cross_bot("boss", "报价底线", space_id="sp-a")
    assert [h["text"] for h in hits] == ["甲公司报价底线"]


def test_global_decision_scoped_to_current_space(mem_db):
    am.record_decision("boss", "报价", "甲公司报价含税", bot_id="",
                       space_id="sp-a")
    am.record_decision("boss", "报价", "乙公司报价不含税", bot_id="",
                       space_id="sp-b")
    am.record_decision("boss", "周报", "旧全局周报中文", bot_id="")  # legacy
    am.record_decision("boss", "报价", "甲员工专用", bot_id="bot-a",
                       space_id="sp-a")

    a = am.match_decisions("boss", "bot-a", "帮我报价", space_id="sp-a")
    assert sorted(d["action"] for d in a) == ["甲公司报价含税", "甲员工专用"]
    b = am.match_decisions("boss", "bot-b", "帮我报价", space_id="sp-b")
    assert [d["action"] for d in b] == ["乙公司报价不含税"]
    # legacy global 不对已绑 Space 的 Bot 生效（防跨公司），
    # 无 Space 上下文的账号级会话保留兼容。
    assert am.match_decisions("boss", "bot-a", "写周报", space_id="sp-a") == []
    assert [d["action"] for d in
            am.match_decisions("boss", "", "写周报")] == ["旧全局周报中文"]
    # Space 列表只看本 Space，global_legacy 不进。
    assert sorted(d["action"] for d in
                  am.list_decisions("boss", space_id="sp-a")) == \
        ["甲公司报价含税", "甲员工专用"]


def _make_legacy_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE account_memory_entries (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, text TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL);
        CREATE TABLE account_memory_decisions (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL,
            bot_id TEXT NOT NULL DEFAULT '', trigger TEXT NOT NULL,
            action TEXT NOT NULL, hits INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        """
    )
    rows = [
        ("e1", "boss", "甲的旧记忆", "bot", json.dumps(["bot:bot-a"])),
        ("e2", "boss", "乙的旧记忆", "bot", json.dumps(["bot:bot-b"])),
        ("e3", "boss", "无归属旧记忆", "user", "[]"),
        ("e4", "boss", "未知员工记忆", "bot", json.dumps(["bot:ghost"])),
        ("e5", "boss", "双员工跨公司记忆", "bot",
         json.dumps(["bot:bot-a", "bot:bot-b"])),
    ]
    for rid, owner, text, source, tags in rows:
        conn.execute(
            "INSERT INTO account_memory_entries VALUES (?,?,?,?,?,?)",
            (rid, owner, text, source, tags, "2026-01-01T00:00:00+00:00"))
    conn.execute(
        "INSERT INTO account_memory_decisions VALUES (?,?,?,?,?,?,?,?)",
        ("d1", "boss", "bot-a", "报价", "甲决定", 0,
         "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"))
    conn.execute(
        "INSERT INTO account_memory_decisions VALUES (?,?,?,?,?,?,?,?)",
        ("d2", "boss", "", "周报", "旧全局决定", 0,
         "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"))
    conn.commit()
    conn.close()


def test_legacy_backfill_idempotent_and_readable(mem_db):
    _make_legacy_db(mem_db)
    result = am.backfill_memory_space_ids(
        bot_space_map={"bot-a": "sp-a", "bot-b": "sp-b"})
    assert result["entries_updated"] == 2
    assert result["decisions_updated"] == 1
    assert result["skipped_ambiguous"] == 1  # e5 双引用跨 Space 不猜
    assert result["backup_path"]  # 有变更先备份

    by_text = {e["text"]: e for e in am._query_entries(("boss",), "")}
    assert by_text["甲的旧记忆"]["space_id"] == "sp-a"
    assert by_text["乙的旧记忆"]["space_id"] == "sp-b"
    for text in ("无归属旧记忆", "未知员工记忆", "双员工跨公司记忆"):
        assert by_text[text]["space_id"] == ""
        assert by_text[text]["space_scope"] == "global_legacy"
    assert _texts(am._query_entries(("boss",), "", space_id="sp-a")) == ["甲的旧记忆"]
    assert [d["action"] for d in am.list_decisions("boss", space_id="sp-a")] == ["甲决定"]

    # 幂等：再跑零更新、不再备份。
    again = am.backfill_memory_space_ids(
        bot_space_map={"bot-a": "sp-a", "bot-b": "sp-b"})
    assert again["entries_updated"] == 0 and again["decisions_updated"] == 0
    assert again["backup_path"] is None


def test_restart_retention(mem_db):
    am.record_entry_for_owner("boss", "重启后还在", source="bot",
                              tags=["bot:bot-a"], space_id="sp-a")
    # 模拟重启：清进程内回填标记，重新走连接路径读盘。
    am._space_backfill_done_paths.clear()
    entries = am._query_entries(("boss",), "", space_id="sp-a")
    assert [e["text"] for e in entries] == ["重启后还在"]
    conn = sqlite3.connect(mem_db)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(account_memory_entries)")}
    conn.close()
    assert "space_id" in cols


def test_private_not_shared_within_same_space(mem_db, monkeypatch):
    """同 Space 不等于自动共享：private 配置的员工记忆 reader 读不到，
    条目 Space 与 reader 不一致时即使配置共享也读不到。"""
    from src.gateway import config_consumption as cc

    bots = {
        "reader": {"id": "reader", "space_id": "sp-a", "company_id": "co-a",
                   "department": "", "advanced_config": {}},
        "private-peer": {
            "id": "private-peer", "space_id": "sp-a", "company_id": "co-a",
            "department": "",
            "advanced_config": {"model_memory": {"memory": {
                "private": True, "department_shared": False,
                "space_knowledge": False, "company_knowledge": False}}}},
        "sharing-peer": {
            "id": "sharing-peer", "space_id": "sp-a", "company_id": "co-a",
            "department": "",
            "advanced_config": {"model_memory": {"memory": {
                "private": True, "department_shared": False,
                "space_knowledge": True, "company_knowledge": False}}}},
    }
    monkeypatch.setattr(cc, "_bot_of", lambda owner, bot_id: bots.get(bot_id))
    # 同 Space 私有：不可见。
    assert cc.memory_entry_visible_to_reader(
        "boss", "reader", "private-peer", entry_space_id="sp-a") is False
    # 同 Space 且配置 space 共享 + 条目属本 Space：可见。
    assert cc.memory_entry_visible_to_reader(
        "boss", "reader", "sharing-peer", entry_space_id="sp-a") is True
    # 配置共享但条目是旧 Space / global_legacy：不可见。
    assert cc.memory_entry_visible_to_reader(
        "boss", "reader", "sharing-peer", entry_space_id="sp-old") is False
    assert cc.memory_entry_visible_to_reader(
        "boss", "reader", "sharing-peer", entry_space_id="") is False


def test_inmemory_and_manager_space_filter(monkeypatch, tmp_path):
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path / "mem"))
    from src.knowledge.memory import create_memory_manager

    mgr_a = create_memory_manager(user_id="boss", space_id="sp-a")
    mgr_b = create_memory_manager(user_id="boss", space_id="sp-b")
    # 同一后端文件（同 user）两 Manager 共享存储，靠 space 过滤隔离。
    mgr_b.backend = mgr_a.backend
    id_a = mgr_a.remember("甲公司机密报价")
    mgr_b.remember("乙公司机密报价")
    assert [i.content for i in mgr_a.recall("机密报价")] == ["甲公司机密报价"]
    assert [i.content for i in mgr_b.recall("机密报价")] == ["乙公司机密报价"]
    assert mgr_b.get_memory(id_a) is None
    assert mgr_b.forget(id_a) is False
    assert mgr_a.get_memory(id_a).space_id == "sp-a"
    # 重启保留：新 Manager 从文件加载后仍按 Space 过滤。
    mgr_a2 = create_memory_manager(user_id="boss", space_id="sp-a")
    assert [i.content for i in mgr_a2.recall("机密报价")] == ["甲公司机密报价"]
