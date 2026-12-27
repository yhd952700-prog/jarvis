"""net_guard 残留核查（2026-12-25 A 片）：DNS pin/TTL、代理环境绕过、
https 降级重定向的回归锁。

每条对应一个实测缺陷（先红后绿）：
* 代理判断跨 scheme 回退（只有 HTTP_PROXY 时 https 请求被判走代理，
  但 urllib/httpx 实际直连）→ SSRF 的 DNS 层被跳过；
* NO_PROXY 带端口/通配条目时 urllib 口径判不绕过、httpx 实际绕过；
* 线程 pin 永不过期：长驻线程池里 DNS 变更永不复检；
* resolve_connection_target 命中 pin 直接返回，不按本次策略复检
  （回环放行/带 Key http 等口径可被上一次校验串扰）；
* pin 只含 IPv4 时 AF_INET6 查询回落真实 DNS（未校验地址）；
* pin 键未归一：IDN Unicode 主机校验后，客户端按 punycode 建连查不到 pin；
* 浏览器工具不读环境代理，却按环境代理跳过 DNS 判定；
* RSS/证据链 https 重定向降级 http 不拦（静默丢 TLS）。
"""

from __future__ import annotations

import socket
import urllib.request

import pytest

from src.ai import net_guard as ng

PROXY_ENV = (
    "http_proxy", "https_proxy", "all_proxy", "no_proxy",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
)


@pytest.fixture()
def clean_proxy_env(monkeypatch):
    for name in PROXY_ENV:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


class _Authority:
    """进程内解析器：*.residual.test 按表应答，记录查询次数。"""

    def __init__(self, real):
        self._real = real
        self.answers = {}
        self.queries = []

    def answer(self, host, port, family=0, type=0, proto=0, flags=0):
        name = ng.normalize_host(str(host))
        if name.endswith("residual.test"):
            self.queries.append((name, family))
            address = self.answers.get(name, "1.1.1.1")
            fam = socket.AF_INET6 if ":" in address else socket.AF_INET
            sockaddr = (address, port, 0, 0) if fam == socket.AF_INET6 else (address, port)
            return [(fam, type or socket.SOCK_STREAM,
                     proto or socket.IPPROTO_TCP, "", sockaddr)]
        return self._real(host, port, family, type, proto, flags)


@pytest.fixture()
def authority():
    auth = _Authority(ng._REAL_GETADDRINFO)
    saved_real = ng._REAL_GETADDRINFO
    saved_gai = socket.getaddrinfo
    saved_pins = getattr(ng._PIN_STATE, "pins", None)
    ng._REAL_GETADDRINFO = auth.answer
    socket.getaddrinfo = ng._pinned_getaddrinfo
    if hasattr(ng._PIN_STATE, "pins"):
        del ng._PIN_STATE.pins
    try:
        yield auth
    finally:
        ng._REAL_GETADDRINFO = saved_real
        socket.getaddrinfo = saved_gai
        if saved_pins is None:
            if hasattr(ng._PIN_STATE, "pins"):
                del ng._PIN_STATE.pins
        else:
            ng._PIN_STATE.pins = saved_pins


# ---------------------------------------------------------------- 代理环境

def test_http_proxy_only_does_not_make_https_request_proxied(clean_proxy_env):
    clean_proxy_env.setenv("http_proxy", "http://127.0.0.1:9")
    # urllib ProxyHandler / httpx trust_env 都只按 scheme 取代理：
    # https 请求实际直连，守卫不得跳过 DNS 层。
    assert ng.request_uses_proxy("https://feed.residual.test/rss") is False
    assert ng.request_uses_proxy("http://feed.residual.test/rss") is True


def test_https_proxy_only_does_not_make_http_request_proxied(clean_proxy_env):
    clean_proxy_env.setenv("https_proxy", "http://127.0.0.1:9")
    assert ng.request_uses_proxy("http://feed.residual.test/rss") is False
    assert ng.request_uses_proxy("https://feed.residual.test/rss") is True


def test_all_proxy_alone_is_not_counted_as_proxied(clean_proxy_env):
    # urllib 不用 ALL_PROXY；共享判断按不走代理处理（fail-closed，
    # httpx 调用方至多多做一次 DNS 校验，不构成绕过）。
    clean_proxy_env.setenv("all_proxy", "socks5://127.0.0.1:9")
    assert ng.request_uses_proxy("https://feed.residual.test/rss") is False


@pytest.mark.parametrize("no_proxy", [
    "feed.residual.test:443",      # httpx 按 host:port 绕过，urllib 口径漏判
    "feed.residual.test:8443",     # 端口不符也按绕过处理（fail-closed）
    "*.residual.test",             # 通配后缀
    "other.test,*",                # 列表中的 *（httpx 全绕过）
    ".residual.test",              # 前导点后缀（两口径都绕过，锁行为）
])
def test_no_proxy_entries_that_some_client_honours_mean_direct(
        clean_proxy_env, no_proxy):
    clean_proxy_env.setenv("https_proxy", "http://127.0.0.1:9")
    clean_proxy_env.setenv("no_proxy", no_proxy)
    assert ng.request_uses_proxy("https://feed.residual.test/rss") is False


def test_no_proxy_unrelated_host_still_proxied(clean_proxy_env):
    clean_proxy_env.setenv("https_proxy", "http://127.0.0.1:9")
    clean_proxy_env.setenv("no_proxy", "other.test,localhost")
    assert ng.request_uses_proxy("https://feed.residual.test/rss") is True


def test_browser_guard_does_not_skip_dns_for_env_proxy(
        clean_proxy_env, monkeypatch):
    # Playwright/Chromium 启动未挂代理，环境代理不生效：域名解析到
    # 私网必须仍被拦，不能按「走代理」跳过判定。
    clean_proxy_env.setenv("https_proxy", "http://127.0.0.1:9")
    from src.ai.tools import browser_tools

    def fake_gai(host, port, family=0, type=0, proto=0, flags=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP,
                 "", ("10.0.0.5", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_gai)
    with pytest.raises(browser_tools.BrowserError):
        browser_tools._assert_browsable("https://evil.residual.test/")


# ---------------------------------------------------------------- pin / TTL

def test_pin_expires_and_revalidates(authority, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(ng, "_pin_clock", lambda: clock[0], raising=False)
    ng.assert_safe_runtime_target("https://feed.residual.test/rss")
    assert len(authority.queries) == 1
    # TTL 内：同线程建连查 pin，不再问 DNS（TOCTOU 窗口关闭）。
    infos = socket.getaddrinfo("feed.residual.test", 443,
                               proto=socket.IPPROTO_TCP)
    assert infos[0][4][0] == "1.1.1.1"
    assert len(authority.queries) == 1
    # TTL 内重复校验不刷新过期时间（忙线程 pin 不能永生）。
    clock[0] += (ng._PIN_TTL_SECONDS / 2
                 if hasattr(ng, "_PIN_TTL_SECONDS") else 1800)
    ng.assert_safe_runtime_target("https://feed.residual.test/rss")
    assert len(authority.queries) == 1
    # TTL 后：DNS 已翻到私网，下一次校验必须重新解析并拒绝，
    # 不能拿着陈旧 pin 永远放行。
    authority.answers["feed.residual.test"] = "10.0.0.5"
    clock[0] += (ng._PIN_TTL_SECONDS / 2 + 1
                 if hasattr(ng, "_PIN_TTL_SECONDS") else 1800)
    with pytest.raises(ng.RuntimeTargetRejected):
        ng.assert_safe_runtime_target("https://feed.residual.test/rss")


def test_resolve_connection_target_revalidates_policy(authority):
    authority.answers["svc.residual.test"] = "127.0.0.1"
    # 本机推理口径下钉住回环……
    targets = ng.resolve_connection_target(
        "http://svc.residual.test:11434", allow_loopback=True)
    assert targets == [(socket.AF_INET, "127.0.0.1")]
    # ……换一个不允许回环的调用方，同线程同主机不得直接拿到 pin。
    with pytest.raises(ng.RuntimeTargetRejected):
        ng.resolve_connection_target("https://svc.residual.test/")


def test_resolve_connection_target_revalidates_key_http(authority):
    ng.assert_safe_runtime_target("https://api.residual.test/")
    # 已钉住公网地址后，带 Key 的 http 请求仍须被形状层拒绝。
    with pytest.raises(ng.RuntimeTargetRejected):
        ng.resolve_connection_target(
            "http://api.residual.test/", has_credential=True)


def test_pinned_host_other_family_does_not_fall_through(authority):
    ng.assert_safe_runtime_target("https://feed.residual.test/rss")
    queries_before = len(authority.queries)
    # pin 里只有 IPv4；AF_INET6 查询不得回落真实 DNS 拿未校验地址。
    with pytest.raises(socket.gaierror):
        socket.getaddrinfo("feed.residual.test", 443,
                           family=socket.AF_INET6, proto=socket.IPPROTO_TCP)
    assert len(authority.queries) == queries_before


def test_pin_key_normalizes_idn_and_trailing_dot(authority):
    ng.assert_safe_runtime_target("https://münchen.residual.test/")
    queries_before = len(authority.queries)
    # 客户端建连按 punycode 查：必须命中同一 pin，不重新问 DNS。
    infos = socket.getaddrinfo("xn--mnchen-3ya.residual.test", 443,
                               proto=socket.IPPROTO_TCP)
    assert infos[0][4][0] == "1.1.1.1"
    infos = socket.getaddrinfo("xn--mnchen-3ya.residual.test.", 443,
                               proto=socket.IPPROTO_TCP)
    assert infos[0][4][0] == "1.1.1.1"
    assert len(authority.queries) == queries_before


# ---------------------------------------------------------------- https 降级

def _redirect_req(url):
    return urllib.request.Request(url)


def test_rss_redirect_https_downgrade_rejected(authority):
    from src.ai import rss_monitor

    handler = rss_monitor._CheckedRedirectHandler()
    with pytest.raises(rss_monitor.RssBlocked):
        handler.redirect_request(
            _redirect_req("https://feed.residual.test/rss"), None,
            302, "Found", {}, "http://feed.residual.test/rss")


def test_rss_redirect_http_upgrade_and_http_to_http_allowed(authority):
    from src.ai import rss_monitor

    handler = rss_monitor._CheckedRedirectHandler()
    new_req = handler.redirect_request(
        _redirect_req("http://feed.residual.test/rss"), None,
        302, "Found", {}, "https://feed.residual.test/rss")
    assert new_req is not None
    new_req = handler.redirect_request(
        _redirect_req("http://feed.residual.test/rss"), None,
        302, "Found", {}, "http://feed.residual.test/other")
    assert new_req is not None


def test_evidence_redirect_https_downgrade_rejected(authority):
    from src.ai import evidence_chain

    handler = evidence_chain._GuardedRedirect()
    with pytest.raises(evidence_chain.EvidenceChainError):
        handler.redirect_request(
            _redirect_req("https://feed.residual.test/a"), None,
            302, "Found", {}, "http://feed.residual.test/a")
