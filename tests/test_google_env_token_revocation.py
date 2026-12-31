"""E11 修复 3 回归：环境变量 token 撤销后失效（撤销即断开）。

审计（2026-12-10）：JARVIS_GOOGLE_ACCESS_TOKEN 后备路径在撤销后仍可
调用；撤销只删本地凭据副本，不调服务商侧吊销接口，用户会误以为已
断开。本修复不改服务商侧（Google revoke 端点调用属 Wave 5 范畴），
而是让撤销在本产品内真实生效：连接中心 revoke 置持久标志
env_fallback_revoked，_require_token 取 env 值前查该标志，被撤销即
抛未接通；重新 OAuth 连接清标志后恢复。

断言（全部 fake transport / fake exchange，不碰真网、不含真实 token）：
* 未撤销时 env 后备可用（基线）；
* 撤销 gmail 后 env 后备失效：GmailClient 构造即抛 GoogleWorkspaceNotConfiguredError，
  is_google_configured 与 google_status 同步显示未接通；
* 撤销后日历同路径失效（Calendar 与 Gmail 共用同一 Google token）；
* 重新 OAuth 连接后标志清零、中心 token 恢复可用；
* refresh 失败置 invalid 时不杀 env 后备（过期不等于撤销）；
* 显式传入的 token 不受撤销影响（调用方当次持有，不属持久后备路径）；
* 无 env_fallback_revoked 列的老中心库打开后自动补列。
"""

from __future__ import annotations

import json
import sqlite3
import time

import httpx
import pytest

from src.integrations.connection_center import (
    ConnectionCenter,
    InMemoryCredentialVault,
    TokenRefreshError,
)
from src.integrations.google_workspace import (
    GmailClient,
    GoogleCalendarClient,
    GoogleWorkspaceNotConfiguredError,
    google_status,
    is_google_configured,
)


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault()
    )


def _connect_gmail(center, monkeypatch, expires_in=3600):
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-secret")
    start = center.begin_oauth("gmail", redirect_uri="http://127.0.0.1/cb")
    return center.handle_oauth_callback(
        "gmail",
        code="stub-code",
        state=start["state"],
        token_exchange=lambda p: {
            "access_token": "gmail-access-1",
            "refresh_token": "gmail-refresh-1",
            "expires_in": expires_in,
            "scope": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send",
        },
    )


def _gmail_handler(expected_bearer):
    def handler(request):
        assert request.headers.get("authorization") == f"Bearer {expected_bearer}"
        return httpx.Response(200, json={"messages": [{"id": "m1"}]})

    return handler


def _calendar_handler(expected_bearer):
    def handler(request):
        assert request.headers.get("authorization") == f"Bearer {expected_bearer}"
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "e1",
                        "summary": "T",
                        "start": {"dateTime": "2026-12-10T10:00:00"},
                        "end": {"dateTime": "2026-12-10T11:00:00"},
                    }
                ]
            },
        )

    return handler


def test_env_fallback_works_when_never_revoked(center, monkeypatch):
    """基线：从未撤销时 env 后备可用，状态面显示已接通。"""
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    client = GmailClient(
        transport=httpx.MockTransport(_gmail_handler("env-token")),
        center=center,
    )
    assert client.list_messages() == [{"id": "m1"}]
    assert is_google_configured(center=center) is True


def test_revoke_kills_env_fallback(center, monkeypatch):
    """核心：撤销 gmail 后 env token 调用被拒（设 env → 撤销 → 再调用 → 被拒）。"""
    _connect_gmail(center, monkeypatch)
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    assert center.is_env_fallback_revoked("gmail") is False

    revoked = center.revoke("gmail", actor="owner")
    assert revoked["status"] == "invalid"
    assert center.is_env_fallback_revoked("gmail") is True

    with pytest.raises(GoogleWorkspaceNotConfiguredError, match="已撤销"):
        GmailClient(center=center)
    assert is_google_configured(center=center) is False
    assert google_status(center=center)["configured"] is False


def test_revoke_kills_calendar_env_fallback(center, monkeypatch):
    """日历与 Gmail 共用同一 Google token：撤销 gmail 后日历 env 路径同失效。"""
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    before = GoogleCalendarClient(
        transport=httpx.MockTransport(_calendar_handler("env-token")),
        center=center,
    )
    assert [e["id"] for e in before.list_events()] == ["e1"]

    center.revoke("gmail", actor="owner")
    with pytest.raises(GoogleWorkspaceNotConfiguredError, match="已撤销"):
        GoogleCalendarClient(center=center)


def test_reconnect_clears_env_revocation(center, monkeypatch):
    """重新 OAuth 连接清标志：撤销 → 重连 → 中心 token 恢复可用。"""
    _connect_gmail(center, monkeypatch)
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    center.revoke("gmail", actor="owner")
    assert center.is_env_fallback_revoked("gmail") is True

    _connect_gmail(center, monkeypatch)
    assert center.is_env_fallback_revoked("gmail") is False
    client = GmailClient(
        transport=httpx.MockTransport(_gmail_handler("gmail-access-1")),
        center=center,
    )
    assert client.list_messages() == [{"id": "m1"}]


def test_refresh_failure_does_not_kill_env_fallback(center, monkeypatch):
    """过期不等于撤销：refresh 失败置 invalid，但 env 后备仍可用。"""
    _connect_gmail(center, monkeypatch)
    stored = json.loads(center.vault.get("connctr/gmail"))
    stored["expires_at"] = time.time() - 10
    center.vault.set("connctr/gmail", json.dumps(stored))
    monkeypatch.setattr(
        ConnectionCenter,
        "_default_token_exchange",
        staticmethod(lambda url, payload: (_ for _ in ()).throw(RuntimeError("exchange down"))),
    )
    with pytest.raises(TokenRefreshError):
        center.valid_access_token("gmail")
    assert center.get("gmail")["status"] == "invalid"
    assert center.is_env_fallback_revoked("gmail") is False

    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    client = GmailClient(
        transport=httpx.MockTransport(_gmail_handler("env-token")),
        center=center,
    )
    assert client.list_messages() == [{"id": "m1"}]


def test_explicit_token_unaffected_by_revoke(center, monkeypatch):
    """显式传入的 token 不受撤销影响（调用方当次持有，不属持久后备路径）。"""
    _connect_gmail(center, monkeypatch)
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    center.revoke("gmail", actor="owner")
    client = GmailClient(
        token="explicit-token",
        transport=httpx.MockTransport(_gmail_handler("explicit-token")),
        center=center,
    )
    assert client.list_messages() == [{"id": "m1"}]


def test_old_center_db_migrates(tmp_path):
    """无 env_fallback_revoked 列的老中心库打开后自动补列，撤销可用。"""
    db_path = str(tmp_path / "old-cc.db")
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE connections (
          service_id TEXT PRIMARY KEY,
          status TEXT NOT NULL DEFAULT 'not_connected',
          scopes TEXT NOT NULL DEFAULT '[]',
          credential_ref TEXT,
          visible_bots TEXT NOT NULL DEFAULT '[]',
          connected_at REAL,
          last_used REAL,
          display_name TEXT NOT NULL DEFAULT '',
          auth_method TEXT NOT NULL DEFAULT '',
          updated_at REAL NOT NULL
        );
        CREATE TABLE connection_audit (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          service_id TEXT NOT NULL, action TEXT NOT NULL,
          actor TEXT NOT NULL DEFAULT '', detail TEXT NOT NULL DEFAULT '', at REAL NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()

    cc = ConnectionCenter(
        path=db_path, vault=InMemoryCredentialVault()
    )
    columns = {
        row[1]
        for row in sqlite3.connect(db_path)
        .execute("PRAGMA table_info(connections)")
        .fetchall()
    }
    assert "env_fallback_revoked" in columns
    assert cc.is_env_fallback_revoked("gmail") is False
    cc.revoke("gmail", actor="owner")
    assert cc.is_env_fallback_revoked("gmail") is True
