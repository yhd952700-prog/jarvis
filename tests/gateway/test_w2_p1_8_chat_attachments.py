"""Wave 2 P1-8：后端聊天附件上传。

验收：上传图片后消息带附件，刷新后可重新打开。
复用 POST /v1/files/upload 的校验与原子改名；附件挂到聊天消息上
持久化（P0-2 的 attachments 列）；刷新后经 GET /v1/files/download
可重新打开，字节一致。另覆盖校验：.. 逃逸 → 400，不存在的文件 → 404。
"""

from __future__ import annotations

import base64

import pytest
from fastapi.testclient import TestClient

from src.ai import jarvis as lh_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider
from src.gateway import chat as chat_module

# 1x1 透明 PNG。
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


class _YieldingProvider(MockProvider):
    def __init__(self, tokens=("ok",)):
        super().__init__(name="test", model="mock-model")
        self._tokens = list(tokens)

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        for tok in self._tokens:
            yield tok

    def chat(self, messages, **kwargs):
        return "".join(self._tokens)


@pytest.fixture
def http_env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "workspace"))
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    assistant = JarvisAssistant(
        name="jarvis-test-human-s-p18",
        profile_principal="user-test-human",
        audit_principal="test-human",
        provider=_YieldingProvider(),
    )
    monkeypatch.setattr(
        chat_module, "get_assistant", lambda *a, **k: assistant
    )
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, conv
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._dedup_entries.clear()


def _upload(client, headers, filename="pic.png", content=PNG_1X1):
    # account=test-human：显式写进自己的账号空间（accounts/test-human/），
    # 与聊天附件校验的归属口径一致；不传时测试 JWT 被当作根、文件会落
    # 公共区，而聊天校验在无身份树环境下认不出根而 404。
    resp = client.post(
        "/v1/files/upload",
        files={"file": (filename, content, "image/png")},
        data={"account": "test-human"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _stream_chat(client, headers, message, session_id, attachments=None):
    body = {"message": message, "session_id": session_id, "use_knowledge": False}
    if attachments is not None:
        body["attachments"] = attachments
    with client.stream(
        "POST", "/v1/chat/stream", json=body, headers=headers
    ) as resp:
        assert resp.status_code == 200, resp.text
        list(resp.iter_lines())


def test_upload_then_chat_then_reopen(http_env, auth_headers):
    """上传图片 → 消息带附件 → 刷新后 history 有附件 → 可重新下载打开。"""
    client, conv = http_env
    uploaded = _upload(client, auth_headers)
    logical_path = uploaded["path"]
    assert uploaded["size"] == len(PNG_1X1)
    _stream_chat(
        client,
        auth_headers,
        "看这张图",
        "s-p18",
        attachments=[
            {"path": logical_path, "name": "pic.png", "size": len(PNG_1X1)}
        ],
    )
    hist = client.get(
        "/v1/chat/history", params={"session_id": "s-p18"}, headers=auth_headers
    )
    assert hist.status_code == 200, hist.text
    payload = hist.json()
    assert payload["count"] == 2, payload
    user_msg = payload["history"][0]
    assert user_msg["role"] == "user"
    assert user_msg["content"] == "看这张图"
    attachments = user_msg.get("attachments") or []
    assert len(attachments) == 1, user_msg
    assert attachments[0]["path"] == logical_path
    assert attachments[0]["name"] == "pic.png"
    assert attachments[0]["size"] == len(PNG_1X1)
    # 刷新后可重新打开：字节一致。
    downloaded = client.get(
        "/v1/files/download",
        params={"path": logical_path},
        headers=auth_headers,
    )
    assert downloaded.status_code == 200, downloaded.text
    assert downloaded.content == PNG_1X1
    # 库行与 history 一致。
    rows = conv.load_turns("jarvis-test-human-s-p18")
    assert len(rows) == 2
    assert rows[0]["attachments"] == attachments


def test_attachment_validation(http_env, auth_headers):
    """.. 逃逸 → 422（pydantic 校验）；不存在的文件 → 404；超 10 个附件 → 422。"""
    client, _ = http_env
    uploaded = _upload(client, auth_headers)
    logical_path = uploaded["path"]
    body = {
        "message": "escape",
        "session_id": "s-p18",
        "use_knowledge": False,
        "attachments": [{"path": "../secret.txt"}],
    }
    resp = client.post("/v1/chat/stream", json=body, headers=auth_headers)
    assert resp.status_code == 422, resp.text
    body["message"] = "missing"
    body["attachments"] = [{"path": "accounts/test-human/nope.png"}]
    resp = client.post("/v1/chat/stream", json=body, headers=auth_headers)
    assert resp.status_code == 404, resp.text
    body["message"] = "too many"
    body["attachments"] = [{"path": logical_path} for _ in range(11)]
    resp = client.post("/v1/chat/stream", json=body, headers=auth_headers)
    assert resp.status_code == 422, resp.text
