"""fe10/buttons：会话压缩 / 撤回上一轮最小后端（七对象 A 类）。

覆盖：summarize_overflow keep 按条数（跨会话 seq 交错不误折）、
delete_last_turn（行/FTS/摘要污染重建）、路由本人门与 Space 门负测
（他人会话、跨 Space、不存在 Space 一律中性 404）。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.ai.conversation_store import ConversationStore
from src.gateway import chat as chat_module


def make_store(tmp_path) -> ConversationStore:
    return ConversationStore(db_path=str(tmp_path / "conv.db"))


def seed(store, principal, turns, tag=""):
    for turn in range(1, turns + 1):
        store.append_turn(
            principal, turn,
            f"{tag}问题{turn} 预算三百元",
            f"{tag}回答{turn}",
        )


def test_summarize_overflow_keep_counts_messages_not_seq_gap(tmp_path):
    store = make_store(tmp_path)
    # 另一会话大量交错写入，把本会话 seq 拉出大间隔：旧 seq 差写法
    # 会把 keep 之内也折掉，新写法只折条数之外的。
    for turn in range(1, 11):
        store.append_turn("jarvis-alice-s1", turn, f"问题{turn}", f"回答{turn}")
        for other in range(20):
            # chat-check: turn 须为正整数且逐条唯一（旧 other 从 0 起被拒）
            store.append("jarvis-bob-s2", (turn - 1) * 20 + other + 1,
                         "user", "噪音")
    folded = store.summarize_overflow("jarvis-alice-s1", keep_messages=12)
    assert folded == 8  # 20 条 - 保留 12 条
    assert store.get_summary("jarvis-alice-s1")
    # 幂等：再压无新折叠
    assert store.summarize_overflow("jarvis-alice-s1", keep_messages=12) == 0
    # 历史行不删
    assert store.message_count("jarvis-alice-s1") == 20


def test_delete_last_turn_removes_rows_and_search(tmp_path):
    store = make_store(tmp_path)
    seed(store, "jarvis-alice-s1", 3)
    result = store.delete_last_turn("jarvis-alice-s1")
    assert result == {
        "turn": 3, "removed": 2, "remaining": 4, "summary_reset": False,
    }
    assert [m["content"] for m in store.load("jarvis-alice-s1")] == [
        "问题1 预算三百元", "回答1", "问题2 预算三百元", "回答2",
    ]
    hits = store.search("alice", "回答3")
    assert not any(
        "回答3" in str(r.get("snippet") or r.get("content") or "")
        for r in hits.get("results") or []
    )
    assert store.delete_last_turn("jarvis-nobody-x") is None


def test_delete_last_turn_resets_contaminated_summary(tmp_path):
    store = make_store(tmp_path)
    seed(store, "jarvis-alice-s1", 10, tag="秘密标记")
    # keep=2 把第 10 轮之前全折进摘要；再手动把摘要 last_seq 推到
    # 覆盖最后一轮，模拟摘要已含被撤回内容。
    assert store.summarize_overflow("jarvis-alice-s1", keep_messages=2) == 18
    assert "秘密标记" in store.get_summary("jarvis-alice-s1")
    with store._lock:
        store._conn.execute(
            "UPDATE conversation_summaries SET last_seq = "
            "(SELECT MAX(seq) FROM conversation_turns "
            "WHERE principal_id = ?) WHERE principal_id = ?",
            ("jarvis-alice-s1", "jarvis-alice-s1"),
        )
        store._conn.commit()
    result = store.delete_last_turn("jarvis-alice-s1")
    assert result["summary_reset"] is True
    assert result["remaining"] == 18
    # 重建摘要按 240 窗口：剩余 18 条不折叠，摘要为空，被撤回的
    # 第 10 轮内容不经摘要回流。
    assert "问题10" not in store.get_summary("jarvis-alice-s1")


@pytest.fixture()
def routes(tmp_path, monkeypatch):
    store = make_store(tmp_path)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    chat_module._sessions.clear()
    yield store
    chat_module._sessions.clear()


def ctx(principal):
    return SimpleNamespace(principal=principal)


def test_compact_and_undo_routes_own_session(routes):
    seed(routes, "jarvis-alice-workbench-bot1", 10)
    out = chat_module.chat_compact_session(
        "workbench-bot1",
        chat_module.CompactSessionRequest(keep_messages=12),
        space_id=None, context=ctx("alice"),
    )
    assert out["compacted"] is True and out["folded"] == 8
    assert out["total_messages"] == 20 and out["summary_chars"] > 0
    out2 = chat_module.chat_compact_session(
        "workbench-bot1", None, space_id=None, context=ctx("alice"),
    )
    assert out2["compacted"] is False and out2["folded"] == 0
    undone = chat_module.chat_undo_last_turn(
        "workbench-bot1", space_id=None, context=ctx("alice"),
    )
    assert undone["undone"] is True and undone["turn"] == 10
    assert undone["removed"] == 2 and undone["remaining"] == 18
    assert undone["scope"] == "conversation_history_only"


def test_compact_undo_other_principal_neutral_404(routes):
    seed(routes, "jarvis-alice-workbench-bot1", 3)
    for call in (
        lambda: chat_module.chat_compact_session(
            "workbench-bot1", None, space_id=None, context=ctx("bob")),
        lambda: chat_module.chat_undo_last_turn(
            "workbench-bot1", space_id=None, context=ctx("bob")),
        lambda: chat_module.chat_undo_last_turn(
            "workbench-ghost", space_id=None, context=ctx("alice")),
    ):
        with pytest.raises(HTTPException) as exc:
            call()
        assert exc.value.status_code == 404
    # 他人尝试未动数据
    assert routes.message_count("jarvis-alice-workbench-bot1") == 6


def test_compact_undo_cross_space_neutral_404(routes, tmp_path, monkeypatch):
    from src.company_space import (
        _reset_company_space_store,
        get_company_space_store,
    )

    monkeypatch.setenv(
        "JARVIS_COMPANY_SPACE_DB", str(tmp_path / "company_space.db"))
    _reset_company_space_store()
    try:
        spaces = get_company_space_store()
        comp_a = spaces.create_company("公司A", "alice")
        comp_b = spaces.create_company("公司B", "bob")
        spaces.bind_bot("bot1", comp_b["company_id"])
        seed(routes, "jarvis-alice-workbench-bot1", 3)
        # bot 属 B 空间，带 A 空间上下文操作 → 中性 404（两动作同形）
        for call in (
            lambda: chat_module.chat_compact_session(
                "workbench-bot1", None,
                space_id=comp_a["space_id"], context=ctx("alice")),
            lambda: chat_module.chat_undo_last_turn(
                "workbench-bot1",
                space_id=comp_a["space_id"], context=ctx("alice")),
            # 不存在的 Space 同样 404，不可探测
            lambda: chat_module.chat_undo_last_turn(
                "workbench-bot1",
                space_id="space-ghost", context=ctx("alice")),
        ):
            with pytest.raises(HTTPException) as exc:
                call()
            assert exc.value.status_code == 404
        assert routes.message_count("jarvis-alice-workbench-bot1") == 6
    finally:
        _reset_company_space_store()
