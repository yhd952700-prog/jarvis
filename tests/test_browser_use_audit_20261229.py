"""Browser Use audit guards: domain-scoped secret fill verdict.

Learned from browser-use/browser-use (MIT): sensitive_data may be
scoped to a domain pattern so a secret is typed only there.
"""
from src.common.browser_value import judged_secret_fill, secret_fill_may_type


def test_exact_host_https_only():
    assert judged_secret_fill("example.com", "https://example.com/login") == "exact"
    assert judged_secret_fill("example.com", "http://example.com/login") is None
    assert judged_secret_fill("example.com", "https://sub.example.com/") is None
    assert judged_secret_fill("example.com", "https://example.com.evil.com/") is None


def test_wildcard_subdomain_only():
    assert judged_secret_fill("https://*.example.com", "https://app.example.com/") == "wildcard"
    assert judged_secret_fill("*.example.com", "https://example.com/") is None
    assert judged_secret_fill("*.example.com", "https://a.b.example.com/") == "wildcard"
    assert judged_secret_fill("*.example.com", "https://evilexample.com/") is None


def test_garbage_never_types():
    for scope, url in [(None, "https://example.com/"), ("", "https://example.com/"),
                       ("*", "https://example.com/"), ("example.com", None),
                       ("example.com", "not a url"), (123, "https://example.com/"),
                       ("exam ple.com", "https://example.com/"),
                       ("example.com", "https://user@example.com@evil.com/")]:
        assert judged_secret_fill(scope, url) is None
        assert secret_fill_may_type(scope, url) is False


def test_may_type_matches_verdict():
    assert secret_fill_may_type("example.com", "https://EXAMPLE.com:443/x") is True
