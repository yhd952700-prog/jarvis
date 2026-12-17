"""Wave 2 P1-9：后端系统设置聚合端点（第三层系统管理）。

验收：一次调用返回模型 Key、日志、用量、账号四项齐全；Key 值绝不明文
回显（只回是否已配/状态）；端点只供管理页调用（挂在 _require_settings_owner
下，与日志设置路由同一口径）。
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.gateway.main import get_app

    with TestClient(get_app()) as app_client:
        yield app_client


def _flatten(value):
    """递归收集全部字符串，供“无 Key 明文”断言。"""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out = []
        for item in value.values():
            out.extend(_flatten(item))
        return out
    if isinstance(value, list):
        out = []
        for item in value:
            out.extend(_flatten(item))
        return out
    return []


def test_system_settings_returns_all_four_sections(client, auth_headers):
    resp = client.get("/v1/system/settings", headers=auth_headers)
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    for section in ("models", "logs", "usage", "account"):
        assert section in payload, payload
        assert "error" not in payload[section], f"{section} failed: {payload[section]}"
    assert payload["ok"] is True
    # models：列表 + 每个模型带 Key 状态（是否已配），无 Key 值。
    assert isinstance(payload["models"]["models"], list)
    assert "count" in payload["models"]
    assert "default_id" in payload["models"]
    # logs：保留与用量字段。
    assert "retention_days" in payload["logs"]
    # usage：用量摘要字段。
    assert isinstance(payload["usage"], dict)
    # account：当前账号。
    assert payload["account"]["principal"] == "test-human"
    assert "is_root" in payload["account"]
    assert "subtree_size" in payload["account"]


def test_system_settings_never_echoes_key_material(client, auth_headers, monkeypatch):
    """Key 状态只给状态：响应里不得出现任何 Key 值/片段。"""
    # 先配一个带假 Key 的模型（写进隔离的模型配置库）。
    from src.ai.model_config import get_model_config_store

    store = get_model_config_store()
    created = store.create(
        {
            "name": "deepseek-flash-test",
            "provider": "deepseek",
            "model": "deepseek-flash",
            "api_key": "sk-FAKE-KEY-DO-NOT-USE-1234567890",
        },
        actor="test-human",
        owner_principal="test-human",
    )
    model_id = created["id"]
    resp = client.get("/v1/system/settings", headers=auth_headers)
    assert resp.status_code == 200, resp.text
    body = resp.text
    assert "sk-FAKE-KEY-DO-NOT-USE-1234567890" not in body
    assert "FAKE-KEY" not in body
    assert "1234567890" not in body
    payload = resp.json()
    entries = payload["models"]["models"]
    mine = [m for m in entries if m["id"] == model_id]
    assert len(mine) == 1, entries
    assert mine[0]["configured"] is True
    assert mine[0]["provider"] == "deepseek"


def test_system_settings_requires_auth(client):
    resp = client.get("/v1/system/settings")
    assert resp.status_code in (401, 403), resp.text
