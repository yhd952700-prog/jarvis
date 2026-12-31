"""callback-check-d: callback address residual shapes."""
from src.common.callback_value import webhook_url_or_none


def test_internal_hostname_names_never_ride():
    for bad in (
            "https://localhost/hook", "https://foo.localhost/hook",
            "https://LOCALHOST./hook",
            "https://metadata.google.internal/hook",
            "https://instance-data/hook", "https://intranet/hook",
            "https://svc.local/hook", "https://svc.internal/hook",
            "https://svc.home.arpa/hook", "https://svc.lan/hook",
            "https://svc.corp/hook", "https://svc.onion/hook",
            "https://svc.intranet/hook", "https://svc.home/hook"):
        assert webhook_url_or_none(bad) is None, bad
    assert webhook_url_or_none("https://example.com/hook") == \
        "https://example.com/hook"
    assert webhook_url_or_none("https://hooks.example.co.uk/h") == \
        "https://hooks.example.co.uk/h"
    assert webhook_url_or_none("https://8.8.8.8/hook") == \
        "https://8.8.8.8/hook"


def test_embedded_ipv4_non_global_never_rides():
    for bad in (
            "https://[64:ff9b::a9fe:a9fe]/hook",
            "https://[::ffff:0:7f00:1]/hook",
            "https://[::ffff:127.0.0.1]/hook"):
        assert webhook_url_or_none(bad) is None, bad
    assert webhook_url_or_none("https://[64:ff9b::808:808]/hook") == \
        "https://[64:ff9b::808:808]/hook"
    assert webhook_url_or_none(
        "https://[2001:4860:4860::8888]/hook") == \
        "https://[2001:4860:4860::8888]/hook"


def test_shadow_glyphs_in_path_query_never_ride():
    for bad in (
            "https://example.com/\u200bhook",
            "https://example.com/\ue000hook",
            "https://example.com/\u0378hook",
            "https://example.com/\U000e0041hook",
            "https://example.com/hook\ufdd0",
            "https://example.com/hook?x=\ue000",
            "https://example.com/%e2%80%8bhook",
            "https://example.com/hook?x=%ee%80%80"):
        assert webhook_url_or_none(bad) is None, bad
    assert webhook_url_or_none("https://example.com/caf\u00e9") == \
        "https://example.com/caf\u00e9"
    assert webhook_url_or_none(
        "https://example.com/\u4e2d\u6587") == \
        "https://example.com/\u4e2d\u6587"
    assert webhook_url_or_none(
        "https://example.com/\U0001f468\u200d\U0001f469") == \
        "https://example.com/\U0001f468\u200d\U0001f469"


def test_query_shadow_duplicate_keys_and_dot_segments():
    for bad in (
            "https://example.com/?a=1&\uff41=2",
            "https://example.com/?a=1&%61=2",
            "https://example.com/../admin",
            "https://example.com/%2e%2e/admin",
            "https://example.com/.%2e/admin",
            "https://example.com/a/./b"):
        assert webhook_url_or_none(bad) is None, bad
    # Exact repeated params and case-distinct keys stay legitimate.
    assert webhook_url_or_none("https://example.com/?a=1&a=2") == \
        "https://example.com/?a=1&a=2"
    assert webhook_url_or_none("https://example.com/?A=1&a=2") == \
        "https://example.com/?A=1&a=2"
    assert webhook_url_or_none("https://example.com/a/b?x=1") == \
        "https://example.com/a/b?x=1"
