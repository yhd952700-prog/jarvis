"""proxy-check 2026-12-26 守卫（探针先实证）。

此前 proxy_or_none 只查单行无空格：javascript:/ftp/无主机/坏端口/
带 path-query 的「代理」照收；request_uses_proxy 对 list URL 崩、
explicit_proxy 垃圾真值读走代理（跳过 SSRF DNS 层）、
trust_env="false" 照读环境代理、环境代理垃圾照读走代理；
oauth _env_proxy_for 跨 scheme 回退（与 net_guard 同口径声明矛盾）、
NO_PROXY 通配不认、回环只认三字面量、垃圾代理原样挂载；
OpenAI proxy 被原始 kwargs 覆盖已判定值，Anthropic 显式 proxy
静默忽略；单出口无 proxy 面；trusted_proxies 裸串逐字拆、
XFF 垃圾最右跳被跳过后采信伪造跳、mapped 对端不认。
登记 docs/PROXY-CHECK-20261226.md。
"""
import pytest


def _clean_proxy_env(monkeypatch):
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
                 "all_proxy", "ALL_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)


def test_proxy_url_shape_judged():
    from src.common.provider_value import proxy_or_none
    from src.common.proxy_value import proxy_url_or_none

    for bad in ("javascript:evil", "not-a-url", "http://", "ftp://h:21",
                "http://h:99999", "http://h:0", "http://h:abc",
                "http://h/path", "http://h/?q=1", "http://h/#f",
                "127.0.0.1:7890", "//h:8080",
                "http://exa mple:8080", ["http://h:8080"], 123, ""):
        assert proxy_url_or_none(bad) is None, bad
        assert proxy_or_none(bad) is None, bad
    for good in ("http://127.0.0.1:7890", "https://proxy.example:8443",
                 "socks5://127.0.0.1:1080", "socks5h://proxy.example",
                 "http://user:pass@proxy.example:8080",
                 "http://[::1]:8080", "http://proxy.example:8080/"):
        assert proxy_url_or_none(good) == good
        assert proxy_or_none(good) == good


def test_request_uses_proxy_shapes_fail_closed(monkeypatch):
    _clean_proxy_env(monkeypatch)
    from src.ai.net_guard import request_uses_proxy

    assert request_uses_proxy(["https://example.com"]) is False
    assert request_uses_proxy(None) is False
    for explicit in (["http://p:8080"], "false", "javascript:evil",
                     "127.0.0.1:7890", 123, True):
        assert request_uses_proxy(
            "https://example.com", explicit_proxy=explicit) is False
    assert request_uses_proxy(
        "https://example.com",
        explicit_proxy="http://proxy.example:8080") is True
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:8080")
    assert request_uses_proxy(
        "https://example.com", trust_env="false") is False
    assert request_uses_proxy("https://example.com", trust_env=1) is False
    assert request_uses_proxy("https://example.com", trust_env=True) is True
    # 环境代理垃圾：客户端实际直连/失败，守卫不得跳过 DNS 层。
    monkeypatch.setenv("HTTPS_PROXY", "garbage::proxy")
    assert request_uses_proxy("https://example.com") is False
    # NO_PROXY 的 CIDR / scheme 形条目按绕过处理（fail-closed 多查 DNS）。
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:8080")
    monkeypatch.setenv("NO_PROXY", "10.0.0.0/8")
    assert request_uses_proxy("https://10.1.2.3/") is False
    monkeypatch.setenv("NO_PROXY", "https://example.com")
    assert request_uses_proxy("https://example.com/") is False


def test_env_proxy_for_exact_scheme_no_proxy_loopback(monkeypatch):
    _clean_proxy_env(monkeypatch)
    from src.model_hub.oauth import _env_proxy_for

    monkeypatch.setenv("HTTP_PROXY", "http://proxy.example:8080")
    # 只配 HTTP_PROXY 时 https 不跨 scheme 回退（与 net_guard 同口径）。
    assert _env_proxy_for("https://api.example.com/token") is None
    assert _env_proxy_for("http://api.example.com/token") == (
        "http://proxy.example:8080")
    monkeypatch.setenv("NO_PROXY", "*.example.com")
    assert _env_proxy_for("http://api.example.com/token") is None
    monkeypatch.setenv("NO_PROXY", "")
    for url in ("http://127.0.0.2/x", "http://localhost./x",
                "http://[::ffff:127.0.0.1]/x", "http://0.0.0.0/x",
                "http://[::]/x"):
        assert _env_proxy_for(url) is None, url
    monkeypatch.setenv("HTTP_PROXY", "garbage::proxy")
    assert _env_proxy_for("http://api.example.com/x") is None


def test_openai_proxy_judged_anthropic_proxy_wired(monkeypatch):
    _clean_proxy_env(monkeypatch)
    monkeypatch.delenv("OPENAI_PROXY", raising=False)
    from src.ai.providers import AnthropicProvider, OpenAIProvider

    assert OpenAIProvider(
        "x", "gpt-4o", api_key="sk-t", proxy=["http://evil"]).proxy is None
    assert OpenAIProvider(
        "x", "gpt-4o", api_key="sk-t", proxy="javascript:evil").proxy is None
    assert OpenAIProvider(
        "x", "gpt-4o", api_key="sk-t",
        proxy="http://proxy.example:8080").proxy == (
            "http://proxy.example:8080")
    monkeypatch.setenv("OPENAI_PROXY", "garbage::proxy")
    # _provider_env may read .env store; garbage env must not ride through.
    assert OpenAIProvider("x", "gpt-4o", api_key="sk-t").proxy is None
    monkeypatch.delenv("OPENAI_PROXY", raising=False)

    anthropic = AnthropicProvider(
        "x", "claude", api_key="sk-t", proxy="http://proxy.example:8080")
    assert anthropic.proxy == "http://proxy.example:8080"
    import inspect

    from src.ai import providers as providers_mod
    src = inspect.getsource(AnthropicProvider._get_client)
    assert "proxy=_pv.proxy_or_none(self.proxy)" in src


def test_single_exit_explicit_proxy_judged():
    httpx = pytest.importorskip("httpx")
    from src.common.http_client import httpx_client

    for bad in ("javascript:evil", "127.0.0.1:7890", ["http://h:8080"],
                "http://h:99999"):
        with pytest.raises((ValueError, TypeError)):
            httpx_client(proxy=bad, trust_env=False)
    with httpx_client(proxy="http://proxy.example:8080",
                      trust_env=False) as client:
        assert client._mounts  # explicit proxy mount present
    # transport + proxy: explicit proxy must never be silently ignored.
    with pytest.raises((ValueError, TypeError)):
        httpx_client(httpx.MockTransport(
            lambda r: httpx.Response(200)),
            proxy="http://proxy.example:8080", trust_env=False)


def test_trusted_proxies_and_xff_shapes():
    from src.gateway.rate_limiter import resolve_client_ip

    # 裸字符串是一个条目，不逐字拆。
    assert resolve_client_ip(
        "127.0.0.1", "1.2.3.4", "127.0.0.1") == "1.2.3.4"
    # mapped 对端与可信网段同口径。
    assert resolve_client_ip(
        "::ffff:127.0.0.1", "1.2.3.4", ["127.0.0.1"]) == "1.2.3.4"
    assert resolve_client_ip(
        "127.0.0.1", "::ffff:1.2.3.4", ["127.0.0.1"]) == "1.2.3.4"
    # 最右跳垃圾：链已畸形，不跳过后采信更左的伪造跳。
    assert resolve_client_ip(
        "127.0.0.1", "1.2.3.4, garbage", ["127.0.0.1"]) == "127.0.0.1"
    # /0 全信任不生效（显式配置也不能把 XFF 全开）。
    assert resolve_client_ip(
        "203.0.113.9", "1.2.3.4", ["0.0.0.0/0"]) == "203.0.113.9"
    # 垃圾形状不崩、不 repr。
    assert resolve_client_ip(["127.0.0.1"], "1.2.3.4", ["127.0.0.1"]) == (
        "unknown")
    assert resolve_client_ip("127.0.0.1", ["1.2.3.4"], ["127.0.0.1"]) == (
        "127.0.0.1")
    assert resolve_client_ip(
        "127.0.0.1", "1.2.3.4", [123, None, "garbage"]) == "127.0.0.1"
