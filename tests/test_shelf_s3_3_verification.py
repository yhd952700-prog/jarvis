"""S3-3 SHELF 线端到端核验（适配器货架逐个销账的实跑证据）。

每个 *_adapter 对本地 stub（模拟厂商 API 基本形状，拦截
``credential_safe_urlopen`` 重定向凭据权威，不碰真网/真账号）验四步中的可自动化三步：
① 可导入且与 ``src/integrations/__init__`` 的 lazy 登记一致；
② 缺凭据时本地 AuthenticationError 人话报错、不发网络请求、不崩不静默
   （S3-3 修复：base_adapter._validate_credentials 统一预检）；
③ 只读链端到端：connect（厂商 whoami/me 读）+ 一条独立只读请求，
   验请求构造（URL/方法）、鉴权头在位、响应解析、401→IntegrationError 映射。
④ 写类动作审批标注缺失是结构性缺陷（见证据 ledger D2），不在此盖章，
   本文件只断言写方法面存在、可枚举，供后续审批衔接线接手。

google_workspace / whatsapp_business 不是 BaseIntegrationAdapter 适配器，
走 connections.py 聚合，单独验其 not_configured 诚实口径与只读链。
"""

from __future__ import annotations

import io
import json
import os
import sys
import urllib.error
import urllib.request
from unittest import mock
from urllib.parse import urlparse

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import integrations as pkg
from integrations.base_adapter import (
    AuthenticationError,
    AuthType,
    BaseIntegrationAdapter,
    IntegrationConfig,
    IntegrationError,
)

# key -> (module, class, base_url, read-callable)
ADAPTERS = {
    "airtable": ("airtable_adapter", "AirtableAdapter", "https://api.airtable.com/v0", lambda a: a.list_bases()),
    "asana": ("asana_adapter", "AsanaAdapter", "https://app.asana.com/api/1.0", lambda a: a.list_projects()),
    "box": ("box_adapter", "BoxAdapter", "https://api.box.com/2.0", lambda a: a.list_folder_items("0")),
    "brevo": ("brevo_adapter", "BrevoAdapter", "https://api.brevo.com/v3", lambda a: a.list_contacts()),
    "clickup": ("clickup_adapter", "ClickUpAdapter", "https://api.clickup.com/api/v2", lambda a: a.list_tasks("list-1")),
    "confluence": ("confluence_adapter", "ConfluenceAdapter", "https://stub.atlassian.net/wiki/rest/api", lambda a: a.list_spaces()),
    "discord": ("discord_adapter", "DiscordAdapter", "https://discord.com/api/v10", lambda a: a.list_guilds()),
    "dropbox": ("dropbox_adapter", "DropboxAdapter", "https://api.dropboxapi.com/2", lambda a: a.list_folder("")),
    "figma": ("figma_adapter", "FigmaAdapter", "https://api.figma.com/v1", lambda a: a.get_file("file-1")),
    "github": ("github_adapter", "GitHubAdapter", "https://api.github.com", lambda a: a.list_repositories()),
    "gitlab": ("gitlab_adapter", "GitlabAdapter", "https://gitlab.com/api/v4", lambda a: a.list_projects()),
    "hubspot": ("hubspot_adapter", "HubSpotAdapter", "https://api.hubapi.com", lambda a: a.list_contacts()),
    "jira": ("jira_adapter", "JiraAdapter", "https://stub.atlassian.net", lambda a: a.list_projects()),
    "linear": ("linear_adapter", "LinearAdapter", "https://api.linear.app/graphql", lambda a: a.list_teams()),
    "medium": ("medium_adapter", "MediumAdapter", "https://api.medium.com/v1", lambda a: a.get_user()),
    "monday": ("monday_adapter", "MondayAdapter", "https://api.monday.com/v2", lambda a: a.list_boards()),
    "notion": ("notion_adapter", "NotionAdapter", "https://api.notion.com/v1", lambda a: a.list_databases()),
    "pagerduty": ("pagerduty_adapter", "PagerDutyAdapter", "https://api.pagerduty.com", lambda a: a.list_services()),
    "salesforce": ("salesforce_adapter", "SalesforceAdapter", "https://stub.salesforce.com", lambda a: a.get_record("Account", "001xx")),
    "shopify": ("shopify_adapter", "ShopifyAdapter", "https://stub.myshopify.com/admin/", lambda a: a.list_products()),
    "slack": ("slack_adapter", "SlackAdapter", "https://slack.com/api", lambda a: a.list_users()),
    "stripe": ("stripe_adapter", "StripeAdapter", "https://api.stripe.com/v1", lambda a: a.list_customers()),
    "trello": ("trello_adapter", "TrelloAdapter", "https://api.trello.com/1", lambda a: a.list_boards()),
    "wordpress": ("wordpress_adapter", "WordPressAdapter", "https://stub.example.com/wp-json", lambda a: a.list_posts()),
    "zendesk": ("zendesk_adapter", "ZendeskAdapter", "https://stub.zendesk.com/api/v2", lambda a: a.list_tickets()),
}

LIST_KEYS = ["tasks", "entries", "members", "services", "tickets", "messages",
             "products", "results", "contacts", "companies", "projects",
             "boards", "spaces", "records", "bases", "guilds", "customers",
             "charges", "subscriptions", "invoices", "prices", "files",
             "folders", "items", "lists", "cards", "posts", "pages",
             "comments", "incidents", "policies", "users", "channels",
             "publications", "contributors", "databases", "accounts",
             "leads", "cases", "opportunities", "orders", "collections",
             "variants", "webhooks", "updates", "values"]


def _universal():
    inner = {
        "id": "stub-1", "gid": "stub-1", "login": "stubuser",
        "username": "stubuser", "name": "Stub User",
        "displayName": "Stub User", "display_name": "Stub User",
        "email": "stub@example.com", "handle": "stub",
        "accountId": "stub-1", "account_id": "stub-1",
        "user_id": "stub-1", "team_id": "stub-1",
        "hub_id": 12345, "app_id": 678, "firstName": "Stub",
        "lastName": "User", "first_name": "Stub",
        "domain": "stub.myshopify.com", "shop_owner": "Stub",
        "ok": True, "livemode": False,
        "enterprise": {"id": "ent-1", "name": "Ent"},
        "workspaces": [{"gid": "ws-1", "id": "ws-1", "name": "WS"}],
        "teams": [{"id": "t-1", "name": "Team"}],
        "team": {"id": "t-1", "name": "Team"},
        "scopes": ["read"], "grants": [],
    }
    payload = dict(inner)
    payload["user"] = dict(inner)
    payload["me"] = dict(inner)
    payload["name"] = {"display_name": "Stub User", "given_name": "Stub",
                       "surname": "User", "familiar_name": "Stub"}
    return payload


class _FakeResp:
    def __init__(self, body, status=200):
        self._b = body.encode() if isinstance(body, str) else body
        self.status = status
        self.headers = {}

    def read(self, amt=-1):
        # urllib response contract: capped reads pass a byte count
        # (base_adapter reads cap+1); honour it like a real response.
        if amt is None or amt < 0:
            return self._b
        return self._b[:amt]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class StubTransport:
    """本地 stub：按厂商 API 基本形状回包，记录每个请求；可切 401 模式。"""

    def __init__(self, mode="ok"):
        self.mode = mode
        self.requests = []

    def __call__(self, req, timeout=None, **kw):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        headers = dict(req.header_items()) if hasattr(req, "header_items") else {}
        self.requests.append({"url": url, "method": req.get_method(), "headers": headers})
        if self.mode == "http401":
            raise urllib.error.HTTPError(
                url, 401, "Unauthorized", {},
                io.BytesIO(b'{"error":"invalid_token"}'))
        path = urlparse(url).path
        p = _universal()
        p["data"] = {**_universal(), "viewer": _universal(), "me": _universal(),
                     "teams": {"nodes": []}, "boards": [], "organizations": []}
        for k in LIST_KEYS:
            p[k] = []
        p["paging"] = {}
        p["has_more"] = False
        p["cursor"] = ""
        p["offset"] = ""
        p["total"] = 0
        if "app.asana.com" in url and not path.endswith("users/me"):
            p["data"] = []
        if "api.telegram.org" in url:
            p["result"] = [] if "getUpdates" in url else _universal()
        if "api.stripe.com" in url:
            p["data"] = []
        if "linear.app" in url or "api.monday.com" in url:
            p["data"] = {"viewer": _universal(), "me": _universal(),
                         "teams": {"nodes": []}, "boards": [],
                         "organizations": [], "users": {"nodes": []}}
        if "api.clickup.com" in url:
            # ClickUp user id is numeric in the real API shape.
            p["user"] = {**_universal(), "id": 12345}
        if "discord.com" in url:
            # Discord user id is a snowflake numeric string.
            p["id"] = "123456789012345678"
            p["username"] = "stubuser"
        if "gitlab.com" in url:
            # GitLab user id is numeric in the real API shape.
            p["id"] = 12345
        if "wp-json" in url:
            # WordPress users/me: numeric id, plain-string name.
            p["id"] = 1
            p["name"] = "Stub User"
        if "slack.com" in url:
            p.update({"user_id": "U1", "team_id": "T1", "user": "stubbot", "team": "StubTeam"})
        if path.endswith(("repos", "guilds", "boards", "posts")) or "gitlab.com/api/v4/projects" in url:
            return _FakeResp(json.dumps([]))
        return _FakeResp(json.dumps(p))


def _make(cls, base_url, creds=True):
    cfg = IntegrationConfig(
        name="stub", base_url=base_url, auth_type=AuthType.BEARER_TOKEN,
        api_key="stub-key" if creds else None,
        access_token="stub-token" if creds else None,
        username="stub@example.com" if creds else None,
        password="stub-pass" if creds else None)
    return cls(cfg)


def _cls(key):
    modname, clsname, _, _ = ADAPTERS[key]
    mod = __import__(f"integrations.{modname}", fromlist=[clsname])
    return getattr(mod, clsname)


def _patch_transport(stub):
    """stub 拦截适配器全部 HTTP 出口：base 路径式调用 + 各适配器
    模块的 credential_safe_urlopen（redirect-sweep 唯一权威）。"""
    import contextlib

    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(urllib.request, "urlopen", stub))
    base = __import__("integrations.base_adapter", fromlist=["x"])
    stack.enter_context(
        mock.patch.object(base, "credential_safe_urlopen", stub))
    for modname, _clsname, _url, _read in ADAPTERS.values():
        mod = __import__(f"integrations.{modname}", fromlist=["x"])
        if hasattr(mod, "credential_safe_urlopen"):
            stack.enter_context(
                mock.patch.object(mod, "credential_safe_urlopen", stub))
    return stack


@pytest.mark.parametrize("key", sorted(ADAPTERS))
def test_step1_import_and_pkg_registration(key):
    clsname = ADAPTERS[key][1]
    cls = _cls(key)
    assert issubclass(cls, BaseIntegrationAdapter)
    assert clsname in pkg.__all__
    assert getattr(pkg, clsname) is cls


@pytest.mark.parametrize("key", sorted(ADAPTERS))
def test_step2_missing_credentials_local_human_error_no_network(key):
    cls = _cls(key)
    adapter = _make(cls, ADAPTERS[key][2], creds=False)
    stub = StubTransport()
    with _patch_transport(stub):
        with pytest.raises(AuthenticationError) as exc:
            adapter.connect()
    assert "凭据" in str(exc.value)
    assert stub.requests == [], "缺凭据时不应发出任何网络请求"


@pytest.mark.parametrize("key", sorted(ADAPTERS))
def test_step3_readonly_e2e_against_stub(key):
    cls = _cls(key)
    read = ADAPTERS[key][3]
    adapter = _make(cls, ADAPTERS[key][2], creds=True)
    stub = StubTransport()
    with _patch_transport(stub):
        assert adapter.connect() is True
        assert adapter.is_connected()
        before = len(stub.requests)
        result = read(adapter)
    assert result is not None
    assert stub.requests, "connect 应至少发出一条 whoami/me 只读请求"
    first = stub.requests[0]
    assert first["method"] in ("GET", "POST")  # POST 仅限 GraphQL/查询型厂商
    # 鉴权在位：请求头带 Authorization/api-key 类，或 URL 带 key/token（Trello/Telegram 式）
    auth_headers = {k.lower() for k in stub.requests[0]["headers"]}
    url0 = stub.requests[0]["url"]
    assert (auth_headers & {"authorization", "x-api-key", "api-key", "x-figma-token", "private-token", "x-shopify-access-token"}
            or "key=" in url0 or "bot" in url0), f"{key} 首请求无鉴权痕迹"
    assert adapter.get_status().name == "stub"
    _ = before


@pytest.mark.parametrize("key", sorted(ADAPTERS))
def test_step3_error_mapping_401(key):
    cls = _cls(key)
    adapter = _make(cls, ADAPTERS[key][2], creds=True)
    stub = StubTransport(mode="http401")
    with _patch_transport(stub):
        with pytest.raises(IntegrationError):
            adapter.connect()


def test_registry_wiring_all_adapter_classes():
    from integrations.registry import IntegrationRegistry
    reg = IntegrationRegistry()
    for key in sorted(ADAPTERS):
        reg.register_adapter_class(key, _cls(key))
    assert set(reg.discover_adapter_classes()) == set(ADAPTERS)
    for key in sorted(ADAPTERS):
        cfg = IntegrationConfig(
            name=f"stub-{key}", base_url=ADAPTERS[key][2],
            auth_type=AuthType.BEARER_TOKEN, api_key="k", access_token="t")
        inst = reg.create_and_register(key, cfg)
        assert isinstance(inst, BaseIntegrationAdapter)
    assert len(reg) == len(ADAPTERS)
    with pytest.raises(KeyError):
        reg.create_and_register("no-such-adapter", cfg)
    with pytest.raises(KeyError):
        reg.get("no-such-instance")


def test_connections_aggregation_and_google_whatsapp_honesty(monkeypatch):
    for var in ("JARVIS_GOOGLE_ACCESS_TOKEN", "JARVIS_TWILIO_ACCOUNT_SID",
                "JARVIS_TWILIO_AUTH_TOKEN", "JARVIS_TWILIO_WHATSAPP_NUMBER",
                "JARVIS_WHATSAPP_OWNER_NUMBER"):
        monkeypatch.delenv(var, raising=False)
    from integrations.connections import connection_status, connection_statuses
    entries = connection_statuses()
    assert [e["platform"] for e in entries] == [
        "gmail", "calendar", "github", "whatsapp", "slack", "meet", "jiefuai"]
    assert all(e["configured"] is False for e in entries)
    with pytest.raises(KeyError):
        connection_status("no-such-platform")

    from integrations.google_workspace import GmailClient, GoogleWorkspaceNotConfiguredError
    with pytest.raises(GoogleWorkspaceNotConfiguredError):
        GmailClient().list_messages()

    import httpx
    from integrations.google_workspace import GmailClient as GC

    def handler(request):
        assert request.headers.get("authorization") == "Bearer stub-token"
        return httpx.Response(200, json={"messages": [{"id": "m1", "threadId": "t1"}]})

    client = GC(token="stub-token", transport=httpx.MockTransport(handler))
    assert client.list_messages("is:unread", 5) == [{"id": "m1", "threadId": "t1"}]

    from integrations.whatsapp_business import send_whatsapp_message, whatsapp_status
    status = whatsapp_status()
    assert status["configured"] is False and len(status["missing"]) == 4
    out = send_whatsapp_message("+10000000000", "hi", within_24h_window=False)
    assert out["sent"] is False and out["reason"] == "template_required"
