"""B3（产品升级审计 2026-12-25）：创建员工传未知字段不得静默吞掉。

根因：BotCreateRequest 未设 extra=forbid，Pydantic 默认忽略未知键。
外部/脚本调用方传 role/identity 以为身份生效，实际拿到 201 假成功、
job 落「通用助手」。身份唯一真源是
advanced_config.identity.collaboration_role；未知键一律 422 明示，
与 BotCreationDraftPatchRequest 的 extra=forbid 先例一致。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.gateway.workbench import BotCreateRequest
from src.workbench.store import WorkbenchStore


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def http_env(monkeypatch, store):
    monkeypatch.setattr("src.gateway.workbench.get_workbench_store", lambda: store)
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store


def test_model_rejects_unknown_role_field():
    with pytest.raises(ValidationError):
        BotCreateRequest(name="小王", role="chief")


def test_model_rejects_unknown_identity_field():
    with pytest.raises(ValidationError):
        BotCreateRequest(name="小王", identity="chief")


def test_model_still_accepts_known_fields():
    body = BotCreateRequest(
        name="小王",
        job="销售",
        advanced_config={"identity": {"collaboration_role": "member"}},
    )
    assert body.name == "小王"
    assert body.advanced_config["identity"]["collaboration_role"] == "member"


def test_api_unknown_field_is_422_not_silent_201(http_env, auth_headers):
    client, store = http_env
    resp = client.post(
        "/v1/workbench/bots",
        json={"name": "小王", "role": "chief"},
        headers=auth_headers,
    )
    assert resp.status_code == 422, resp.text
    # 不得半落库：被拒的创建不留员工行。
    assert store.list_bots() == [] or all(
        b.get("name") != "小王" for b in store.list_bots()
    )


def test_api_known_fields_still_create(http_env, auth_headers):
    client, _ = http_env
    resp = client.post(
        "/v1/workbench/bots",
        json={"name": "小王", "job": "销售"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["bot"]["job"] == "销售"
