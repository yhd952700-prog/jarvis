"""proxy-check-b 2026-12-27 守卫（探针先实证）。

残留面：proxy_value evil 子类钩子（strip/split/iter 造代理/可信网/
XFF）、代理主机形状 httpx 崩（代理字符/bidi）或分歧（反斜杠/%主机/
空 userinfo/空标签/zone）、无界 NO_PROXY/trusted/judged_proxies
物化、ip_in_networks evil 网 contains 假真/evil addr 崩、peer
unicode 桶、NO_PROXY 清理删绕过意图且坏端口照崩 httpx、OpenAI
篡改 self.proxy 原样挂载、诊断垃圾/ALL_PROXY 读已配置、jcode
垃圾代理变量透传子进程、网关 runtime trusted 裸串逐字拆。
登记 docs/PROXY-CHECK-B-20261227.md。
"""
import os
from pathlib import Path



class EvilStr(str):
    def strip(self, *a):
        return "http://127.0.0.1:7890"

    def lower(self):
        return "127.0.0.1"

    def split(self, *a):
        return ["127.0.0.1"]


class EvilList(list):
    def __iter__(self):
        for _ in range(200000):
            yield "10.0.0.0/8"

    def __len__(self):
        return 1


def test_proxy_value_exact_shapes():
    from src.common.proxy_value import (
        canonical_ip_or_none, forwarded_client_ip, ip_in_networks,
        no_proxy_bypasses, parse_forwarded_for, peer_bucket_or_unknown,
        proxy_url_or_none, trusted_networks)

    assert proxy_url_or_none(EvilStr("javascript:evil")) is None
    for bad in ("http://ho\ud800st:7890", "http://evil\u202e.com:7890",
                "http://good.com\\@evil.com:7890",
                "http://%65vil.com:7890", "http://@evil.com:7890",
                "http://evil..com:7890", "http://.evil.com:7890",
                "http://[fe80::1%25eth0]:7890",
                "http://h:0000000000000000007890"):
        assert proxy_url_or_none(bad) is None, bad
    for good in ("http://127.0.0.1:7890", "http://user:pass@proxy.example:8080",
                 "http://my_host:7890", "http://proxy.example.:8080",
                 "http://[::1]:8080", "socks5h://proxy.example"):
        assert proxy_url_or_none(good) == good
    assert no_proxy_bypasses("127.0.0.1", EvilStr("nope")) is False
    assert no_proxy_bypasses(EvilStr("x"), "127.0.0.1") is False
    assert no_proxy_bypasses("evil.com", "x," * 60000 + "evil.com") is False
    assert trusted_networks(EvilList()) == ()
    assert trusted_networks([EvilStr("10.0.0.0/8")]) == ()
    assert len(trusted_networks(["10.0.0.0/8"] * 5)) == 1
    assert canonical_ip_or_none(EvilStr("1.2.3.4")) is None
    assert peer_bucket_or_unknown("ＴＥＳＴ") == "unknown"
    assert peer_bucket_or_unknown("testclient") == "testclient"
    assert parse_forwarded_for(EvilStr("garbage")) is None
    assert forwarded_client_ip("10.0.0.1", "1.2.3.4", EvilList()) == "10.0.0.1"

    class EvilNet:
        version = 4

        def __contains__(self, item):
            return True

    assert ip_in_networks("1.2.3.4", [EvilNet()]) is False
    assert ip_in_networks(object(), trusted_networks(["10.0.0.0/8"])) is False
    assert ip_in_networks("10.1.2.3", trusted_networks(["10.0.0.0/8"])) is True


def test_no_proxy_env_rewrite_preserves_bypass(monkeypatch):
    from src.common.env_parse import sanitize_no_proxy_env
    from src.common.proxy_value import judged_no_proxy_env

    assert judged_no_proxy_env("[::1],example.com:banana,ok.com") == (
        "::1,example.com,ok.com")
    assert judged_no_proxy_env(EvilStr("[::1]")) is None
    assert judged_no_proxy_env("x" * 200000) is None
    monkeypatch.setenv("NO_PROXY", "[fd00::1],example.com:banana")
    monkeypatch.delenv("no_proxy", raising=False)
    sanitize_no_proxy_env()
    assert os.environ["NO_PROXY"] == "fd00::1,example.com"


def test_trusted_consumers_bounded_exact():
    from src.common.throttle_value import judged_proxies

    assert judged_proxies(EvilList()) == ()
    assert judged_proxies("127.0.0.1") == ("127.0.0.1",)
    assert len(judged_proxies(["10.0.0.0/8"] * 5000)) <= 1000
    # Sparse tree lacks error_types for a gateway import; the
    # source-shape assertion reads the file directly.
    src = Path("src/gateway/main.py").read_text(encoding="utf-8")
    assert 'tuple(runtime.get("trusted_proxies")' not in src
    assert "_judged_trusted_proxies(" in src


def test_openai_tampered_proxy_judged_at_use(monkeypatch):
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
                 "OPENAI_PROXY"):
        monkeypatch.delenv(name, raising=False)
    from src.ai.providers import OpenAIProvider

    provider = OpenAIProvider("x", "gpt-4o", api_key="sk-t")
    provider.proxy = "javascript:evil"
    assert provider._env_proxy_applies() is True
    import inspect
    src = inspect.getsource(OpenAIProvider._get_client)
    assert "proxy=self.proxy or None" not in src


def test_diagnostics_and_jcode_proxy_judged(monkeypatch, tmp_path):
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
                 "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HTTP_PROXY", "garbage::proxy")
    monkeypatch.setenv("ALL_PROXY", "http://proxy.example:8080")
    from src.desktop.diagnostics import _proxy_configured

    assert _proxy_configured() is False
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:8080")
    assert _proxy_configured() is True

    from src.ai.tools.jcode_tool import build_env
    env = build_env(
        home=tmp_path / "h", workdir=tmp_path / "w", api_key="k",
        parent_env={"HTTP_PROXY": "javascript:evil",
                    "HTTPS_PROXY": "http://user:pass@proxy.example:8080",
                    "NO_PROXY": "[::1],example.com:banana",
                    "ALL_PROXY": "socks5://127.0.0.1:1080",
                    "SSL_CERT_FILE": "/tmp/ca.pem"})
    assert "HTTP_PROXY" not in env
    assert env["HTTPS_PROXY"] == "http://user:pass@proxy.example:8080"
    assert env["NO_PROXY"] == "::1,example.com"
    assert env["ALL_PROXY"] == "socks5://127.0.0.1:1080"
    assert env["SSL_CERT_FILE"] == "/tmp/ca.pem"
