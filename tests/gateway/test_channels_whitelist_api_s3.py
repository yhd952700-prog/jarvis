"""S3-2 渠道白名单网关管理面测试（离线 fake viewer，不走真实登录）。

端点挂在既有渠道路由上：整组路由在 main.py 里已挂 _require_human，
端点内再过 _require_root（只有机主能管白名单）。这里用假 GoalViewer
分别冒充 root 与非 root，验鉴权口径与增删行为。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.ai_management import GoalViewer
from src.gateway.channels import build_router

_ENV_KEYS = (
    "LIUHAO_TELEGRAM_BOT_TOKEN",
    "LIUHAO_TELEGRAM_OWNER_CHAT_ID",
    "LIUHAO_CHANNELS_FILE",
    "LIUHAO_CHANNELS_WHITELIST_FILE",
)


def _client(viewer):
    app = FastAPI()
    app.include_router(build_router(lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("LIUHAO_CHANNELS_FILE", str(tmp_path / "channels.json"))
    monkeypatch.setenv(
        "LIUHAO_CHANNELS_WHITELIST_FILE", str(tmp_path / "whitelist.json")
    )
    monkeypatch.setenv("LIUHAO_TELEGRAM_BOT_TOKEN", "fake-bot-token")


def test_whitelist_api_requires_root():
    member = GoalViewer(principal="member-1", subtree=("member-1",), is_root=False)
    client = _client(member)
    assert client.get("/v1/channels/telegram/whitelist").status_code == 403
    assert client.post(
        "/v1/channels/telegram/whitelist", json={"sender_id": "777"}
    ).status_code == 403


def test_whitelist_api_add_query_remove_roundtrip():
    root = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    client = _client(root)

    r = client.get("/v1/channels/telegram/whitelist")
    assert r.status_code == 200
    assert r.json()["count"] == 0

    r = client.post("/v1/channels/telegram/whitelist", json={"sender_id": "777"})
    assert r.status_code == 200
    assert r.json()["effective"] == ["777"]

    r = client.get("/v1/channels/telegram/whitelist")
    assert r.json()["stored"] == ["777"]
    assert r.json()["count"] == 1

    r = client.post(
        "/v1/channels/telegram/whitelist/remove", json={"sender_id": "777"}
    )
    assert r.status_code == 200
    assert r.json()["effective"] == []

    # 未接线渠道没有白名单可管
    assert client.get("/v1/channels/wechat/whitelist").status_code == 409
    # 空成员 400
    assert client.post(
        "/v1/channels/telegram/whitelist", json={"sender_id": " "}
    ).status_code == 400
