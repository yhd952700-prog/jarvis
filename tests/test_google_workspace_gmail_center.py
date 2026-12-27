"""GmailClient 经连接中心取 token：三路顺序 + 自动 refresh（fake transport / fake exchange，不碰真网）。"""
import json
import time

import httpx
import pytest

from src.integrations.connection_center import ConnectionCenter, InMemoryCredentialVault
from src.integrations.google_workspace import GmailClient, GoogleWorkspaceNotConfiguredError, google_status, is_google_configured


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())


def _connect_gmail(center, monkeypatch, expires_in=3600):
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-secret")
    start = center.begin_oauth("gmail", redirect_uri="http://127.0.0.1/cb")
    return center.handle_oauth_callback("gmail", code="stub-code", state=start["state"],
        token_exchange=lambda p: {"access_token": "gmail-access-1", "refresh_token": "gmail-refresh-1", "expires_in": expires_in, "scope": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send"})


def _handler(expected_bearer):
    def handler(request):
        assert request.headers.get("authorization") == f"Bearer {expected_bearer}"
        return httpx.Response(200, json={"messages": [{"id": "m1"}]})
    return handler


def test_explicit_token_wins_over_center_and_env(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    client = GmailClient(token="explicit-token", transport=httpx.MockTransport(_handler("explicit-token")), center=center)
    assert client.list_messages() == [{"id": "m1"}]


def test_center_token_beats_env(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    client = GmailClient(transport=httpx.MockTransport(_handler("gmail-access-1")), center=center)
    assert client.list_messages() == [{"id": "m1"}]


def test_env_fallback_when_no_center_connection(center, monkeypatch):
    monkeypatch.setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    client = GmailClient(transport=httpx.MockTransport(_handler("env-token")), center=center)
    assert client.list_messages() == [{"id": "m1"}]


def test_center_expired_token_refreshes_before_call(center, monkeypatch):
    _connect_gmail(center, monkeypatch)
    stored = json.loads(center.vault.get("connctr/gmail"))
    stored["expires_at"] = time.time() - 10
    center.vault.set("connctr/gmail", json.dumps(stored))
    monkeypatch.setattr(ConnectionCenter, "_default_token_exchange", staticmethod(lambda url, payload: {"access_token": "gmail-access-2", "expires_in": 3600}))
    client = GmailClient(transport=httpx.MockTransport(_handler("gmail-access-2")), center=center)
    assert client.list_messages() == [{"id": "m1"}]
    new_stored = json.loads(center.vault.get("connctr/gmail"))
    assert new_stored["refresh_token"] == "gmail-refresh-1"


def test_is_google_configured_via_center(center, monkeypatch):
    monkeypatch.delenv("JARVIS_GOOGLE_ACCESS_TOKEN", raising=False)
    assert is_google_configured(center=center) is False
    assert google_status(center=center)["configured"] is False
    _connect_gmail(center, monkeypatch)
    assert is_google_configured(center=center) is True
    status = google_status(center=center)
    assert status["configured"] is True and status["missing"] == []


def test_no_token_anywhere_raises(center, monkeypatch):
    monkeypatch.delenv("JARVIS_GOOGLE_ACCESS_TOKEN", raising=False)
    with pytest.raises(GoogleWorkspaceNotConfiguredError):
        GmailClient(center=center)
