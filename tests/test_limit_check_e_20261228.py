"""limit-check-e: shadow digit/encoded/PUA/split-secret residual."""
from src.common.limit_value import (
    judged_allocation_id, judged_quota_owner, judged_quota_purpose,
    judged_rate_key, token_limit_or_none)

TOK = "a" * 30


def test_token_limit_shadow_digits_refused_no_crash():
    assert token_limit_or_none("²") is None
    assert token_limit_or_none("５") is None
    assert token_limit_or_none("٥") is None
    assert token_limit_or_none("+5") is None
    assert token_limit_or_none("030") is None
    assert token_limit_or_none("-0") is None


def test_rate_key_shadow_refused_legit_kept():
    assert judged_rate_key("user:alice:api") == "user:alice:api"
    assert judged_rate_key("/api/v1") == "/api/v1"
    assert judged_rate_key("llama3:8b") == "llama3:8b"
    assert judged_rate_key("café") == "café"
    assert judged_rate_key("100% coverage") == "100% coverage"
    for bad in ("alice%3aads", "%61lice", "alice%20bob",
                "alice::$DATA", "alice::bob", ":alice", "alice:",
                "CON:ads", "null", "́alice", "alice",
                "alice", "s@k-" + TOK, "ghp/." + TOK):
        assert judged_rate_key(bad) is None, bad


def test_quota_owner_encoded_pua_refused():
    assert judged_quota_owner("system") == "system"
    assert judged_quota_owner("café") == "café"
    assert judged_quota_owner("100% coverage") == "100% coverage"
    for bad in ("agent%3Aalice", "%61lice", "alice%20bob",
                "alice", "alice"):
        assert judged_quota_owner(bad) is None, bad


def test_quota_purpose_split_secret_pua_refused():
    assert judged_quota_purpose("monthly allocation") == \
        "monthly allocation"
    assert judged_quota_purpose("中文用途") == "中文用途"
    for bad in ("s.k-" + TOK, "s@k-" + TOK, "ghp/." + TOK,
                "hello", "́hello"):
        assert judged_quota_purpose(bad) == "", bad


def test_allocation_id_edge_punctuation_refused():
    assert judged_allocation_id("alloc-1") == "alloc-1"
    assert judged_allocation_id("a.b_c-1") == "a.b_c-1"
    for bad in (".alice", "alice.", "-alice", "alice-",
                "_alice", "alice_", "a..b"):
        assert judged_allocation_id(bad) is None, bad
