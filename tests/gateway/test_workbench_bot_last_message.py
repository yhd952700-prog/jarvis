"""工作台 Bot 列表末条消息预览专属测试（操作台阶段 ①）。

GET /v1/workbench/bots 每行带 last_message：调用者本人与该 Bot 的最后一条
消息（会话键 jarvis-{principal}-workbench-{bot_id}，与聊天口径一致）。
覆盖：无历史为 None；最近一条为准；超长截断；别人的历史不串进来。

全部用独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.ai.conversation_store import ConversationStore
from src.workbench.store import _reset_workbench_store

PASSWORD = "bot-preview-test-password"


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "workbench-preview-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(base / "workbench.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
        "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)

    import src.ai.conversation_store as conv_module
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    # 会话库是进程内单例：丢掉旧实例，让本次请求按当前临时路径重建。
    monkeypatch.setattr(conv_module, "_conversation_store", None)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()
    monkeypatch.setattr(conv_module, "_conversation_store", None)


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _login(client: TestClient, principal: str) -> dict[str, str]:
    response = client.post(
        "/v1/auth/login", json={"principal": principal, "secret": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _register_root(client: TestClient, principal: str = "boss") -> dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return _login(client, principal)


def _create_bot(client, headers, name="预览 Bot"):
    created = client.post(
        "/v1/workbench/bots", json={"name": name}, headers=headers
    )
    assert created.status_code == 201, created.text
    return created.json()["bot"]


def _list_bots(client, headers):
    listed = client.get("/v1/workbench/bots", headers=headers)
    assert listed.status_code == 200, listed.text
    return {b["id"]: b for b in listed.json()["bots"]}


def test_no_history_last_message_is_none(client, env):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    assert _list_bots(client, headers)[bot["id"]]["last_message"] is None


def test_last_message_is_latest_turn(client, env):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    store = ConversationStore(env["CONVERSATION_DB_PATH"])
    key = f"jarvis-boss-workbench-{bot['id']}"
    store.append_turn(key, 1, "你好", "你好，我是预览 Bot。")
    store.append_turn(key, 2, "帮我记一下", "已记下。")
    preview = _list_bots(client, headers)[bot["id"]]["last_message"]
    assert preview is not None
    assert preview["role"] == "assistant"
    assert preview["text"] == "已记下。"
    assert preview["truncated"] is False
    assert preview["created_at"] > 0


def test_long_last_message_truncated(client, env):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    store = ConversationStore(env["CONVERSATION_DB_PATH"])
    key = f"jarvis-boss-workbench-{bot['id']}"
    long_text = "长消息" * 100
    store.append_turn(key, 1, "说一段长的", long_text)
    preview = _list_bots(client, headers)[bot["id"]]["last_message"]
    assert preview is not None
    assert preview["truncated"] is True
    assert len(preview["text"]) == 200


def test_other_principal_history_does_not_leak(client, env):
    headers = _register_root(client)
    bot = _create_bot(client, headers)
    store = ConversationStore(env["CONVERSATION_DB_PATH"])
    # 另一个主体的同 Bot 会话：键里主体不同，调用者看不到。
    store.append_turn(f"jarvis-member-workbench-{bot['id']}", 1, "hi", "hello")
    assert _list_bots(client, headers)[bot["id"]]["last_message"] is None
