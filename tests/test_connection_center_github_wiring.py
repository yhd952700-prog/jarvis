"""GitHub 中心接线单测（Step 1 GitHub 小建造，2026-12-02）。

钉住核验出的两处接线陷阱：

* vault 里存的是整段 token JSON 字符串，接线方必须先解析取
  ``access_token``——本轮新增 ``access_token_for_bot`` 安全入口，
  绝不直接把整段 JSON 当 Bearer 发。
* GitHub OAuth App 的 token 默认不过期、无 refresh_token：
  ``valid_access_token`` 见 ``token_non_expiring`` 标志时，无
  expires_at 即按“不过期”处理，不判过期、不置 invalid；
  Gmail 路无此标志，行为不动（仍 fail-closed）。

另覆盖摘要默认客户端的取 token 顺序：PAT 优先，PAT 未配时落到
中心 github token，两路都没有时抛未接通。

全部 fake 中心 / fake token，不碰真网、不用真实 GitHub 账号。
"""

from __future__ import annotations

import json
import os
import tempfile

import pytest

from src.integrations.connection_center import (
    BotNotVisibleError,
    ConnectionCenter,
    InMemoryCredentialVault,
    TokenRefreshError,
)
from src.integrations.github_digest import (
    _default_client,
    github_digest,
    is_github_configured,
)


@pytest.fixture()

def _secure_tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path

def center(tmp_path):
    return ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault()
    )


def _connect_github(center, token_json, visible_bots=None):
    center.upsert_connected(
        "github",
        scopes=["repo", "read:org"],
        credential_ref="connctr/github",
        visible_bots=visible_bots or ["bot-a"],
    )
    center.vault.set("connctr/github", json.dumps(token_json))
    return center


def _StubCenter(entry=None, token="__stub_unset__"):
    """真中心（B14 账号面）：entry 已连接或 token 给定时建旧条目，
    执行面迁移后账号取用；token=None 表示未接通。"""
    center = ConnectionCenter(
        path=_secure_tmp_db(),
        vault=InMemoryCredentialVault())
    _explicit = token != "__stub_unset__"
    if token is not None and (_explicit or (entry is not None and entry.get("status") == "connected")):
        if not _explicit:
            token = "gho_center-token"
        if "github" == "notion":
            center.connect_notion(token=token, validator=lambda t: True)
        else:
            _connect_github(center, {"access_token": token})
    return center

def test_valid_access_token_github_no_expiry_is_not_expired(center):
    """GitHub token 无 expires_at 又无 refresh_token → 按不过期返回。"""
    _connect_github(center, {"access_token": "gho_live"})
    assert center.valid_access_token("github") == "gho_live"
    assert center.get("github")["status"] == "connected"


def test_valid_access_token_gmail_no_expiry_still_fails_closed(center):
    """Gmail 路无此标志：同款存量仍判过期、置 invalid、抛错。"""
    center.upsert_connected(
        "gmail",
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
        credential_ref="connctr/gmail",
        visible_bots=[],
    )
    center.vault.set("connctr/gmail", json.dumps({"access_token": "ya29.stale"}))
    with pytest.raises(TokenRefreshError):
        center.valid_access_token("gmail")
    assert center.get("gmail")["status"] == "invalid"


def test_access_token_for_bot_returns_bare_token(center):
    """安全入口：解析整段 JSON，返回裸 access_token。"""
    _connect_github(center, {"access_token": "gho_bare", "scope": "repo"})
    assert center.access_token_for_bot("github", "bot-a") == "gho_bare"
    with pytest.raises(BotNotVisibleError):
        center.access_token_for_bot("github", "bot-b")


def test_access_token_for_bot_broken_vault_returns_none(center):
    """vault 损坏（非 JSON）时返回 None，不抛错。"""
    _connect_github(center, {"access_token": "gho_bare"})
    center.vault.set("connctr/github", "not-json{{{")
    assert center.access_token_for_bot("github", "bot-a") is None


def test_digest_default_client_prefers_pat(monkeypatch):
    """PAT 配了就用 PAT，不碰中心。"""
    monkeypatch.setenv("JARVIS_GITHUB_TOKEN", "ghp_pat-token")
    adapter = _default_client(center=_StubCenter(token="gho_center-token"))
    assert adapter.config.api_key == "ghp_pat-token"


def test_digest_default_client_falls_back_to_center(monkeypatch):
    """PAT 未配时落到中心 token。"""
    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    adapter = _default_client(center=_StubCenter(token="gho_center-token"))
    assert adapter.config.api_key == "gho_center-token"


def test_digest_default_client_neither_raises(monkeypatch):
    """两路都没有时抛未接通，不编数据。"""
    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="还没接通"):
        _default_client(center=_StubCenter(entry=None, token=None))


def test_is_github_configured_via_center(monkeypatch):
    """PAT 未配、中心 github 已连接时也算接通；两路都没有时不算。"""
    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    assert is_github_configured(
        center=_StubCenter(entry={"status": "connected"})
    ) is True
    assert is_github_configured(center=_StubCenter(entry=None)) is False
    assert is_github_configured() is False


def test_github_digest_uses_center_token(monkeypatch):
    """摘要走中心 token：假适配器方法确认 api_key 与返回内容。"""
    from types import SimpleNamespace

    from src.integrations.github_adapter import GitHubAdapter

    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    seen: dict = {}

    def _fake_list_issues(self, repo, state=None):
        seen["api_key"] = self.config.api_key
        return [
            SimpleNamespace(
                number=7, title="fake issue", html_url="https://example.invalid/i/7"
            )
        ]

    def _fake_list_prs(self, repo, state=None):
        return []

    monkeypatch.setattr(GitHubAdapter, "list_issues", _fake_list_issues)
    monkeypatch.setattr(GitHubAdapter, "list_pull_requests", _fake_list_prs)
    out = github_digest(
        ["octo/hello"], center=_StubCenter(entry={"status": "connected"})
    )
    assert out["status"] == "ok"
    assert out["repos"][0]["repo"] == "octo/hello"
    assert out["repos"][0]["open_issue_count"] == 1
    assert seen.get("api_key") == "gho_center-token"
