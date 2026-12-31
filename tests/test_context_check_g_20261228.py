"""context-check-g guards: variant/overlay/namespace identity,
wrapped/leet vocabulary, synonym/leet sensitive keys, list
garbage prefix, case-duplicate profile keys."""
from src.common import context_value as cv


def test_variant_overlay_namespace_identity_refused():
    for bad in ("alice\u2022bob", "alice\u2044bob",
                "alice\u29f5bob", "a\u0336lice",
                "subject:alice", "login:alice",
                "human\u2022alice", "agent:alice"):
        assert cv.judged_principal_id(bad) == "", bad
        assert cv.judged_identity_or_none(bad, 256) is None, bad
        assert cv.bounded_id(bad) == "", bad
        assert cv.judged_device_id(bad) == "", bad
    for good in ("alice.bob", "mary-ann", "caf\u00e9", "AT&T",
                 "llama3:8b", "alice@example.com"):
        assert cv.judged_principal_id(good) == good, good
        assert cv.judged_identity_or_none(good, 256) == good, good
        assert cv.bounded_id(good) == good, good


def test_wrapped_leet_channel_source_read_true():
    assert cv.judged_channel("[lan]") == "lan"
    assert cv.judged_channel("lan\u3002") == "lan"
    assert cv.judged_channel("l4n") == "lan"
    assert cv.judged_channel("\u00ablan\u00bb") == "lan"
    assert cv.judged_channel("banana") == "local"
    assert cv.judged_source("[confirmed]") == "confirmed"
    assert cv.judged_source("c0nfirmed") == "confirmed"
    assert cv.judged_source("\u00abexplicit\u00bb") == "explicit"
    assert cv.judged_source("3xplicit") == "explicit"
    assert cv.judged_source("banana") == "explicit"


def test_synonym_leet_sensitive_keys_drop():
    judged = cv.judged_profile_value({
        "magic_link": "x", "invite_code": "x",
        "reset_code": "x", "passw0rd": "x", "s3cret": "x",
        "api-k3y": "x", "country_code": "HK",
        "token_count": 5, "author": "alice"})
    assert judged == {"country_code": "HK", "token_count": 5,
                      "author": "alice"}


def test_list_garbage_prefix_does_not_hide_real():
    judged = cv.judged_profile_value(["!!!"] * 1000 + ["real"])
    assert judged == ["real"]
    nested = cv.judged_profile_value(
        {"items": ["!!!"] * 1000 + ["real"]})
    assert nested == {"items": ["real"]}


def test_case_duplicate_profile_keys_first_wins():
    judged = cv.judged_profile_value(
        {"Author": "alice", "author": "mallory", "ok": "y"})
    assert judged == {"Author": "alice", "ok": "y"}
