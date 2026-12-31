"""Stagehand audit guard: cached browser action replay verdict."""
from src.common.browser_value import (
    cached_action_may_replay,
    judged_action_cache,
)

ORIGIN = "https://example.com"
URL = "https://example.com/login?next=/home"
SEL = "button[type=submit]"


def test_same_origin_fresh_cache_replays():
    assert judged_action_cache(ORIGIN, URL, SEL, 60, 3600) == "replay"
    assert cached_action_may_replay(ORIGIN, URL, SEL, 60, 3600) is True
    # default port normalizes
    assert judged_action_cache(
        "https://example.com:443/", URL, SEL, 0, 3600) == "replay"


def test_changed_site_heals_never_replays():
    # different host / scheme / port: site changed, re-observe
    for url in ("https://other.example.com/login",
                "http://example.com/login",
                "https://example.com:8443/login"):
        assert judged_action_cache(ORIGIN, url, SEL, 60, 3600) == "heal"
        assert cached_action_may_replay(ORIGIN, url, SEL, 60, 3600) is False
    # expired cache heals instead of replaying stale selector
    assert judged_action_cache(ORIGIN, URL, SEL, 3601, 3600) == "heal"


def test_garbage_refuses_never_replays():
    for args in [
        (None, URL, SEL, 60, 3600),
        (ORIGIN, None, SEL, 60, 3600),
        (ORIGIN, URL, "", 60, 3600),
        (ORIGIN, URL, SEL, True, 3600),
        (ORIGIN, URL, SEL, "60", 3600),
        (ORIGIN, URL, SEL, -1, 3600),
        (ORIGIN, URL, SEL, 60, 0),
        (ORIGIN, URL, SEL, 60, True),
        ("https://user@example.com", URL, SEL, 60, 3600),
        (ORIGIN, "https://user@example.com/login", SEL, 60, 3600),
        (ORIGIN, URL, "a" * 5000, 60, 3600),
        (ORIGIN, URL, SEL, float("nan"), 3600),
    ]:
        assert judged_action_cache(*args) is None
        assert cached_action_may_replay(*args) is False


def test_selector_shape_bounded():
    assert judged_action_cache(ORIGIN, URL, "  ", 60, 3600) is None
    assert judged_action_cache(ORIGIN, URL, "a\x00b", 60, 3600) is None
    assert judged_action_cache(ORIGIN, URL, SEL, 3600, 3600) == "replay"
