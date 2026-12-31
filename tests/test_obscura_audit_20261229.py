"""Obscura audit guard: CDP/MCP bind judgement (learned design).

Obscura (h4ckf0r0day/obscura, Apache-2.0) refuses non-loopback
CDP/MCP binds without a strong bearer token; loopback stays the
default. Jarvis had loopback/SSRF authorities but no bind verdict
for a browser-control endpoint, so a wildcard bind with a weak or
absent token had no sole-authority refusal. No stealth/anti-bot
or residential-proxy behaviour is adopted.
"""
from src.common.browser_value import cdp_bind_may_listen, judged_cdp_bind

STRONG = "kX9$mQ2!vR7#zL4&pW8@nB3%tY6^hJ5*"


def test_loopback_may_listen_without_token():
    assert judged_cdp_bind("127.0.0.1", None) == "loopback"
    assert judged_cdp_bind("localhost", None) == "loopback"
    assert judged_cdp_bind("[::1]", "") == "loopback"
    assert cdp_bind_may_listen("127.1", None) is True


def test_non_loopback_needs_strong_token():
    assert judged_cdp_bind("0.0.0.0", None) is None
    assert judged_cdp_bind("0.0.0.0", "short") is None
    assert judged_cdp_bind("192.168.1.5", "x" * 31) is None
    assert judged_cdp_bind("0.0.0.0", STRONG) == "token"
    assert cdp_bind_may_listen("::", STRONG) is True


def test_garbage_never_reads_loopback_or_token():
    assert judged_cdp_bind(None, STRONG) is None
    assert judged_cdp_bind("", STRONG) is None
    assert judged_cdp_bind(123, STRONG) is None
    assert judged_cdp_bind("0.0.0.0", b"x" * 32) is None
    assert judged_cdp_bind("0.0.0.0", STRONG[:31] + " ") is None
    assert judged_cdp_bind("0.0.0.0", STRONG + "\n") is None
    assert judged_cdp_bind("0.0.0.0", "a" * 32) is None  # no entropy
    assert judged_cdp_bind("evil.example", STRONG) is None
