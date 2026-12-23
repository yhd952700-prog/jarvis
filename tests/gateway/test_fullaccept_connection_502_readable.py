"""fullaccept-backend 回归：连接失败 502 诚实原因不得被全局掩码吞掉。

真网关验收（隔离库）发现：Notion/WordPress 假连接返回 502，但响应体是
通用 internal_server_error——端点抛普通 HTTPException(502, detail=诚实
原因)，网关唯一异常处理器把 5xx 字符串 detail 掩码。用户看不到可行动
原因。修复：连接端点 502 改 UserReadableHTTPException + 脱敏可行动
文案（原始异常只进服务端日志）。旧单条目面删除后同口径在
connect-apps 账号面 _err 映射，本测试随迁。
"""
from __future__ import annotations

from types import SimpleNamespace
from urllib.error import URLError

import pytest

import src.gateway.connect_apps as cc
from src.gateway.display import UserReadableHTTPException, is_public_5xx_detail_safe
from src.security.secret_store import SecretBackendUnavailable

CTX = SimpleNamespace(principal="owner", is_root=True, subtree=["owner"])


class _BoomService:
    def __init__(self, exc):
        self._exc = exc

    def get_account(self, account_id, **kw):
        return {"account_id": account_id, "service_id": "x"}

    def connect_wordpress(self, *a, **kw):
        raise self._exc

    def connect_api_key(self, *a, **kw):
        raise self._exc

    def connect_slack(self, *a, **kw):
        raise self._exc


@pytest.mark.parametrize(
    "handler,body",
    [
        (cc.connect_wordpress,
         cc.WordPressAccountConnectIn(
             site_url="https://example.invalid",
             username="u", app_password="<redacted>")),
        (cc.connect_api_key, cc.ApiKeyConnectIn(api_key="<redacted>")),
        (cc.connect_slack,
         cc.SlackAccountConnectIn(bot_token="<redacted>",
                                  signing_secret="<redacted>")),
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
    monkeypatch.setattr(cc, "get_service", lambda: _BoomService(exc))
    with pytest.raises(UserReadableHTTPException) as ei:
        handler("acct-1", body, CTX)
    assert ei.value.status_code == 502
    detail = ei.value.detail
    assert "连接" in detail and "重试" in detail
    assert is_public_5xx_detail_safe(detail)
    # 原始内部细节不进响应文案
    assert "JARVIS_SECRET" not in detail
    assert "WRONG_VERSION" not in detail
