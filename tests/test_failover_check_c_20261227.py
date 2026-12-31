"""Failover-check-c guards (20261227): shadow identity, invisible
suffixes, whitespace-split secrets, metadata normalised duplicates
and sensitive segments, future timestamps, shadow health state.
"""
import time

SECRET = "sk-" + "a" * 40


def test_shadow_identity_folds():
    from src.common import failover_value as fv

    assert fv.endpoint_id("cafe\u0301") == fv.endpoint_id("caf\u00e9")
    assert fv.endpoint_id("e\u00a01") == fv.endpoint_id("e 1")
    assert fv.endpoint_id("e\u30001") == "e 1"
    assert fv.region("us\u00a0east") == "us east"
    assert fv.known_reason("rate\u00a0limit") == "rate limit"
    assert fv.fingerprint_part("cafe\u0301") == \
        fv.fingerprint_part("caf\u00e9")
    # Legitimate ZWNJ name kept.
    assert fv.endpoint_id("a\u200cb") == "a\u200cb"


def test_invisible_identity_rejected():
    from src.common import failover_value as fv

    for bad in ("e\u034f1", "e\ufe0f1", "e\ufdd01", "e\ufffe1",
                "\u0301\u0301", "\u200d", "\u200c"):
        assert fv.endpoint_id(bad) == "", repr(bad)
    assert fv.model_id("m\u034f") == ""
    assert fv.served_owner("o\ufe0f") == ""


def test_whitespace_split_secret_rejected():
    from src.common import failover_value as fv

    assert fv.endpoint_id("sk-\u00a0" + "a" * 40) == ""
    assert fv.endpoint_id("sk- " + "a" * 40) == ""
    assert fv.detail_text("err sk- " + "a" * 40) == ""
    assert fv.detail_text("err sk-\u00a0" + "a" * 40) == ""
    assert fv.detail_text("ordinary upstream error") == \
        "ordinary upstream error"
    # Emoji variation selector in detail body is legitimate.
    assert "\ufe0f" in fv.detail_text("hi\u2764\ufe0f")
    assert "\u034f" not in fv.detail_text("hi\u034f there")


def test_metadata_normalised_and_sensitive():
    from src.common import failover_value as fv

    out = fv.metadata({
        "cafe\u0301": 1, "caf\u00e9": 2,
        "a\u00a0b": 3, "a b": 4,
        "cookie": "abc", "session": "abc", "bearer": "abc",
        "otp": "123456", "auth": "abc", "author": "me",
        "e\u034f1": "v", "pure": "\u0301", "huge": 1e308,
        "region": "us",
    })
    assert out["caf\u00e9"] == 1  # first normalised key wins
    assert out["a b"] == 3
    for gone in ("cookie", "session", "bearer", "otp", "auth",
                 "pure", "huge"):
        assert gone not in out, gone
    assert out["author"] == "me"
    assert out["region"] == "us"
    assert all("\u034f" not in key for key in out)


def test_future_timestamp_and_shadow_health():
    from src.common import failover_value as fv

    assert fv.timestamp(253402300799.0) == 0.0
    assert fv.timestamp(time.time() + 10 * 365 * 86400) == 0.0
    past = time.time() - 60
    assert fv.timestamp(past) == past
    # Shadow spelling of unhealthy must not read healthy on one
    # success (recovery threshold still applies).
    assert fv.health_transition(
        "unhealthy\u00a0", True, 0, 1, 3, 2) == "unhealthy"
    assert fv.health_transition(
        " unhealthy ", True, 0, 1, 3, 2) == "unhealthy"
    assert fv.health_transition(
        "UNHEALTHY", True, 0, 1, 3, 2) == "unhealthy"
    assert fv.health_transition("healthy", True, 0, 1, 3, 2) == "healthy"
