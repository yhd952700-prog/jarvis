"""X 实时工具烟测（能力阶段，宪章决定 ④ 第六项）。

客户端部分（``src/x/client.py``，未暴露的库代码）全部用
``httpx.MockTransport`` 喂 canned X API v2 响应，**不碰外网、
不碰真实 X 账号**。生产代码里没有任何 fixture；这里的 canned 数据只
用来验证解析、计费与诚实失败路径。

工具层与接线部分（Phase 4 stubs 线新契约）：X 实时**未提供**——
须走 X 官方 API（pay-per-use，无免费层），开户/充值待 Hughes 裁定，
本线不替他决定。两件工具一律回 ``not_available``（带凭证的注入客户
端也不调用），``PLUGIN_TOOL_CATALOG`` / ``build_plugin_tools()`` /
``CHAT_TOOL_GRADES`` 里均无 ``jarvis.x.*``。见 docs/X.md。
"""

from __future__ import annotations

import httpx
import pytest

from src.ai.tools import x_tools
from src.x.client import (
    XApiError,
    XClient,
    XNotConfiguredError,
    XRateLimitedError,
)

SEARCH_FIXTURE = {
    "data": [
        {
            "id": "111",
            "author_id": "u1",
            "created_at": "2026-12-04T10:00:00.000Z",
            "text": "Hello from X",
        },
        {
            "id": "222",
            "author_id": "u2",
            "created_at": "2026-12-04T11:00:00.000Z",
            "text": "Second post",
        },
    ],
    "includes": {
        "users": [
            {"id": "u1", "username": "alice", "name": "Alice"},
            {"id": "u2", "username": "bob", "name": "Bob"},
        ]
    },
    "meta": {"result_count": 2},
}

USER_FIXTURE = {"data": {"id": "u1", "username": "alice", "name": "Alice"}}

TIMELINE_FIXTURE = {
    "data": [
        {
            "id": "333",
            "author_id": "u1",
            "created_at": "2026-12-03T09:00:00.000Z",
            "text": "Timeline post",
        },
    ],
    "includes": {"users": [{"id": "u1", "username": "alice", "name": "Alice"}]},
    "meta": {"result_count": 1},
}


def _handler(request: httpx.Request) -> httpx.Response:
    assert request.headers.get("Authorization") == "Bearer test-token"
    path = request.url.path
    if path == "/2/tweets/search/recent":
        assert request.url.params.get("query") == "jarvis"
        return httpx.Response(200, json=SEARCH_FIXTURE)
    if path == "/2/users/by/username/alice":
        return httpx.Response(200, json=USER_FIXTURE)
    if path == "/2/users/u1/tweets":
        return httpx.Response(200, json=TIMELINE_FIXTURE)
    return httpx.Response(404, json={"title": "Not Found"})


def _client(handler=_handler) -> XClient:
    return XClient("test-token", transport=httpx.MockTransport(handler))


class _CountingTransport(httpx.MockTransport):
    def __init__(self, handler):
        super().__init__(handler)
        self.calls = 0

    def handle_request(self, request):
        self.calls += 1
        return super().handle_request(request)


# ----------------------------------------------------------------------
# 客户端：解析与计费
# ----------------------------------------------------------------------
def test_search_recent_parses_posts_and_cost():
    result = _client().search_recent("jarvis", max_results=10)
    assert result.live is True
    assert len(result.posts) == 2
    first = result.posts[0]
    assert first.id == "111"
    assert first.author_username == "alice"
    assert first.author_name == "Alice"
    assert first.created_at == "2026-12-04T10:00:00.000Z"
    assert first.text == "Hello from X"
    assert first.url == "https://x.com/alice/status/111"
    assert result.posts[1].url == "https://x.com/bob/status/222"
    # 2 条帖子 × $0.005 = $0.01
    assert result.estimated_cost_usd == pytest.approx(0.01)
    d = result.to_dict()
    assert d["count"] == 2 and d["live"] is True
    assert d["posts"][0]["author"]["username"] == "alice"


def test_search_recent_empty_result_zero_cost():
    def handler(request):
        return httpx.Response(200, json={"data": [], "meta": {"result_count": 0}})

    result = _client(handler).search_recent("nobody-posts-this")
    assert result.posts == [] and result.estimated_cost_usd == 0.0


def test_search_recent_empty_query_no_http():
    transport = _CountingTransport(_handler)
    client = XClient("test-token", transport=transport)
    with pytest.raises(ValueError, match="关键词不能为空"):
        client.search_recent("   ")
    assert transport.calls == 0


def test_search_recent_bad_max_results():
    client = _client()
    for bad in (0, 101, "ten"):
        with pytest.raises(ValueError, match="max_results"):
            client.search_recent("jarvis", max_results=bad)


def test_user_timeline_two_calls_and_cost():
    transport = _CountingTransport(_handler)
    client = XClient("test-token", transport=transport)
    result = client.user_timeline("@alice", max_results=5)
    assert transport.calls == 2  # 查 id + 取帖子
    assert len(result.posts) == 1
    assert result.posts[0].id == "333"
    assert result.posts[0].url == "https://x.com/alice/status/333"
    # 用户读 $0.010 + 1 条帖子 × $0.005 = $0.015
    assert result.estimated_cost_usd == pytest.approx(0.015)


def test_user_timeline_bad_username_no_http():
    transport = _CountingTransport(_handler)
    client = XClient("test-token", transport=transport)
    for bad in ("", "a b", "toolongusername12345", "@@"):
        with pytest.raises(ValueError, match="账号名不合法"):
            client.user_timeline(bad)
    assert transport.calls == 0


def test_user_timeline_unknown_user():
    def handler(request):
        if request.url.path.startswith("/2/users/by/username/"):
            return httpx.Response(200, json={"data": None})
        return httpx.Response(404, json={})

    with pytest.raises(XApiError, match="查不到账号"):
        _client(handler).user_timeline("ghost")


# ----------------------------------------------------------------------
# 客户端：诚实失败
# ----------------------------------------------------------------------
def test_search_recent_401_honest():
    def handler(request):
        return httpx.Response(401, json={"title": "Unauthorized"})

    with pytest.raises(XApiError, match="凭证无效"):
        _client(handler).search_recent("jarvis")


def test_search_recent_429_rate_limited():
    def handler(request):
        return httpx.Response(429, json={}, headers={"retry-after": "60"})

    with pytest.raises(XRateLimitedError) as excinfo:
        _client(handler).search_recent("jarvis")
    assert excinfo.value.retry_after == pytest.approx(60.0)
    assert "60" in str(excinfo.value)


def test_from_env_reads_tokens(monkeypatch):
    monkeypatch.setenv("JARVIS_X_BEARER_TOKEN", "primary-token")
    assert XClient.from_env()._token == "primary-token"
    monkeypatch.delenv("JARVIS_X_BEARER_TOKEN")
    monkeypatch.setenv("X_BEARER_TOKEN", "fallback-token")
    assert XClient.from_env()._token == "fallback-token"


def test_from_env_missing_raises_not_configured(monkeypatch):
    monkeypatch.delenv("JARVIS_X_BEARER_TOKEN", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    with pytest.raises(XNotConfiguredError, match="JARVIS_X_BEARER_TOKEN"):
        XClient.from_env()


# ----------------------------------------------------------------------
# 工具层：未提供，一律 not_available（不发请求、不花钱、不编数据）
# ----------------------------------------------------------------------
def test_tool_search_recent_not_available():
    out = x_tools.x_search_recent("jarvis", _client=_client())
    assert out["success"] is False
    assert out["status"] == "not_available"
    assert "未提供" in out["error"]


def test_tool_search_recent_not_available_without_credentials(monkeypatch):
    monkeypatch.delenv("JARVIS_X_BEARER_TOKEN", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    out = x_tools.x_search_recent("jarvis")
    assert out["success"] is False
    assert out["status"] == "not_available"


def test_tool_user_timeline_not_available():
    out = x_tools.x_user_timeline("alice", _client=_client())
    assert out["success"] is False
    assert out["status"] == "not_available"
    assert "未提供" in out["error"]


def test_tool_user_timeline_not_available_without_credentials(monkeypatch):
    monkeypatch.delenv("JARVIS_X_BEARER_TOKEN", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    out = x_tools.x_user_timeline("alice")
    assert out["success"] is False
    assert out["status"] == "not_available"


def test_tool_calls_make_no_http_even_with_client():
    """带凭证的注入客户端也不调用：not_available 在发请求前就返回。"""
    transport = _CountingTransport(_handler)
    client = XClient("test-token", transport=transport)
    x_tools.x_search_recent("jarvis", _client=client)
    x_tools.x_user_timeline("alice", _client=client)
    assert transport.calls == 0


# ----------------------------------------------------------------------
# 接线：插件工具表 / 分档表里均无 X 工具（已撤注册）
# ----------------------------------------------------------------------
def test_build_plugin_tools_exposes_no_x_tools():
    from src.ai.tools import plugin_tools

    names = {entry["name"] for entry in plugin_tools.PLUGIN_TOOL_CATALOG}
    assert "x_search_recent" not in names
    assert "x_user_timeline" not in names
    built = {tool.name for tool in plugin_tools.build_plugin_tools()}
    assert "x_search_recent" not in built
    assert "x_user_timeline" not in built


def test_chat_grades_cover_no_x_tools():
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES

    assert "jarvis.x.search_recent" not in CHAT_TOOL_GRADES
    assert "jarvis.x.user_timeline" not in CHAT_TOOL_GRADES
