"""proxy-check-d 20261228: IDNA-crash proxy hosts, NO_PROXY entries
httpx crashes on / never matches, trusted halves trust-all, numeric
unspecified env-proxy target, numeric/IDN NO_PROXY identity.
"""
import os


def test_proxy_host_idna_crash_shapes_rejected():
    from src.common.proxy_value import proxy_url_or_none

    for bad in (
            # Leading combining mark / over-long label / over-long
            # domain: judged good, httpx IDNA crashes at build.
            "http://\u0301proxy.example:8080",
            "http://" + "a" * 64 + ".example:8080",
            "http://" + ".".join(["a" * 63] * 5) + ":8080",
            # IPvFuture bracket host is not an IP literal.
            "http://[v1.fe80::]:8080",
            # Unencoded second @: parsers split userinfo differently.
            "http://user@evil@proxy.example:8080",
            "http://user%zz:pass@proxy.example:8080"):
        assert proxy_url_or_none(bad) is None, bad
    for good in ("http://proxy.example:8080",
                 "http://user%40evil:pass@proxy.example:8080",
                 "http://caf\u00e9.example:8080",
                 "http://proxy_host.example:8080",
                 "http://[::1]:8080", "socks5h://proxy.example"):
        assert proxy_url_or_none(good) == good, good


def test_no_proxy_judged_never_crashes_or_loses_bypass():
    from src.common.proxy_value import judged_no_proxy_env

    # IDN entry crashes httpx client build verbatim; punycode keeps
    # the entry parseable. Ports never match in httpx patterns
    # (99999/0/080/443 all miss), *. / leading-dot / trailing-dot
    # forms miss the apex, zone ids miss, ** matches nothing.
    assert judged_no_proxy_env(
        "caf\u00e9.example,example.com:443,example.com:99999,"
        "*.ok.com,.sub.com,example.com.,::1%eth0,**") == (
        # proxy-check-f: shadow duplicates collapse to one entry.
        "xn--caf-dma.example,example.com,ok.com,sub.com,::1")
    # Double-port entry crashes httpx; host intent kept.
    assert judged_no_proxy_env("example.com:8080:9090") == "example.com"
    # Scheme+userinfo entry is bypass intent, not garbage.
    assert judged_no_proxy_env(
        "http://user:pass@example.com") == "example.com"
    # CIDR kept for subprocess clients, normalized to the network.
    assert judged_no_proxy_env("10.0.0.1/8") == "10.0.0.0/8"


def test_no_proxy_numeric_and_idn_identity():
    from src.common.proxy_value import no_proxy_bypasses

    # inet_aton spellings are the same host as the canonical IP.
    assert no_proxy_bypasses("2130706433", "127.0.0.1") is True
    assert no_proxy_bypasses("127.0.0.1", "0x7f000001") is True
    # IDN and punycode spellings are the same host.
    assert no_proxy_bypasses(
        "xn--caf-dma.example", "caf\u00e9.example") is True
    assert no_proxy_bypasses(
        "caf\u00e9.example", "xn--caf-dma.example") is True
    assert no_proxy_bypasses(
        "example.com", "http://user:pass@example.com") is True
    assert no_proxy_bypasses("other.com", "example.com") is False


def test_trusted_halves_do_not_trust_everything():
    from src.common.proxy_value import trusted_networks

    # /0 is refused; two /1 halves (or four /2 quarters) must not
    # reassemble the same trust-everything by pieces.
    assert trusted_networks(["0.0.0.0/1", "128.0.0.0/1"]) == ()
    assert trusted_networks(
        ["0.0.0.0/2", "64.0.0.0/2",
         "128.0.0.0/2", "192.0.0.0/2"]) == ()
    assert trusted_networks(["::/1", "8000::/1"]) == ()
    # A single half / ordinary LAN trust still works.
    assert len(trusted_networks(["0.0.0.0/1"])) == 1
    assert len(trusted_networks(["10.0.0.0/8", "192.168.0.0/16"])) == 2


def test_env_proxy_numeric_unspecified_never_proxies(monkeypatch):
    from src.common.proxy_value import env_proxy_for_url

    for name in list(os.environ):
        if "proxy" in name.lower():
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("https_proxy", "http://proxy.example:8080")
    monkeypatch.setenv("no_proxy", "")
    # inet_aton spellings of 0.0.0.0 connect to this machine;
    # credentials for them must never ride a proxy.
    for url in ("https://0/", "https://0x0/", "https://00/",
                "https://0.0.0/", "https://0.0.0.0/", "https://0./",
                "https://127.0.0.1./"):
        assert env_proxy_for_url(url) is None, url
    assert env_proxy_for_url("https://example.com/") == (
        "http://proxy.example:8080")
