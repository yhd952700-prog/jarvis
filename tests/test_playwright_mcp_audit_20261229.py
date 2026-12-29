"""Playwright MCP audit guard: origin allow/block judgement."""
from src.common.browser_value import judged_origin_access, origin_may_request


def test_block_before_allow():
    assert judged_origin_access(
        "https://example.com/a", ["https://example.com"],
        ["https://example.com"]) == "block"
    assert not origin_may_request(
        "https://example.com/a", ["https://example.com"],
        ["https://example.com"])


def test_allowlist_and_wildcard_port():
    assert judged_origin_access(
        "http://localhost:8931/mcp", ["http://localhost:*"], []) == "allow"
    assert judged_origin_access(
        "https://other.example/", ["https://example.com"], []) == "block"
    assert judged_origin_access("https://example.com/", [], []) == "allow"
    assert judged_origin_access(
        "https://EXAMPLE.com.:443/x", ["https://example.com"], []) == "allow"


def test_garbage_never_allows():
    for url, allowed, blocked in [
            ("javascript:alert(1)", [], []),
            ("https://user@example.com/", [], []),
            ("https://example.com/", ["not a url"], []),
            ("https://example.com/", [], [123]),
            (None, [], []),
            ("https://example.com/", "https://example.com", []),
            ("https://example.com:99999/", [], [])]:
        assert judged_origin_access(url, allowed, blocked) is None
        assert not origin_may_request(url, allowed, blocked)


def test_scheme_and_port_exact():
    assert judged_origin_access(
        "http://example.com/", ["https://example.com"], []) == "block"
    assert judged_origin_access(
        "https://example.com:8443/", ["https://example.com"], []) == "block"
