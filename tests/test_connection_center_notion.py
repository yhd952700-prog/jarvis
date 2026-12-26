"""Notion 中心接线单测（Step 1 Notion 小建造，2026-12-02）。

钉住本轮接线口径：

* provider ``notion`` 是 API Key 型（不走 OAuth）：token 存 vault
  ``connctr/notion``，格式与 GitHub 同款 ``{"access_token": token}``
  JSON——``valid_access_token`` / ``access_token_for_bot`` 既有入口
  直接可用，不另起取 token 路。
* Notion token 默认不过期（只可撤销）：provider 标
  ``token_non_expiring``，无 expires_at 又无 refresh_token 时按
  “不过期”处理，不判过期、不置 invalid。
* ``connect_notion`` 默认 validator 走适配器 ``connect()``
  （GET users/me）实测；测试注入假 validator。校验失败不存 token。
* 网关本轮只通读（搜索/取页）：``search_notion`` /
  ``get_notion_page`` 接受注入的假 client；没接通时抛未接通，
  不编页面数据。写操作（建页）不暴露，随审批门控后通。

全部 fake 中心 / fake 适配器 / fake validator，不碰真网、不用真实
Notion 账号。
"""

from __future__ import annotations

import json
import os
import tempfile
import pathlib

import pytest

from src.integrations.connection_center import (
    BotNotVisibleError,
    ConnectionCenter,
    InMemoryCredentialVault,
    TokenRefreshError,
)
from src.integrations.notion_connect import (
    get_notion_page,
    is_notion_configured,
    notion_status,
    search_notion,
)


def _secure_tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault()
    )


def _connect_notion(center, token="ntn_fake-token", visible_bots=None):
    return center.connect_notion(
        token=token, visible_bots=visible_bots or ["bot-a"],
        validator=lambda t: True,
    )


def _StubCenter(entry=None, token="__stub_unset__"):
    """真中心（B14 账号面）：entry 已连接或 token 给定时建旧条目，
    执行面迁移后账号取用；token=None 表示未接通。"""
    center = ConnectionCenter(
        path=_secure_tmp_db(),
        vault=InMemoryCredentialVault())
    _explicit = token != "__stub_unset__"
    if token is not None and (_explicit or (entry is not None and entry.get("status") == "connected")):
        if not _explicit:
            token = "ntn_center-token"
        if "notion" == "notion":
            center.connect_notion(token=token, validator=lambda t: True)
        else:
            _connect_github(center, {"access_token": token})
    return center

def test_notion_provider_registered(center):
    """PROVIDERS 有 notion：API Key 型、不走 OAuth、默认不过期。"""
    from src.integrations.connection_center import PROVIDERS

    meta = PROVIDERS["notion"]
    assert meta["auth_method"] == "api_key"
    assert meta.get("token_non_expiring") is True
    assert meta["display_name"] == "Notion"
    with pytest.raises(ValueError, match="不是 OAuth"):
        center.begin_oauth("notion", redirect_uri="http://127.0.0.1/cb")


def test_connect_notion_fake_validator(center):
    """假 validator 通过 → 存 JSON、状态 connected、DB 里不见明文。"""
    entry = _connect_notion(center)
    assert entry["status"] == "connected"
    assert entry["auth_method"] == "api_key"
    assert entry["credential_ref"] == "connctr/notion"
    assert entry["scopes"] == ["search:read", "pages:read", "databases:read", "pages:write"]
    assert b"ntn_fake-token" not in pathlib.Path(center.path).read_bytes()
    stored = json.loads(center.vault.get("connctr/notion"))
    assert stored["access_token"] == "ntn_fake-token"


def test_connect_notion_validator_false_stores_nothing(center):
    """validator 不通过 → 抛 ValueError，不存 token、不建条目。"""
    with pytest.raises(ValueError, match="校验失败"):
        center.connect_notion(token="ntn_bad", validator=lambda t: False)
    assert center.vault.get("connctr/notion") is None
    assert center.get("notion") is None


def test_connect_notion_empty_token(center):
    """空 token / 空白 token → 抛 ValueError，validator 不跑。"""
    seen = []
    with pytest.raises(ValueError, match="为空"):
        center.connect_notion(token="", validator=lambda t: seen.append(t) or True)
    with pytest.raises(ValueError, match="为空"):
        center.connect_notion(token="   ", validator=lambda t: seen.append(t) or True)
    assert seen == []


def test_valid_access_token_notion_no_expiry_is_not_expired(center):
    """Notion token 无 expires_at 又无 refresh_token → 按不过期返回。"""
    _connect_notion(center)
    assert center.valid_access_token("notion") == "ntn_fake-token"
    assert center.get("notion")["status"] == "connected"
    assert center.owner_access_token("notion") == "ntn_fake-token"


def test_access_token_for_bot_returns_bare_token(center):
    """安全入口：解析整段 JSON，返回裸 token；名单外 fail-closed。"""
    _connect_notion(center)
    assert center.access_token_for_bot("notion", "bot-a") == "ntn_fake-token"
    with pytest.raises(BotNotVisibleError):
        center.access_token_for_bot("notion", "bot-b")


def test_revoke_clears_notion(center):
    """撤销：删凭据 + 置失效 + 审计；再取 token 抛错。"""
    _connect_notion(center)
    revoked = center.revoke("notion", actor="owner")
    assert revoked["status"] == "invalid"
    assert revoked["credential_ref"] is None
    assert center.vault.get("connctr/notion") is None
    with pytest.raises(TokenRefreshError):
        center.owner_access_token("notion")


def test_is_notion_configured_via_center():
    """中心 notion 已连接时算接通；两路都没有时不算。"""
    assert is_notion_configured(
        center=_StubCenter(entry={"status": "connected"})
    ) is True
    assert is_notion_configured(center=_StubCenter(entry=None)) is False
    assert is_notion_configured() is False


def test_notion_status_shape():
    """状态口径：未接通时 missing 列 token、setup_steps 给接通路。"""
    st = notion_status(center=_StubCenter(entry=None))
    assert st["configured"] is False
    assert st["status"] == "not_configured"
    assert st["missing"] == ["notion_integration_token"]
    assert any("Integration" in s for s in st["setup_steps"])
    st2 = notion_status(center=_StubCenter(entry={"status": "connected"}))
    assert st2["configured"] is True
    assert st2["source"] == "connection_center"


class _FakeAdapter:
    """search/get_page 用假适配器：确认收到中心 token，返回假页面。"""

    def __init__(self, token="ntn_center-token"):
        from types import SimpleNamespace

        self.config_token = token
        self._pages = [
            SimpleNamespace(id="page-1", title="Fake Page", url="https://notion.so/p1", archived=False),
        ]
        self._databases = [
            SimpleNamespace(id="db-1", title="Fake DB", url="https://notion.so/d1", archived=False),
        ]

    def search_pages(self, query, page_size=100, start_cursor=None):
        return (self._pages, None, False)

    def search_databases(self, query, page_size=100, start_cursor=None):
        return (self._databases, None, False)

    def get_page(self, page_id):
        from types import SimpleNamespace

        return SimpleNamespace(
            id=page_id, title="Fake Page", url="https://notion.so/p1",
            properties={"Name": "Fake"}, created_time="2026-01-01T00:00:00.000Z",
            last_edited_time="2026-01-02T00:00:00.000Z", archived=False,
        )


def test_notion_default_client_uses_center_token(monkeypatch):
    """默认客户端取中心 token；没接通时抛未接通，不编数据。"""
    from src.integrations.notion_connect import _default_client

    adapter = _default_client(center=_StubCenter(token="ntn_center-token"))
    assert adapter.config.access_token == "ntn_center-token"
    with pytest.raises(RuntimeError, match="还没接通"):
        _default_client(center=_StubCenter(entry=None, token=None))


def test_search_notion_uses_fake_client():
    """搜索走注入的假 client：返回页面 + 数据库，不编数据。"""
    out = search_notion("Fake", client=_FakeAdapter())
    assert out["status"] == "ok"
    assert out["query"] == "Fake"
    assert out["pages"][0] == {"id": "page-1", "title": "Fake Page", "url": "https://notion.so/p1", "archived": False}
    assert out["databases"][0]["id"] == "db-1"


def test_search_notion_upstream_error_returns_error_dict():
    """上游调不通 → error 字典，两个列表为空，不炸。"""

    class _Boom:
        def search_pages(self, *a, **k):
            raise RuntimeError("upstream 502")

        def search_databases(self, *a, **k):
            raise RuntimeError("upstream 502")

    out = search_notion("x", client=_Boom())
    assert out["status"] == "error"
    assert "502" in out["error"]
    assert out["pages"] == []
    assert out["databases"] == []


def test_get_notion_page_uses_fake_client():
    """取页走注入的假 client：标题、链接、属性、时间齐全。"""
    out = get_notion_page("page-1", client=_FakeAdapter())
    assert out["id"] == "page-1"
    assert out["title"] == "Fake Page"
    assert out["properties"] == {"Name": "Fake"}
    assert out["created_time"].startswith("2026-01-01")


def test_get_notion_page_propagates_not_found():
    """取页 404 直接抛（由网关按状态码映射），不在这里吞成假数据。"""
    from src.integrations.base_adapter import IntegrationError

    class _Missing:
        def get_page(self, page_id):
            raise IntegrationError("Object not found.", status_code=404)

    with pytest.raises(IntegrationError) as exc:
        get_notion_page("nope", client=_Missing())
    assert exc.value.status_code == 404
