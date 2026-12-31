"""proxy-check-c 20261228: numeric-IP shadow hosts, homoglyph /
fullwidth / enclosing-mark hosts, NO_PROXY fullwidth crash shape,
scheme/path bypass entries, *.localhost env-proxy bypass.
"""
import os


def test_proxy_host_shadow_shapes_rejected():
    from src.common.proxy_value import proxy_url_or_none

    for bad in (
            # inet_aton numeric spellings of 127.0.0.1 / other IPs:
            # resolver reads an IP, identity checks read a name.
            "http://0x7f000001:8080", "http://2130706433:8080",
            "http://0177.0.0.1:8080", "http://127.1:8080",
            "http://3232235521:8080",
            # homoglyph / fullwidth / enclosing / VS / private-use
            "http://pr\u043exy.example:8080",
            "http://\uff50roxy.example:8080",
            "http://proxy.example\u20d0:8080",
            "http://user\u20d0:pass@proxy.example:8080",
            "http://proxy.example\ufe0f:8080",
            "http://proxy\ue000.example:8080",
            # reserved placeholder / Windows device single labels
            "http://null:8080", "http://none:8080",
            "http://undefined:8080", "http://CON:8080"):
        assert proxy_url_or_none(bad) is None, bad
    for good in ("http://127.0.0.1:7890", "http://proxy.example:8080",
                 "http://user:pass@proxy.example:8080",
                 "http://[::1]:8080", "http://localhost:7890",
                 "http://caf\u00e9.example:8080",
                 "socks5h://proxy.example"):
        assert proxy_url_or_none(good) == good, good


def test_no_proxy_fullwidth_and_entry_isolation():
    from src.common.proxy_value import judged_no_proxy_env, no_proxy_bypasses

    # Fullwidth entry is the operator's bypass intent in a shadow
    # spelling; handed to httpx verbatim it crashes client build.
    assert no_proxy_bypasses("example.com", "\uff45xample.com") is True
    assert judged_no_proxy_env("\uff45xample.com,ok.com") == (
        "example.com,ok.com")
    # One garbage entry must not void the whole bypass list.
    assert no_proxy_bypasses(
        "example.com", "bad\u20d0.com,example.com") is True
    assert judged_no_proxy_env("bad\u20d0.com,example.com") == "example.com"
    # Homoglyph entry is a different domain, never the ASCII one.
    assert no_proxy_bypasses("example.com", "ex\u0430mple.com") is False
    assert judged_no_proxy_env("ex\u0430mple.com,ok.com") == "ok.com"


def test_no_proxy_env_scheme_path_entries_rewritten():
    from src.common.proxy_value import judged_no_proxy_env

    # httpx mounts these as patterns that never match the host:
    # bypass silently lost. Rewrite to the host the operator meant.
    assert judged_no_proxy_env(
        "http://foo.com,bar.com/path,ok.com") == "foo.com,bar.com,ok.com"


def test_env_proxy_localhost_tld_direct(monkeypatch):
    from src.common.proxy_value import env_proxy_for_url

    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
        monkeypatch.setenv(name, "http://proxy.example:8080")
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    # RFC 6761: *.localhost resolves loopback; never proxy it.
    assert env_proxy_for_url("https://foo.localhost/x") is None
    assert env_proxy_for_url("https://deep.foo.localhost./x") is None
    assert env_proxy_for_url("https://example.com/x") == (
        "http://proxy.example:8080")
    assert os.environ["HTTPS_PROXY"] == "http://proxy.example:8080"
