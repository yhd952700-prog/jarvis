"""Slack 中心接线单测（Step 1 Slack 小建造，2026-12-02）。

钉住本轮接线的三处要点：

* Bot Token + Signing Secret 双凭据存 vault ``connctr/slack``，不走
  OAuth、不走环境变量；``connect_slack`` 拒绝非 ``xoxb-`` 开头的
  Token 与空 Signing Secret（400 在网关层映射）。
* Bot Token 默认不过期、无 refresh_token：``valid_access_token``
  见 ``token_non_expiring`` 标志时，无 expires_at 即按“不过期”
  处理，不判过期、不置 invalid；Gmail 路无此标志，行为不动。
* vault 里存的是整段 JSON（含 ``access_token`` 与
  ``signing_secret``）：发消息方用 ``access_token_for_bot`` 取裸
  Token，入站验签方用 ``slack_credentials`` 取双凭据；vault 损坏时
  返回 None，不抛错、不编数据。

全部 fake 中心 / fake token，不碰真网、不用真实 Slack 账号。
"""

from __future__ import annotations

import json

import pytest

from src.integrations.connection_center import (
    ConnectionCenter,
    InMemoryCredentialVault,
    TokenRefreshError,
)
from src.integrations.slack_status import (
    _default_client,
    is_slack_configured,
    slack_status,
)


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault()
    )


def _connect_slack(center, visible_bots=None):
    return center.connect_slack(
        bot_token="xoxb-" + "fake-bot-token",
        signing_secret="fake-signing-secret",
        visible_bots=visible_bots or ["bot-a"],
        validator=lambda token: True,  # 假上游 auth.test 通过
    )


def test_connect_slack_stores_both_credentials(center):
    """双凭据进 vault，条目 connected，scope 为默认 Bot 权限范围。"""
    entry = _connect_slack(center)
    assert entry["status"] == "connected"
    assert entry["service_id"] == "slack"
    stored = json.loads(center.vault.get("connctr/slack"))
    assert stored["access_token"] == "xoxb-" + "fake-bot-token"
    assert stored["signing_secret"] == "fake-signing-secret"
    assert center.get("slack")["scopes"] == [
        "channels:history",
        "channels:read",
        "chat:write",
        "users:read",
        "files:write",
        "app_mentions:read",
    ]


def test_connect_slack_rejects_non_xoxb_token(center):
    """非 xoxb- 开头的 Token 拒绝（多半贴错了字段）。"""
    with pytest.raises(ValueError, match="xoxb-"):
        center.connect_slack(bot_token="xoxp-" + "user-token", signing_secret="s")
    with pytest.raises(ValueError, match="xoxb-"):
        center.connect_slack(bot_token="", signing_secret="s")
    assert center.get("slack") is None


def test_connect_slack_rejects_empty_signing_secret(center):
    """空 Signing Secret 拒绝（入站验签没法做）。"""
    with pytest.raises(ValueError, match="Signing Secret"):
        center.connect_slack(bot_token="xoxb-fake", signing_secret="")
    assert center.get("slack") is None


def test_valid_access_token_slack_no_expiry_is_not_expired(center):
    """Slack Bot Token 无 expires_at 又无 refresh_token → 按不过期返回。"""
    _connect_slack(center)
    assert center.valid_access_token("slack") == "xoxb-" + "fake-bot-token"
    assert center.get("slack")["status"] == "connected"


def test_access_token_for_bot_returns_bare_token(center):
    """安全入口：解析整段 JSON，返回裸 Bot Token。"""
    _connect_slack(center)
    assert center.access_token_for_bot("slack", "bot-a") == "xoxb-" + "fake-bot-token"
    from src.integrations.connection_center import BotNotVisibleError

    with pytest.raises(BotNotVisibleError):
        center.access_token_for_bot("slack", "bot-b")


def test_slack_credentials_returns_both(center):
    """入站验签入口：返回 Bot Token + Signing Secret 双凭据。"""
    _connect_slack(center)
    creds = center.slack_credentials()
    assert creds == {
        "bot_token": "xoxb-" + "fake-bot-token",
        "signing_secret": "fake-signing-secret",
    }


def test_slack_credentials_not_connected_returns_none(center):
    """未连接时返回 None，不抛错。"""
    assert center.slack_credentials() is None


def test_slack_credentials_broken_vault_returns_none(center):
    """vault 损坏（非 JSON）时返回 None，不抛错。"""
    _connect_slack(center)
    center.vault.set("connctr/slack", "not-json{{{")
    assert center.slack_credentials() is None
    assert center.access_token_for_bot("slack", "bot-a") is None


def test_is_slack_configured_via_center(center):
    """中心 slack 已连接即算接通；未连接不算；中心未传不算。"""
    assert is_slack_configured(center=center) is False
    _connect_slack(center)
    assert is_slack_configured(center=center) is True
    assert is_slack_configured() is False


def test_slack_status_shapes(center):
    """状态字典结构与 GitHub 摘要同款：未接通时 missing 指 vault 凭据。"""
    st = slack_status(center=center)
    assert st["configured"] is False
    assert st["status"] == "not_configured"
    assert st["missing"] == ["connctr/slack"]
    _connect_slack(center)
    st = slack_status(center=center)
    assert st["configured"] is True
    assert st["status"] == "configured"
    assert st["missing"] == []


def test_default_client_builds_adapter_with_both_credentials(center):
    """默认客户端：Bot Token 进 api_key，Signing Secret 进 webhook_secret；
    构造不联网；未接通时抛未接通，不编数据。"""
    with pytest.raises(RuntimeError, match="还没接通"):
        _default_client(center=center)
    _connect_slack(center)
    adapter = _default_client(center=center)
    assert adapter.config.api_key == "xoxb-" + "fake-bot-token"
    assert adapter.config.webhook_secret == "fake-signing-secret"
    assert adapter.config.name == "slack"
