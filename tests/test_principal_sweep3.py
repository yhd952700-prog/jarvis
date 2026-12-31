"""Principal 归一扫查第三批: conversation 键面异拼写必须同一主体.

第二批 (b5d13539a) 登记残留: conversation_store 会话键内嵌 owner 未动.
``human:alice`` / `` alice `` 与 ``alice`` 在会话面分裂: 进程内复合键两份
实例、持久键 jarvis-human:alice-* 与 jarvis-alice-* 两份历史、owner 列
影子值致列表/搜索/删除互不可见、共享话题 owner 影子致可见性误判.
"""
from src.ai.conversation_store import (
    ConversationStore, agent_id_from_session_key)
from src.gateway import chat as chat_module


def test_chat_session_and_history_keys_canonical():
    assert chat_module._session_key(" human:alice ", "s1") == \
        chat_module._session_key("alice", "s1")
    candidates = chat_module._history_principal_candidates(
        " human:alice ", "s1")
    assert candidates[0] == "jarvis-alice-s1"
    # 存量影子键仍可达 (择优沿用, 不丢上下文), 且不冒充他人
    assert "jarvis-human:alice-s1" in candidates
    assert chat_module._history_principal_candidates("human:bob", "s1")[0] \
        == "jarvis-bob-s1"


def test_store_owner_and_key_canonical(tmp_path):
    store = ConversationStore(str(tmp_path / "conv.db"))
    store.append("jarvis-alice-s1", 1, "user", "hello budget",
                 owner_principal=" human:alice ")
    row = store.get_chat_session("s1", "human:alice")
    assert row is not None
    assert row["session_id"] == "jarvis-alice-s1"
    assert row["owner_principal"] == "alice"
    assert row["bare_session_id"] == "s1"
    assert [r["session_id"] for r in
            store.list_chat_sessions(owner_principal=" human:alice ")] == \
        ["jarvis-alice-s1"]
    assert store.list_session_ids(" human:alice ", ["human:alice"]) == ["s1"]
    assert store.list_session_ids("human:bob", ["alice", "bob"]) == []
    hits = store.search(" human:alice ", "budget",
                        known_principals=["human:alice"])
    assert hits["total"] == 1
    assert hits["results"][0]["session_id"] == "s1"
    assert store.search("human:bob", "budget",
                        known_principals=["alice", "bob"])["total"] == 0


def test_store_shadow_key_visible_to_canonical(tmp_path):
    # 存量影子键行: 规范主体列表/搜索/agent 解析仍认领, 他人不认领
    store = ConversationStore(str(tmp_path / "conv.db"))
    store.append("jarvis-human:alice-workbench-bot-1", 1, "user",
                 "shadow budget", owner_principal="human:alice")
    assert store.list_session_ids("alice", ["alice", "bob"]) == \
        ["workbench-bot-1"]
    assert store.list_session_ids("bob", ["alice", "bob"],
                                  allow_legacy=True) == []
    hits = store.search("alice", "budget", known_principals=["alice"])
    assert hits["total"] == 1
    assert hits["results"][0]["session_id"] == "workbench-bot-1"
    assert agent_id_from_session_key(
        "jarvis-human:alice-workbench-bot-1", "alice") == "bot-1"
    assert agent_id_from_session_key(
        "jarvis-alice-workbench-bot-1", " human:alice ") == "bot-1"
    rows = store.list_chat_sessions(owner_principal="alice")
    assert [r["owner_principal"] for r in rows] == ["alice"]
    assert rows[0]["bare_session_id"] == "workbench-bot-1"


def test_register_and_delete_owner_canonical(tmp_path):
    store = ConversationStore(str(tmp_path / "conv.db"))
    row = store.register_chat_session("s9", " human:alice ")
    assert row["session_id"] == "jarvis-alice-s9"
    assert row["owner_principal"] == "alice"
    assert store.delete_chat_sessions_for_owner("human:alice") == 1
    row = store.register_chat_session("workbench-bot-2", "alice")
    assert store.delete_chat_sessions_for_agent(
        "bot-2", owner_principal=" human:alice ") == 1


def test_shared_thread_owner_canonical(tmp_path):
    store = ConversationStore(str(tmp_path / "conv.db"))
    created = store.create_shared_thread("topic", ["bot-1"],
                                         owner=" human:alice ")
    assert created["owner"] == "alice"
    assert [t["thread_id"] for t in
            store.list_shared_threads(principals=["human:alice"])] == \
        [created["thread_id"]]
    assert store.list_shared_threads(principals=["bob"]) == []
    assert store.get_shared_thread(
        created["thread_id"], principals=[" human:alice "]) is not None
