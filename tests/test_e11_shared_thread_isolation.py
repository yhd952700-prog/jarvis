"""E11 修复 2 回归：共享话题归属隔离（HTTP 级 + 老库迁移）。

审计（2026-12-10）：shared_threads / shared_thread_messages 整表无
owner 列，list_shared_threads 无过滤返回全表，建/列/读/发消息/交接
四端点只鉴权不鉴归属——任一已登录成员可列出并全文读取他人共享话题。
主线裁定（E11 审计 + 2026-12-09 最终决定）推翻 C 线 E17 的旧口径
（“共享话题按设计就是团队共享”，见 FULLMARKS-w4-platform-NOTES
§0/§3）：共享话题必须按 owner/subtree 过滤。

本文件断言新口径（真实 FastAPI 应用 + 真实 JWT，双账号）：
* 成员 A 建话题并发言后，成员 B 列/读/发消息/交接均被拒，且与
  “不存在”同形（404，响应结构一致）；
* 本人、根账号（subtree 全覆盖）正常读写；子账号的话题对父账号可见；
* 老库迁移：无 owner 列的旧库 + 老话题行打开后自动回填
  ``__unassigned__``，仅根可见，成员不可见。
"""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.ai.conversation_store import ConversationStore
from src.gateway import shared_threads as shared_threads_module
from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token

SECRET = "Alice 的共享话题秘密：报价底价 7.19"


def _headers(subject: str) -> dict:
    token, _payload = create_access_token(
        subject,
        roles=["admin"],
        ttl=600,
        metadata={"kind": "human", "scope": "L0"},
    )
    return {"Authorization": f"Bearer {token}"}


def _make_tree() -> None:
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("boss")
    for member in ("alice", "bob"):
        manager.create_member_account(
            actor="boss", principal=member, role="operator"
        )
    manager.create_member_account(
        actor="alice", principal="alice_jr", role="operator"
    )


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ENV", "development")
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv(
        "JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json")
    )
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _make_tree()
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(
        shared_threads_module, "get_conversation_store", lambda: store
    )
    app = get_app()
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client, store
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _create(client, subject, title="话题", bots=("BotA", "BotB")):
    resp = client.post(
        "/v1/threads/shared",
        json={"title": title, "bot_names": list(bots)},
        headers=_headers(subject),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["thread"]


def _assert_same_404_shape(resp, missing_resp):
    """不存在与不可见同形：同为 404、同一响应结构（detail 只差话题 id 本身）。"""
    assert resp.status_code == 404, resp.text
    assert missing_resp.status_code == 404, missing_resp.text
    assert set(resp.json().keys()) == set(missing_resp.json().keys())
    assert resp.json()["detail"].startswith("找不到共享话题")
    assert missing_resp.json()["detail"].startswith("找不到共享话题")


def test_member_cannot_list_read_message_or_handoff_other_thread(client):
    test_client, _store = client
    thread = _create(test_client, "alice", title="Alice 的话题")
    tid = thread["thread_id"]
    assert thread["owner"] == "alice"
    posted = test_client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotA", "text": SECRET},
        headers=_headers("alice"),
    )
    assert posted.status_code == 201, posted.text

    # 列：bob 的列表里没有 alice 的话题。
    listed = test_client.get("/v1/threads/shared", headers=_headers("bob"))
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 0
    assert listed.json()["threads"] == []

    # 读/发消息/交接：均 404，且与“不存在”同形。
    missing = test_client.get(
        "/v1/threads/shared/shared-nope", headers=_headers("bob")
    )
    _assert_same_404_shape(
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("bob")),
        missing,
    )
    _assert_same_404_shape(
        test_client.post(
            f"/v1/threads/{tid}/message",
            json={"bot_name": "BotA", "text": "bob 冒充发言"},
            headers=_headers("bob"),
        ),
        missing,
    )
    _assert_same_404_shape(
        test_client.post(
            f"/v1/threads/{tid}/handoff",
            json={"to_bot": "BotB"},
            headers=_headers("bob"),
        ),
        missing,
    )
    # bob 的冒充发言没有落库：alice 读回仍只有自己的一条。
    got = test_client.get(
        f"/v1/threads/shared/{tid}", headers=_headers("alice")
    )
    assert got.status_code == 200, got.text
    assert [m["content"] for m in got.json()["thread"]["messages"]] == [SECRET]


def test_owner_root_and_parent_can_read(client):
    test_client, _store = client
    thread = _create(test_client, "alice_jr", title="子账号的话题")
    tid = thread["thread_id"]
    # 本人可读。
    assert (
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("alice_jr")).status_code
        == 200
    )
    # 父账号（alice，subtree 含 alice_jr）可读；平级成员 bob 不可读。
    assert (
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("alice")).status_code
        == 200
    )
    assert (
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("bob")).status_code
        == 404
    )
    # 根账号可列出并读到成员话题。
    listed = test_client.get("/v1/threads/shared", headers=_headers("boss"))
    assert listed.status_code == 200, listed.text
    assert {t["thread_id"] for t in listed.json()["threads"]} == {tid}
    assert (
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("boss")).status_code
        == 200
    )


def test_legacy_unassigned_thread_root_only(client):
    test_client, store = client
    # 老话题：store 直建、不传 owner → 落 __unassigned__ 隔离区。
    legacy = store.create_shared_thread("老话题", ["BotA"])
    assert legacy["owner"] == "__unassigned__"
    tid = legacy["thread_id"]
    for subject in ("alice", "bob"):
        listed = test_client.get(
            "/v1/threads/shared", headers=_headers(subject)
        )
        assert listed.status_code == 200, listed.text
        assert tid not in {t["thread_id"] for t in listed.json()["threads"]}
        assert (
            test_client.get(
                f"/v1/threads/shared/{tid}", headers=_headers(subject)
            ).status_code
            == 404
        )
    listed = test_client.get("/v1/threads/shared", headers=_headers("boss"))
    assert tid in {t["thread_id"] for t in listed.json()["threads"]}
    assert (
        test_client.get(f"/v1/threads/shared/{tid}", headers=_headers("boss")).status_code
        == 200
    )


def test_legacy_db_without_owner_column_migrates(tmp_path):
    """无 owner 列的旧库打开后自动补列，老行回填 __unassigned__。"""
    db_path = str(tmp_path / "old-conv.db")
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE shared_threads (
            thread_id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT '',
            participants TEXT NOT NULL DEFAULT '[]',
            active_bot TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL DEFAULT (strftime('%s', 'now')),
            updated_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
        );
        CREATE TABLE shared_thread_messages (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT NOT NULL,
            bot_name TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'message',
            content TEXT NOT NULL,
            created_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
        );
        INSERT INTO shared_threads (thread_id, title, participants, active_bot)
        VALUES ('shared-legacy01', '旧话题', '["BotA"]', 'BotA');
        """
    )
    conn.commit()
    conn.close()

    store = ConversationStore(db_path=db_path)
    columns = {
        row[1]
        for row in sqlite3.connect(db_path)
        .execute("PRAGMA table_info(shared_threads)")
        .fetchall()
    }
    assert "owner" in columns
    view = store.get_shared_thread(
        "shared-legacy01", ["boss"], include_unassigned=True
    )
    assert view["owner"] == "__unassigned__"
    # 成员不可见（与不存在同错）。
    with pytest.raises(Exception, match="找不到共享话题"):
        store.get_shared_thread("shared-legacy01", ["alice"])
    assert store.list_shared_threads(["alice"]) == []
    assert [
        t["thread_id"]
        for t in store.list_shared_threads(["boss"], include_unassigned=True)
    ] == ["shared-legacy01"]
