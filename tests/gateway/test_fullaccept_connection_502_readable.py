"""fullaccept-backend 回归：连接失败 502 诚实原因不得被全局掩码吞掉。

真网关验收（隔离库）发现：Notion/WordPress 假连接返回 502，但响应体是
通用 internal_server_error——端点抛普通 HTTPException(502, detail=诚实
原因)，网关唯一异常处理器把 5xx 字符串 detail 掩码。用户看不到可行动
原因。修复：连接中心三端点 502 改 UserReadableHTTPException + 脱敏
可行动文案（原始异常只进服务端日志）。
"""
from __future__ import annotations

from types import SimpleNamespace
from urllib.error import URLError

import pytest

import src.gateway.connection_center as cc
from src.gateway.display import UserReadableHTTPException, is_public_5xx_detail_safe
from src.security.secret_store import SecretBackendUnavailable

CTX = SimpleNamespace(principal="owner", is_root=True, subtree=["owner"])


class _BoomCenter:
    def __init__(self, exc):
        self._exc = exc

    def connect_wordpress(self, **kw):
        raise self._exc

    def connect_notion(self, **kw):
        raise self._exc

    def connect_slack(self, **kw):
        raise self._exc


@pytest.mark.parametrize(
    "handler,body",
    [
        (cc.wordpress_connect,
         cc.WordPressConnectIn(site_url="https://example.invalid",
                               username="u", app_password="fake")),
        (cc.notion_connect, cc.NotionConnectIn(token="fake-token")),
        (cc.slack_connect,
         cc.SlackConnectIn(bot_token="xoxb-fake", signing_secret="fake")),
    ],
)
@pytest.mark.parametrize(
    "exc",
    [
        SecretBackendUnavailable(
            "no usable secret backend: set JARVIS_SECRET_MASTER_PASSPHRASE"),
        URLError("SSL WRONG_VERSION_NUMBER internal detail"),
    ],
)
def test_connect_502_is_user_readable(monkeypatch, handler, body, exc):
    monkeypatch.setattr(cc, "get_center", lambda: _BoomCenter(exc))
    with pytest.raises(UserReadableHTTPException) as ei:
        handler(body, CTX)
    assert ei.value.status_code == 502
    detail = ei.value.detail
    assert "连接" in detail and "重试" in detail
    assert is_public_5xx_detail_safe(detail)
    # 原始内部细节不进响应文案
    assert "JARVIS_SECRET" not in detail
    assert "WRONG_VERSION" not in detail
