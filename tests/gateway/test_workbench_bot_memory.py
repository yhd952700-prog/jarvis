"""工作台 Bot 记忆落点专属测试（操作台阶段，缺口 6 最小落点）。

Bot 没有独立记忆分区，复用账号记忆表（source='bot'、标签 bot:<bot_id>），
归属仍是 Bot 所属账号。覆盖：

1. 助手层：record/list/delete_bot_entry 按 owner + Bot id 精确取，
   错 Bot/错账号删不到；
2. 网关层：建 Bot 带 brief → 简报进记忆（标签 brief）；GET/POST/DELETE
   /bots/{id}/memory；看不见的 Bot 一律 404。

全部用独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.gateway.account_memory import (
    BOT_SOURCE,
    bot_tag,
    delete_bot_entry,
    list_bot_entries,
    record_entry_for_owner,
)
from src.workbench.store import _reset_workbench_store
from tests.auth_fixture import activate_response, create_member_response, login_response, register_response

PASSWORD = "bot-memory-test-password"


@pytest.fixture
def memory_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3")
    )
    return tmp_path


# --------------------------------------------------------------------------- #
# 助手层
# --------------------------------------------------------------------------- #


def test_bot_entries_scoped_by_owner_and_bot_id(memory_db):
    first = record_entry_for_owner(
        "alice", "CEO 的职责", source=BOT_SOURCE, tags=[bot_tag("bot-ceo")]
    )
    record_entry_for_owner(
        "alice", "询盘 Bot 的职责", source=BOT_SOURCE, tags=[bot_tag("bot-lead")]
    )
    record_entry_for_owner(
        "bob", "别人 Bot 的职责", source=BOT_SOURCE, tags=[bot_tag("bot-ceo")]
    )
    # 同名 Bot、不同账号：互不可见。
    assert [e["id"] for e in list_bot_entries("alice", "bot-ceo")] == [first["id"]]
    assert len(list_bot_entries("alice", "bot-lead")) == 1
    assert list_bot_entries("bob", "bot-lead") == []
    # source 不是 bot 的同标签条目不算 Bot 记忆。
    record_entry_for_owner(
        "alice", "用户自己的话", source="user", tags=[bot_tag("bot-ceo")]
    )
    assert len(list_bot_entries("alice", "bot-ceo")) == 1


def test_delete_bot_entry_only_own_bot(memory_db):
    entry = record_entry_for_owner(
        "alice", "可删的记忆", source=BOT_SOURCE, tags=[bot_tag("bot-a")]
    )
    other = record_entry_for_owner(
        "alice", "别的 Bot 的记忆", source=BOT_SOURCE, tags=[bot_tag("bot-b")]
    )
    assert delete_bot_entry("alice", "bot-b", entry["id"]) is False
    assert delete_bot_entry("alice", "bot-a", "no-such-id") is False
    assert delete_bot_entry("alice", "bot-a", entry["id"]) is True
    assert list_bot_entries("alice", "bot-a") == []
    assert len(list_bot_entries("alice", "bot-b")) == 1
    assert delete_bot_entry("bob", "bot-b", other["id"]) is False


# --------------------------------------------------------------------------- #
# 网关层
# --------------------------------------------------------------------------- #


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "workbench-bot-memory-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(base / "workbench.db"),
        "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)

    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, principal: str) -> dict[str, str]:
    response = login_response(principal=principal, secret=PASSWORD)
    assert response.status_code == 200, response.text
    return _bearer(response.json()["access_token"])


def _register_root(client: TestClient, principal: str = "boss") -> dict[str, str]:
    response = register_response(principal=principal, password=PASSWORD)
    assert response.status_code == 200, response.text
    return _login(client, principal)


def _create_child(client: TestClient, headers: dict[str, str], principal: str):
    created = create_member_response(principal=principal)
    assert created.status_code == 200, created.text
    code = created.json()["activation_code"]
    activated = activate_response(principal=principal, code=code, password=PASSWORD)
    assert activated.status_code == 200, activated.text
    return _login(client, principal)


def _create_bot(client, headers, **payload):
    payload.setdefault("name", "记忆 Bot")
    created = client.post("/v1/workbench/bots", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    return created.json()["bot"]


def test_gateway_create_bot_with_brief_lands_in_memory(client):
    headers = _register_root(client)
    bot = _create_bot(
        client, headers, brief="你是 CEO Bot，负责统筹所有专科 Bot。"
    )
    listed = client.get(f"/v1/workbench/bots/{bot['id']}/memory", headers=headers)
    assert listed.status_code == 200, listed.text
    entries = listed.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["text"] == "你是 CEO Bot，负责统筹所有专科 Bot。"
    assert entries[0]["source"] == "bot"
    assert bot_tag(bot["id"]) in entries[0]["tags"]
    assert "brief" in entries[0]["tags"]


def test_gateway_create_bot_without_brief_has_empty_memory(client):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    listed = client.get(f"/v1/workbench/bots/{bot['id']}/memory", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["entries"] == []


def test_gateway_bot_memory_write_list_delete(client):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    written = client.post(
        f"/v1/workbench/bots/{bot['id']}/memory",
        json={"text": "每天早上 8 点提醒我看邮箱。"},
        headers=headers,
    )
    assert written.status_code == 201, written.text
    entry_id = written.json()["entry"]["id"]
    listed = client.get(f"/v1/workbench/bots/{bot['id']}/memory", headers=headers)
    assert listed.json()["count"] == 1
    deleted = client.delete(
        f"/v1/workbench/bots/{bot['id']}/memory/{entry_id}", headers=headers
    )
    assert deleted.status_code == 200, deleted.text
    listed = client.get(f"/v1/workbench/bots/{bot['id']}/memory", headers=headers)
    assert listed.json()["entries"] == []
    again = client.delete(
        f"/v1/workbench/bots/{bot['id']}/memory/{entry_id}", headers=headers
    )
    assert again.status_code == 404


def test_gateway_bot_memory_foreign_bot_404(client):
    root_headers = _register_root(client)
    child_headers = _create_child(client, root_headers, "member")
    root_bot = _create_bot(client, root_headers, name="根的 Bot")
    # 子账号看不见根账号的 Bot：记忆读写一律 404，不泄露存在性。
    foreign_get = client.get(
        f"/v1/workbench/bots/{root_bot['id']}/memory", headers=child_headers
    )
    assert foreign_get.status_code == 404
    foreign_write = client.post(
        f"/v1/workbench/bots/{root_bot['id']}/memory",
        json={"text": "写不进去"},
        headers=child_headers,
    )
    assert foreign_write.status_code == 404
    # 现行单人/成员契约：成员可建自己的 Bot，但这不放宽外国 Bot
    # 记忆隔离——上面对根 Bot 的读写仍须 404。
    created = client.post(
        "/v1/workbench/bots", json={"name": "子账号建 Bot"}, headers=child_headers
    )
    assert created.status_code == 201, created.text
    child_bot = created.json()["bot"]
    assert child_bot["name"] == "子账号建 Bot"
    assert child_bot["id"] != root_bot["id"]
    own_child = client.get(
        f"/v1/workbench/bots/{child_bot['id']}/memory", headers=child_headers
    )
    assert own_child.status_code == 200, own_child.text
    # 不存在的 Bot：读写都是 404。
    missing = client.get("/v1/workbench/bots/no-such-bot/memory", headers=root_headers)
    assert missing.status_code == 404
    bad_write = client.post(
        "/v1/workbench/bots/no-such-bot/memory",
        json={"text": "写不进去"},
        headers=root_headers,
    )
    assert bad_write.status_code == 404
    # 根账号读自己的 Bot 记忆正常。
    own = client.get(f"/v1/workbench/bots/{root_bot['id']}/memory", headers=root_headers)
    assert own.status_code == 200
