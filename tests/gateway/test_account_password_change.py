"""已删账号路由的 404 契约（遗留清理批2）。

原文件测登录/建成员/删账号三条 HTTP 路由在审计写入失败时的可见性
（audit_written=false + 警告）。三条路由（POST /v1/auth/login、
POST /v1/accounts、PATCH /v1/accounts/{principal}/status）已随
注册/登录/多用户面删除，审计提示行为随之退役；这里只钉住路由不存在。
夹具造号/拿令牌走 tests.auth_fixture（身份内核直建）。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.auth_fixture import auth_headers


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "account-password-change-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    yield values
    monkeypatch.setattr(identity_module, "_global_manager", None)


@pytest.fixture()
def client(env) -> TestClient:
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def test_deleted_account_routes_are_404(client):
    root = auth_headers("root1", "password123")
    assert client.post(
        "/v1/auth/login",
        json={"principal": "root1", "secret": "password123"},
    ).status_code == 404
    assert client.post(
        "/v1/accounts", json={"principal": "child2"}, headers=root
    ).status_code == 404
    assert client.patch(
        "/v1/accounts/child1/status", json={"status": "deleted"}, headers=root
    ).status_code == 404
